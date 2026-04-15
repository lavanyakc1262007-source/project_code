CREATE DATABASE IF NOT EXISTS climacare;
USE climacare;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email_or_phone VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255),
    dob DATE,
    age INT,
    location VARCHAR(255),
    google_id VARCHAR(255) UNIQUE DEFAULT NULL,
    profile_pic TEXT DEFAULT NULL
);

CREATE TABLE IF NOT EXISTS health_profile (
    user_id INT PRIMARY KEY,
    heart_risk BOOLEAN DEFAULT FALSE,
    asthma BOOLEAN DEFAULT FALSE,
    anemia BOOLEAN DEFAULT FALSE,
    diabetes BOOLEAN DEFAULT FALSE,
    hypertension BOOLEAN DEFAULT FALSE,
    bronchitis BOOLEAN DEFAULT FALSE,
    migraine BOOLEAN DEFAULT FALSE,
    skin_sensitivity BOOLEAN DEFAULT FALSE,
    other_diseases TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    temp FLOAT NOT NULL,
    humidity FLOAT NOT NULL,
    pressure FLOAT NOT NULL,
    wind_speed FLOAT NOT NULL,
    visibility FLOAT NOT NULL,
    risk_level VARCHAR(50) NOT NULL,
    risk_percentage FLOAT NOT NULL,
    suggestion TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
