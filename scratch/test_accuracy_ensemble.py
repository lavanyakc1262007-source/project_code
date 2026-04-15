import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier
from sklearn.metrics import accuracy_score
import warnings

warnings.filterwarnings('ignore')

np.random.seed(42)
n_samples = 5000

def generate_sample(risk_class):
    if risk_class == 0: # Low
        age = int(np.random.normal(30, 10))
        temp = np.random.normal(22, 5)
        hum = np.random.normal(40, 10)
        pressure = np.random.normal(1012, 5)
        wind = np.random.normal(10, 5)
        health = [0]*8
    elif risk_class == 1: # Medium
        age = int(np.random.normal(45, 10))
        temp = np.random.normal(30, 5)
        hum = np.random.normal(60, 10)
        pressure = np.random.normal(1005, 5)
        wind = np.random.normal(15, 5)
        health = list(np.random.binomial(1, 0.1, 8))
    elif risk_class == 2: # High
        age = int(np.random.normal(65, 10))
        temp = np.random.normal(38, 5)
        hum = np.random.normal(75, 10)
        pressure = np.random.normal(1000, 5)
        wind = np.random.normal(20, 5)
        health = list(np.random.binomial(1, 0.4, 8))
    else: # Critical
        age = int(np.random.normal(70, 10))
        temp = np.random.normal(42, 5)
        hum = np.random.normal(85, 5)
        pressure = np.random.normal(990, 5)
        wind = np.random.normal(30, 5)
        health = list(np.random.binomial(1, 0.7, 8))
    
    age = max(5, min(95, age))
    return [age, temp, hum, pressure, wind, 10] + health + [risk_class]

data = []
for i in range(4):
    for _ in range(n_samples // 4):
        data.append(generate_sample(i))

columns = ['age', 'temp', 'humidity', 'pressure', 'wind_speed', 'visibility', 
           'heart_risk', 'asthma', 'anemia', 'diabetes', 'hypertension', 
           'bronchitis', 'migraine', 'skin_sensitivity', 'risk_level']
df = pd.DataFrame(data, columns=columns)

df['feels_like'] = df['temp'] + 0.1 * (df['humidity'] - 50)
df['heat_index'] = df['temp'] + (0.5 * (df['humidity'] - 20))
df['humidity_index'] = df['humidity'] / np.where(df['temp'] == 0, 1, df['temp'])
df['age_group'] = pd.cut(df['age'], bins=[0, 12, 59, 150], labels=[0, 1, 2], right=False).astype(int)

X = df.drop('risk_level', axis=1)
y = df['risk_level']

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

xgb = XGBClassifier(random_state=42, use_label_encoder=False, eval_metric='mlogloss', n_estimators=100, max_depth=5)
rf = RandomForestClassifier(random_state=42, n_estimators=100, max_depth=5)
gb = GradientBoostingClassifier(random_state=42, n_estimators=100, max_depth=5)

ensemble = VotingClassifier(estimators=[('xgb', xgb), ('rf', rf), ('gb', gb)], voting='soft')
ensemble.fit(X_train_scaled, y_train)

y_pred = ensemble.predict(X_test_scaled)
acc = accuracy_score(y_test, y_pred)
print(f"Accuracy: {acc*100:.2f}%")
