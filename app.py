from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import pickle
import numpy as np
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'secretkey'

PROFILE_PIC_FOLDER = 'static/profile_pics/'
os.makedirs(PROFILE_PIC_FOLDER, exist_ok=True)
app.config['PROFILE_PIC_FOLDER'] = PROFILE_PIC_FOLDER

with open('model.pkl', 'rb') as f:
    data = pickle.load(f)
    model = data['model']
    scaler = data['scaler']

allowed_users = ['Amulya', 'Sana', 'Srija']

def init_sqlite_db():
    con = sqlite3.connect('users.db')
    cur = con.cursor()

    cur.execute('''CREATE TABLE IF NOT EXISTS users (
        first_name TEXT, 
        last_name TEXT, 
        email TEXT PRIMARY KEY, 
        password TEXT
    )''')

    cur.execute("PRAGMA table_info(users)")
    columns = [info[1] for info in cur.fetchall()]
    if 'profile_pic' not in columns:
        cur.execute("ALTER TABLE users ADD COLUMN profile_pic TEXT")

    con.commit()
    con.close()

init_sqlite_db()

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if username in allowed_users and password == '1234':
            session['user'] = username
            session['pic'] = ''
            return redirect(url_for('choice'))

        con = sqlite3.connect('users.db')
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?", (username, password))
        result = cur.fetchone()
        con.close()

        if result:
            session['user'] = result[0]  # first_name
            session['pic'] = result[4] if len(result) > 4 else ''
            return redirect(url_for('choice'))
        else:
            return render_template('login.html', error="Invalid username or password.")

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect(url_for('register'))

        file = request.files.get('profile_pic')
        pic_filename = ''
        if file and file.filename != '':
            pic_filename = email + os.path.splitext(file.filename)[1]
            file.save(os.path.join(app.config['PROFILE_PIC_FOLDER'], pic_filename))

        con = sqlite3.connect('users.db')
        try:
            con.execute("INSERT INTO users (first_name, last_name, email, password, profile_pic) VALUES (?, ?, ?, ?, ?)",
                        (first_name, last_name, email, password, pic_filename))
            con.commit()
            flash("Registered successfully! Please login.", "success")
        except sqlite3.IntegrityError:
            flash("Email already exists. Try logging in.", "warning")
        finally:
            con.close()

        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/choice')
def choice():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('choice.html')

@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if 'user' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        try:
            glucose = float(request.form['glucose'])
            weight = float(request.form['weight'])
            height = float(request.form['height'])
            age = float(request.form['age'])

            bmi = weight / ((height / 100) ** 2)
            values = [glucose, bmi, age]
            scaled_values = scaler.transform([values])
            prediction = model.predict(scaled_values)[0]
            result = 'Diabetic' if prediction == 1 else 'Not Diabetic'
            return render_template('predict_result.html', result=result, bmi=round(bmi, 1))
        except:
            return render_template('predict.html', error="Please enter valid numeric inputs.")
    return render_template('predict.html')

@app.route('/early_detect', methods=['GET', 'POST'])
def early_detect():
    if 'user' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        session['meals'] = request.form['meals']
        session['water'] = request.form['water']
        session['smoke'] = request.form['smoke']
        session['exercise'] = request.form['exercise']
        session['family'] = request.form['family']
        return redirect(url_for('early_detect_part2'))
    return render_template('early_detect.html')

@app.route('/early_detect_part2', methods=['GET', 'POST'])
def early_detect_part2():
    if 'user' not in session:
        return redirect(url_for('login'))
    if request.method == 'POST':
        data = {
            'meals': session['meals'],
            'water': session['water'],
            'smoke': session['smoke'],
            'exercise': session['exercise'],
            'family': session['family'],
            'urination': request.form['urination'],
            'thirst': request.form['thirst'],
            'weight_loss': request.form['weight_loss'],
            'fatigue': request.form['fatigue'],
            'blurred': request.form['blurred']
        }

        risk = 0
        advice = []

        if data['meals'] == 'no':
            risk += 1
            advice.append("Eat balanced meals on time to stabilize blood sugar.")
        if int(data['water']) < 5:
            risk += 1
            advice.append("Increase water intake to 6-8 glasses per day.")
        if data['smoke'] == 'yes':
            risk += 1
            advice.append("Quit smoking to lower diabetes risk.")
        if int(data['exercise']) < 2:
            risk += 1
            advice.append("Aim for 30 min of exercise, 4-5 days a week.")
        if data['family'] == 'yes':
            risk += 1
            advice.append("Get regular blood sugar checkups due to family history.")

        symptom_count = 0
        for key in ['urination', 'thirst', 'weight_loss', 'fatigue', 'blurred']:
            if data[key] == 'yes':
                risk += 1
                symptom_count += 1
                if key == 'urination':
                    advice.append("Frequent urination? Get a fasting blood sugar test.")
                elif key == 'thirst':
                    advice.append("Excessive thirst? Test your blood sugar soon.")
                elif key == 'weight_loss':
                    advice.append("Unintentional weight loss? Get evaluated promptly.")
                elif key == 'fatigue':
                    advice.append("Persistent fatigue? Improve sleep and check sugar.")
                elif key == 'blurred':
                    advice.append("Blurred vision? Get your eyes and sugar levels tested.")

        if risk >= 6:
            message = "⚠️ High Risk — Visit a doctor immediately for blood tests and checkup."
        elif risk >= 3:
            message = "🟠 Moderate Risk — Adjust lifestyle, monitor sugar, and consult soon."
        else:
            message = "🟢 Low Risk — Well done! You're taking good care of your health. Keep it up! 👍"

        if symptom_count >= 2:
            advice.append("Multiple symptoms detected — prioritize medical screening.")

        return render_template('early_result.html', message=message, advice=advice)

    return render_template('early_detect_part2.html')

if __name__ == '__main__':
    app.run(debug=True)
