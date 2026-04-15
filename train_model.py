import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from sklearn.metrics import accuracy_score

def calculate_feels_like(row):
    # Simple heat index or wind chill approximation based on standard metrics
    t = row['temp']
    h = row['humidity']
    w = row['wind_speed']
    if t > 27:
        return t + 0.1 * (h - 50)
    elif t < 10:
        return t - 0.2 * w
    return t

def train_and_evaluate():
    print("Loading dataset...")
    try:
        df = pd.read_csv('training_data.csv')
    except FileNotFoundError:
        print("training_data.csv not found!")
        return

    # 1. Clean dataset (remove nulls and duplicates)
    initial_len = len(df)
    df.dropna(inplace=True)
    df.drop_duplicates(inplace=True)
    print(f"Cleaned dataset. Removed {initial_len - len(df)} missing/duplicate rows. Remaining: {len(df)} rows.")

    # 2. Add more useful features (feels_like via logic synthesis for mock data)
    df['feels_like'] = df.apply(calculate_feels_like, axis=1)

    # 3. Select important core features explicitly mapped by the app logic
    feature_cols = ['age', 'temp', 'feels_like', 'humidity', 'pressure', 'wind_speed', 'visibility', 
                    'heart_risk', 'asthma', 'anemia', 'diabetes', 'hypertension', 
                    'bronchitis', 'migraine', 'skin_sensitivity']
    X = df[feature_cols]
    y = df['risk_level']

    # XGBoost requires numerical labels starting from 0 string representations
    label_map = {'Low': 0, 'Medium': 1, 'High': 2, 'Critical': 3}
    y_encoded = y.map(label_map)

    # 4. Apply train-test split
    X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42)

    # 5. Apply Feature Scaling to prevent model biases towards features with higher magnitudes
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 6. Hyperparameter tuning using GridSearchCV with cross-validation and constraints
    print("Starting Grid Search CV for XGBoost...")
    xgb = XGBClassifier(random_state=42, use_label_encoder=False, eval_metric='mlogloss')

    # Regularization added to prevent overfitting (gamma parameter)
    param_grid = {
        'n_estimators': [100, 200, 300],
        'max_depth': [3, 5, 7],
        'learning_rate': [0.01, 0.1, 0.2],
        'gamma': [0, 0.1, 0.2]
    }

    grid = GridSearchCV(xgb, param_grid, cv=5, scoring='accuracy', n_jobs=-1, verbose=1)
    grid.fit(X_train_scaled, y_train)

    best_model = grid.best_estimator_
    print(f"\nBest hyperparameters found: {grid.best_params_}")

    # 7. Evaluation targets printing
    y_pred = best_model.predict(X_test_scaled)
    acc = accuracy_score(y_test, y_pred)
    print(f"=====================================")
    print(f"XGBoost Test Accuracy: {acc * 100:.2f}%")
    print(f"=====================================")

    # 8. Persistence (Saving the optimal pipelines)
    with open('model.pkl', 'wb') as f:
        pickle.dump(best_model, f)
        
    with open('scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)

    # Reverse Map lookup export
    reverse_map = {v: k for k, v in label_map.items()}
    with open('label_map.pkl', 'wb') as f:
        pickle.dump(reverse_map, f)

    print("Success: artifacts saved (model.pkl, scaler.pkl, label_map.pkl).")

if __name__ == "__main__":
    train_and_evaluate()
