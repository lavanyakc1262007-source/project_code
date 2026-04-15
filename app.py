from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
import pickle
import requests
from datetime import datetime
import io
import csv
from flask import make_response

app = Flask(__name__)
app.secret_key = 'climacare_super_secret_key'

# MySQL Configuration
# NOTE: User needs to update these if different credentials are used
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'Lavz@1203',  # Default password, user needs to change this
    'database': 'climacare'
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        return None

# Load the ML model
try:
    with open('model.pkl', 'rb') as f:
        model = pickle.load(f)
    print("Loaded model.pkl successfully.")
except FileNotFoundError:
    print("Warning: model.pkl not found. Please run train_model.py first.")
    model = None

try:
    with open('scaler.pkl', 'rb') as f:
        scaler = pickle.load(f)
    with open('label_map.pkl', 'rb') as f:
        label_map = pickle.load(f)
    print("Loaded scaler.pkl and label_map.pkl successfully.")
except FileNotFoundError:
    print("Warning: scaler.pkl or label_map.pkl not found.")
    scaler = None
    label_map = None

# OpenWeatherMap API Key
WEATHER_API_KEY = 'f5a03fdb1604b986cae97c5f036e2817'

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_or_phone = request.form['email_or_phone']
        password = request.form['password']
        
        print(f"DEBUG: Attempting login for email_or_phone='{email_or_phone}'")
        
        conn = get_db_connection()
        if not conn:
            print("DEBUG: Database connection failed during login.")
            return "Database connection failed", 500
            
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE email_or_phone = %s", (email_or_phone,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        print(f"DEBUG: Fetched user data: {user}")
        
        if user:
            db_password = user.get('password', '')
            try:
                is_valid = check_password_hash(db_password, password)
                print(f"DEBUG: Password verified via check_password_hash. Result: {is_valid}")
            except ValueError as e:
                is_valid = False
                print(f"DEBUG: Password verification error: {e}")
                
            if is_valid:
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                print("DEBUG: Login successful. Redirecting to dashboard.")
                return redirect(url_for('dashboard'))
                
        print("DEBUG: Invalid credentials.")
        return render_template('login.html', error='Invalid credentials')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email_or_phone = request.form['email_or_phone']
        password = generate_password_hash(request.form['password'])
        dob = request.form['dob']
        
        # Calculate age
        dob_date = datetime.strptime(dob, '%Y-%m-%d')
        today = datetime.today()
        age = today.year - dob_date.year - ((today.month, today.day) < (dob_date.month, dob_date.day))
        
        location = request.form['location']
        
        # Health profile
        heart_risk = 1 if 'heart_disease' in request.form else 0
        asthma = 1 if 'asthma' in request.form else 0
        anemia = 1 if 'anemia' in request.form else 0
        diabetes = 1 if 'diabetes' in request.form else 0
        hypertension = 1 if 'hypertension' in request.form else 0
        bronchitis = 1 if 'bronchitis' in request.form else 0
        migraine = 1 if 'migraine' in request.form else 0
        skin_sensitivity = 1 if 'skin_sensitivity' in request.form else 0
        other = request.form.get('other_diseases', '')
        
        conn = get_db_connection()
        if not conn:
            return "Database connection failed", 500
        cursor = conn.cursor()
        
        try:
            # Insert User
            cursor.execute("""
                INSERT INTO users (name, email_or_phone, password, dob, age, location)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (name, email_or_phone, password, dob, age, location))
            user_id = cursor.lastrowid
            
            # Insert Health Profile
            cursor.execute("""
                INSERT INTO health_profile (user_id, heart_risk, asthma, anemia, diabetes, hypertension, bronchitis, migraine, skin_sensitivity, other_diseases)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (user_id, heart_risk, asthma, anemia, diabetes, hypertension, bronchitis, migraine, skin_sensitivity, other))
            
            conn.commit()
        except mysql.connector.IntegrityError:
            return render_template('register.html', error='User with this email/phone already exists')
        finally:
            cursor.close()
            conn.close()
            
        session['user_id'] = user_id
        session['user_name'] = name
        return redirect(url_for('dashboard'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    if not conn:
        return "Database connection failed", 500
        
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()
    
    cursor.execute("SELECT * FROM health_profile WHERE user_id = %s", (session['user_id'],))
    health = cursor.fetchone()
    
    cursor.close()
    conn.close()
    
    return render_template('dashboard.html', user=user, health=health)

# Informational Pages
@app.route('/aim')
def aim():
    return render_template('aim.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/feedback')
def feedback():
    return render_template('feedback.html')

@app.route('/faq')
def faq():
    return render_template('faq.html')

@app.route('/settings')
def settings():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()
    cursor.execute("SELECT * FROM health_profile WHERE user_id = %s", (session['user_id'],))
    health = cursor.fetchone()
    cursor.close()
    conn.close()
    return render_template('settings.html', user=user, health=health)


# APIs
@app.route('/api/predict', methods=['POST'])
def predict():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    # Get user and health data
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT age, location FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()
    
    cursor.execute("SELECT heart_risk, asthma, anemia, diabetes, hypertension, bronchitis, migraine, skin_sensitivity FROM health_profile WHERE user_id = %s", (session['user_id'],))
    health = cursor.fetchone()
    
    # Get Weather Data
    data = request.get_json(silent=True) or {}
    city = data.get('location') or user['location']
    
    try:
        # First call geocoding API to convert location to lat/lon
        geocode_url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=5&appid={WEATHER_API_KEY}"
        geo_res = requests.get(geocode_url).json()
        print(f"DEBUG: Geocoding API response for '{city}': {geo_res}")
        
        if not geo_res or len(geo_res) == 0:
            # Fallback suggestion message if no result
            return jsonify({'error': 'Location not found', 'message': f"Could not find exact match for '{city}'. Please try searching for a nearby area, town, or city."}), 400
            
        lat = geo_res[0]['lat']
        lon = geo_res[0]['lon']
        print(f"DEBUG: Extracted Lat: {lat}, Lon: {lon} for '{city}'")
        
        # Then call weather API using lat/lon
        weather_url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={WEATHER_API_KEY}&units=metric"
        weather_res = requests.get(weather_url).json()
        print(f"DEBUG: Weather API response: {weather_res}")
        
        if weather_res.get('cod') != 200:
            msg = weather_res.get('message', 'Unknown error')
            return jsonify({'error': 'Could not fetch weather', 'message': msg}), 400
            
        temp = weather_res['main']['temp']
        feels_like = weather_res['main']['feels_like']
        humidity = weather_res['main']['humidity']
        pressure = weather_res['main']['pressure']
        wind_speed = weather_res['wind']['speed']
        visibility = weather_res.get('visibility', 10000) / 1000 # Convert to km
        weather_desc = weather_res['weather'][0]['description'].capitalize()
        weather_main = weather_res['weather'][0]['main']
        resolved_city = f"{weather_res['name']}, {weather_res['sys']['country']}"
        
    except Exception as e:
        return jsonify({'error': 'Weather API Error', 'details': str(e)}), 500
        
    # Model Prediction
    features = [[
        user['age'], temp, feels_like, humidity, pressure, wind_speed, visibility,
        health['heart_risk'], health['asthma'], health['anemia'], health['diabetes'],
        health['hypertension'], health['bronchitis'], health['migraine'], health['skin_sensitivity']
    ]]
    
    # Proactive Alerts
    alerts = []
    if humidity > 85: alerts.append("High humidity detected - joint pain and breathing issues may increase.")
    if temp > 38: alerts.append("Extreme heat alert - risk of heat stroke is significant.")
    if 'Rain' in weather_main: alerts.append("Rain expected - sudden temperature drops might trigger asthma or arthritis.")
    if temp < 15: alerts.append("Cold wave - risk of respiratory issues for sensitive individuals.")
    
    if model and scaler and label_map:
        scaled_features = scaler.transform(features)
        
        # Determine strict numeric prediction and probabilty
        ml_pred_idx = model.predict(scaled_features)[0]
        
        try:
            probabilities = model.predict_proba(scaled_features)[0]
            max_prob = max(probabilities) * 100
        except AttributeError:
            max_prob = None
            
        ml_pred = label_map.get(ml_pred_idx, "Medium")
        ml_percentage = max_prob
    else:
        ml_pred = "Medium" # Fallback
        ml_percentage = None
        
    # Rule Based Override (Hybrid Logic)
    risk_level = ml_pred
    if (user['age'] > 60 and temp > 35) or (health['asthma'] and humidity > 80):
        risk_level = "High"
    if (health['heart_risk'] and pressure > 1015) or (health['diabetes'] and temp > 38):
        risk_level = "Critical"
    if health['hypertension'] and temp > 35:
        risk_level = "High" if risk_level != "Critical" else "Critical"
    if health['migraine'] and pressure < 1000:
        risk_level = "High" if risk_level != "Critical" else "Critical"
    # Enhanced Hybrid Logic specific rules
    if feels_like > 42 and user['age'] > 50:
        risk_level = "Critical"
    if wind_speed > 20 and health['asthma']:
        risk_level = "High" if risk_level != "Critical" else "Critical"
        
    # Generate risk percentage within ranges or use strict probability
    import random
    if ml_percentage is not None:
        risk_percentage = int(ml_percentage)
    else:
        if risk_level == "Low":
            risk_percentage = random.randint(0, 25)
        elif risk_level == "Medium":
            risk_percentage = random.randint(26, 50)
        elif risk_level == "High":
            risk_percentage = random.randint(51, 80)
        else: # Critical
            risk_percentage = random.randint(81, 100)
            
    # Assign specific suggestions
    if risk_level == "Low":
        suggestion = random.choice(["Stay hydrated", "Perfect day for an outdoor walk", "Enjoy the weather safely"])
    elif risk_level == "Medium":
        suggestion = random.choice(["Avoid intense daytime heat", "Carry water while traveling", "Keep your medications handy"])
    elif risk_level == "High":
        suggestion = random.choice(["Stay indoors in AC if possible", "Avoid outdoor activities", "Monitor your core vitals"])
    else: # Critical
        suggestion = random.choice(["Seek medical help immediately if you feel unwell", "Stay in a controlled environment", "Do not exert yourself under any circumstance"])
        
    # Save to history
    cursor.execute("""
        INSERT INTO predictions (user_id, temp, humidity, pressure, wind_speed, visibility, risk_level, risk_percentage, suggestion)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (session['user_id'], temp, humidity, pressure, wind_speed, visibility, risk_level, risk_percentage, suggestion))
    conn.commit()
    cursor.close()
    conn.close()
    
    return jsonify({
        'weather': {
            'temp': temp, 'humidity': humidity, 'pressure': pressure, 'wind_speed': wind_speed, 'visibility': visibility,
            'description': weather_desc, 'status': weather_main, 'city': resolved_city
        },
        'prediction': {
            'risk_level': risk_level,
            'risk_percentage': risk_percentage,
            'suggestion': suggestion,
            'alerts': alerts
        }
    })

@app.route('/api/history', methods=['GET'])
def history():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM predictions WHERE user_id = %s ORDER BY timestamp DESC LIMIT 10", (session['user_id'],))
    history_data = cursor.fetchall()
    
    # format dates
    for row in history_data:
        row['timestamp_str'] = row['timestamp'].strftime("%Y-%m-%d %H:%M")
        
    cursor.close()
    conn.close()
    
    return jsonify(history_data)

@app.route('/api/download_report')
def download_report():
    if 'user_id' not in session: return "Unauthorized", 401
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT timestamp, temp, humidity, risk_level, risk_percentage, suggestion FROM predictions WHERE user_id = %s ORDER BY timestamp DESC", (session['user_id'],))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['Date', 'Temperature (C)', 'Humidity (%)', 'Risk Level', 'Risk Percentage (%)', 'Medical Suggestion'])
    for r in rows:
        cw.writerow([r['timestamp'], r['temp'], r['humidity'], r['risk_level'], r['risk_percentage'], r['suggestion']])
    
    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = "attachment; filename=climacare_health_report.csv"
    output.headers["Content-type"] = "text/csv"
    return output

@app.route('/api/chatbot', methods=['POST'])
def chatbot():
    if 'user_id' not in session:
        return jsonify({'response': 'Please login to use the Chatbot.'})
        
    message = request.json.get('message', '').lower()
    
    # Fetch latest prediction context
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM predictions WHERE user_id = %s ORDER BY timestamp DESC LIMIT 1", (session['user_id'],))
    latest = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if not latest:
        return jsonify({'response': "I don't have enough data yet! Please wait for your dashboard to fetch the latest weather."})
        
    user_name = session.get('user_name', 'friend')
    
    temp = latest['temp']
    humidity = latest['humidity']
    risk = latest['risk_level']
    sugg = latest['suggestion']
    
    # Identify intents
    intent_food = any(k in message for k in ['food', 'eat', 'diet', 'meal', 'drink'])
    intent_outside = any(k in message for k in ['outside', 'safe', 'go out', 'when can'])
    intent_risk = any(k in message for k in ['my risk', 'status', 'condition', 'risk', 'how am i', 'safe'])

    # Default check for conversational elements
    if any(k in message for k in ['hello', 'hi', 'hey', 'greetings']):
        return jsonify({'response': f"Hi {user_name}! I can give you advice on when to go outside, what to eat, or explain your health risk. Just ask!"})
    if any(k in message for k in ['who are you', 'what are you']):
        return jsonify({'response': "I'm ClimaCare Bot! I keep an eye on the weather and your health to give you personalized advice."})

    response_lines = [f"Risk Level: {risk} ({latest['risk_percentage']}%)"]
    
    if intent_food:
        reason = f"Temperature is {temp}°C and Humidity is {humidity}%."
        if risk in ['High', 'Critical']:
            advice = "Your risk is high today, so stick to a light diet and make sure to rest."
        elif temp > 30:
            advice = "Focus on hydrating foods like watermelon, cucumber, and fresh juices."
        elif humidity > 75:
            advice = "Avoid heavy or oily foods which can make you feel more sluggish in high humidity."
        else:
            advice = "Enjoy your regular balanced diet, but always keep hydrated!"
        
        response_lines.append(f"Reason: {reason}")
        response_lines.append(f"Recommendation: {advice}")
        
    elif intent_outside:
        reason = f"Current weather is {temp}°C with {humidity}% humidity."
        if risk in ['High', 'Critical']:
            advice = "It is not advisable to stay outdoors for long. Try going outside only early morning or late evening."
        elif temp > 35 or humidity > 80:
            advice = "Conditions are quite extreme. Best to go outside early morning or evening to avoid the peak heat."
        else:
            advice = f"It's mostly safe to go outside right now. {sugg}"
            
        response_lines.append(f"Reason: {reason}")
        response_lines.append(f"Recommendation: {advice}")
        
    elif intent_risk:
        reason = f"This assessment is based on your health profile versus the current {temp}°C temperature and {humidity}% humidity."
        advice = sugg
        response_lines.append(f"Reason: {reason}")
        response_lines.append(f"Recommendation: {advice}")

    else:
        # Fallback dynamic response
        reason = f"Current temperature is {temp}°C and humidity is {humidity}%."
        response_lines.append(f"Reason: {reason}")
        response_lines.append(f"Recommendation: {sugg}")

    # Format the output cleanly
    formatted_response = "- " + "\n- ".join(response_lines)
    
    return jsonify({'response': formatted_response})

if __name__ == '__main__':
    app.run(debug=True)
