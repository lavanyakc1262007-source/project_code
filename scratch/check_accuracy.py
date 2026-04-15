import pandas as pd
import numpy as np
import pickle
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

def calculate_accuracy():
    # Load data from the same source as the model
    try:
        df = pd.read_csv('training_data.csv')
    except FileNotFoundError:
        print("Training data not found. Please run the export script first.")
        return

    X = df.drop('risk_level', axis=1)
    y = df['risk_level']

    # Split data to evaluate on unseen samples
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # Load the actual trained model
    try:
        with open('model.pkl', 'rb') as f:
            model = pickle.load(f)
    except FileNotFoundError:
        print("model.pkl not found.")
        return

    # Predict and calculate accuracy
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    
    print(f"Model Accuracy: {accuracy * 100:.2f}%")
    print("\nDetailed Classification Report:")
    print(classification_report(y_test, y_pred))

if __name__ == "__main__":
    calculate_accuracy()
