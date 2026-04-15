import pandas as pd
import numpy as np
import os

def generate_mock_data(num_samples=1000):
    np.random.seed(42)
    data = []
    
    for _ in range(num_samples):
        age = np.random.randint(18, 90)
        temp = np.random.uniform(10, 45) # Celsius
        humidity = np.random.uniform(20, 100) # Percentage
        pressure = np.random.uniform(980, 1030) # hPa
        wind_speed = np.random.uniform(0, 50) # m/s
        visibility = np.random.uniform(0.1, 10) # km
        
        heart_risk = np.random.choice([0, 1], p=[0.8, 0.2])
        asthma = np.random.choice([0, 1], p=[0.85, 0.15])
        anemia = np.random.choice([0, 1], p=[0.9, 0.1])
        diabetes = np.random.choice([0, 1], p=[0.8, 0.2])
        hypertension = np.random.choice([0, 1], p=[0.75, 0.25])
        bronchitis = np.random.choice([0, 1], p=[0.9, 0.1])
        migraine = np.random.choice([0, 1], p=[0.8, 0.2])
        skin_sensitivity = np.random.choice([0, 1], p=[0.85, 0.15])
        
        # Rule Based Logic to define the target variable (Mocking realistic risk)
        risk = "Low"
        
        if (age > 60 and temp > 35) or (asthma and humidity > 80) or (hypertension and temp > 37):
            risk = "High"
        
        if (heart_risk and pressure > 1015) or (diabetes and temp > 38) or (bronchitis and temp < 15):
            risk = "Critical"
            
        if risk not in ["High", "Critical"]:
            if temp > 30 or humidity > 70 or wind_speed > 30:
                risk = "Medium"
                
        # Inject some slight noise
        if np.random.rand() < 0.05:
            risk = np.random.choice(["Low", "Medium", "High", "Critical"])
            
        data.append([age, temp, humidity, pressure, wind_speed, visibility, 
                     heart_risk, asthma, anemia, diabetes, hypertension, bronchitis, migraine, skin_sensitivity, risk])
                     
    df = pd.DataFrame(data, columns=['age', 'temp', 'humidity', 'pressure', 
                                     'wind_speed', 'visibility', 'heart_risk', 
                                     'asthma', 'anemia', 'diabetes', 'hypertension', 'bronchitis', 'migraine', 'skin_sensitivity', 'risk_level'])
    return df

if __name__ == "__main__":
    print("Generating dataset...")
    df = generate_mock_data(2000)
    output_path = os.path.join(os.getcwd(), 'training_data.csv')
    df.to_csv(output_path, index=False)
    print(f"Dataset successfully saved to: {output_path}")
