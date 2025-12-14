from flask import Flask, request, render_template, redirect,flash ,session
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import subprocess
# import PyPDF2
# from reportlab.pdfgen import canvas
# from reportlab.lib.pagesizes import letter
# from reportlab.lib.units import inch
# from PIL import Image
# from reportlab.pdfgen import canvas
# from reportlab.lib.pagesizes import letter
# from reportlab.lib.units import inch
import os
# import pandas as pd
# import re
# from openpyxl import Workbook
import mysql.connector
from werkzeug.utils import secure_filename
from glob import glob
from pyextr import get_medical_tests

app = Flask(__name__)

app.secret_key = 'yamananda'

# MySQL configurations
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'  # Enter your MySQL username
app.config['MYSQL_PASSWORD'] = 'new_Reality'  # Enter your MySQL password
app.config['MYSQL_DB'] = 'mydatabase'  # Enter your MySQL database name

mysql = MySQL(app)

# Route for login page
@app.route('/')
def login():
    return render_template('login.html')

# Route for submitting login credentials
@app.route('/login_submit', methods=['POST'])
def login_submit():
    if request.method == 'POST':
            username = request.form['username']
            password = request.form['password']
            # doctor = request.form['doctor']
            # patient = request.form['patient']
            user_select=request.form['userType']

            if user_select == "doctor":
                cur = mysql.connection.cursor()
                cur.execute("SELECT * FROM doc WHERE Uname = %s", (username,))
                user = cur.fetchone()
                imr = user[7]
                session ['imr'] = imr
                if user and check_password_hash(user[6], password):
                   return render_template('select_patient.html')
            elif user_select == "patient":
                cur = mysql.connection.cursor()
                cur.execute("SELECT * FROM reg WHERE Uname = %s", (username,))
                user = cur.fetchone()
                if user and check_password_hash(user[3], password):
                    # Get the uid from the user data fetched from the database
                    cur.execute("SELECT * FROM details WHERE Uname = %s", (username,))
                    details = cur.fetchone()
                    uid = details[0]  # Assuming UID is at index 0 in the user tuple

                    # Save the uid to the session
                    session['uid'] = uid

                    # Close the cursor
                    cur.close()

                    # Pass uid as an argument to pyextr.py using subprocess.run
                    try:
                        # subprocess.run(['python3', 'pyextr.py', str(uid)])
                        return redirect('/main_page')

                    except Exception as e:
                        return f"Error processing UID: {str(e)}"
                else:
                    return "Invalid username or password"

    return render_template('main_page.html')


@app.route('/select_user_type')
def select_user_type():
    return render_template('dorp.html')


# Route for registration page
@app.route('/patient_register')
def register():
    return render_template('register.html')

# Route for doctor registration
@app.route('/doctor_register')
def doctor_registration():
    return render_template('register0.html')  # Render the doctor registration page

# # Route for registration page
# @app.route('/register')
# def register():
#     return render_template('register.html')

# Route to render select_patients.html
@app.route('/select_patients')
def select_patients():
    imr = session.get('imr')
    if imr:
        cursor = mysql.cursor(dictionary=True)
        # Fetch abha number from the p_d table based on imr
        cursor.execute("SELECT abha FROM p_d WHERE IMR = %s", (imr,))
        abha = cursor.fetchone()

        if abha:
            # Use the retrieved abha number to fetch patients' details from reg table
            cursor.execute("SELECT Pname, abha FROM reg ")
            patients = cursor.fetchall()

            return render_template('select_patients.html', patients=patients)

    return "Invalid IMR or patient not found"


# Route to process selected patient ID
@app.route('/process_selected_patient', methods=['POST'])
def process_selected_patient():
    selected_patient = request.form['selectedPatient']
    # Use the selected_patient variable for further processing
    return f"Selected patient ID: {selected_patient}"

@app.route('/register_submit', methods=['POST'])
def register_submit():
    if request.method == 'POST':
        # Retrieve form data
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone']
        abha_number = request.form['abha_number']

        # Validation
        if not (username and email and password and name and age and gender and phone):
            return "All fields are required. Please fill in all the details."

        try:
            age = int(age)
            if age <= 0:
                return "Age must be a positive number."
            elif age > 100:
                return "Enter correct age."
        except ValueError:
            return "Age must be a number."

        # Hash password
        hashed_password = generate_password_hash(password)

        # Database insertion
        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO reg (Uname, Pname, email, password, age, gender, phone,abha) VALUES (%s, %s, %s, %s, %s, %s, %s,%s)",
            (username, name, email, hashed_password, age, gender, phone,abha_number))
        cur.execute(
            "INSERT INTO details (Uname, password) VALUES (%s, %s)",
            (username, hashed_password,))
        cur.execute("SELECT uid FROM details WHERE Uname = %s", (username,))

        uid = cur.fetchone()[0]  # Fetching uid

        # Create table with user ID (uid)
        create_table_query = f"CREATE TABLE user_{uid} (parameter varchar(200), value VARCHAR(200), tid int auto_increment primary key)"
        cur.execute(create_table_query)

        mysql.connection.commit()
        cur.close()

        return render_template('login.html')  # Redirect to login page after registration

@app.route('/register_submit0', methods=['POST'])
def register_submit0():
    if request.method == 'POST':
        # Retrieve form data
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        name = request.form['name']
        age = request.form['age']
        gender = request.form['gender']
        phone = request.form['phone']
        doc_number = request.form['doc_number']

        # Validation
        if not (username and email and password and name and age and gender and phone):
            return "All fields are required. Please fill in all the details."

        try:
            age = int(age)
            if age <= 0:
                return "Age must be a positive number."
            elif age > 100:
                return "Enter correct age."
        except ValueError:
            return "Age must be a number."

        # Hash password
        hashed_password = generate_password_hash(password)

        # Database insertion
        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO doc (Uname, Dname, email, password, age, gender, phone,IMR) VALUES (%s, %s, %s, %s, %s, %s, %s,%s)",
            (username, name, email, hashed_password, age, gender, phone,doc_number))


        mysql.connection.commit()
        cur.close()

        return render_template('login.html')  # Redirect to login page after registration

# Route for main page after successful login
@app.route('/main_page')
def main_page():
    return render_template('main_page.html')

# Set the upload folder path
UPLOAD_FOLDER = 'uploads'  # Create a folder named 'uploads' in your project directory
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


# Route for submitting a PDF file
def get_latest_file(directory, extension):
    files = glob(os.path.join(directory, f'*.{extension}'))
    if not files:
        return None
    return max(files, key=os.path.getctime)

# Route for submitting a PDF file
@app.route('/submit_pdf', methods=['POST'])
def submit_pdf():
    if request.method == 'POST':
        if 'pdf_upload' not in request.files:
            flash('No file part')
            return redirect(request.url)

        uploaded_file = request.files['pdf_upload']
        if uploaded_file.filename == '':
            flash('No selected file')
            return redirect(request.url)

        if uploaded_file:
            filename = secure_filename(uploaded_file.filename)
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            uploaded_file.save(file_path)

            latest_pdf_file = get_latest_file(UPLOAD_FOLDER, 'pdf')

            if latest_pdf_file:
                try:

                    return redirect('/results_page')
                except Exception as e:
                    flash(f"Error processing the file: {str(e)}")
                    return redirect(request.url)
            else:
                flash('No PDF file found')
                return redirect(request.url)
    uid = session.get('uid')
    return render_template('main_page.html')




# Route for submitting the date
@app.route('/submit_date', methods=['POST'])
def submit_date():
    uid = session.get('uid')
    print(f"UID: {uid}")

    if request.method == 'POST':
        if 'date' not in request.json:
            flash('No date received')
            print('No date received')
            return redirect('/error_page')

        selectedDate = request.json['date']
        print(f"Selected date: {selectedDate}")

        if not selectedDate:
            flash('Invalid date received')
            print('Invalid date received')
            return redirect('/error_page')

        try:
            # Execute pyextr.py script with the selected date and uid as arguments
            subprocess.run(['python3', 'pyextr.py', str(uid), selectedDate])
            print('Pyextr.py executed successfully')
            return redirect('/success_page')
        except Exception as e:
            flash(f"Error processing the date: {str(e)}")
            print(f"Error processing the date: {str(e)}")
            return redirect('/error_page')
            return redirect('/main_page.html')
    return render_template('date_form.html')




# Route for results page
@app.route('/reports_page')
def reports_page():
    uid = session.get('uid')
    if uid:
        single_parameters = get_medical_tests(uid)
        parameter_list = single_parameters  # Replace this with your actual list of parameters
    else:
        return redirect('/')
    return render_template('reports.html', parameter_list=parameter_list)

@app.route('/add_doctor_page')
def add_doctor_page():
    return render_template('add_doctor_page.html')

@app.route('/add_doctor', methods=['GET', 'POST'])
def add_doctor():
    uid = session.get('uid')
    if request.method == 'POST':
        doctor_name = request.form['doctor_name']
        imr_number = request.form['imr_number']

        cur = mysql.connection.cursor()

        # Get IMR of the doctor from the 'doc' table using 'imr_number'
        cur.execute("SELECT IMR FROM doc WHERE IMR = %s", (imr_number,))
        doctor = cur.fetchone()


        if doctor:
            cur.execute("SELECT Uname FROM details where uid = %s", (uid,))
            details = cur.fetchone()
            # Get the 'abha' of the user from the 'reg' table using 'uid'
            cur.execute("SELECT * FROM reg WHERE Uname = %s", (details[0],))
            abha = cur.fetchone()

            if abha:
                # Insert into 'p_d' table with the retrieved values
                cur.execute("INSERT INTO p_d (IMR, abha) VALUES (%s, %s)", (imr_number, abha[7]))
                mysql.connection.commit()
                cur.close()

                flash('Doctor added successfully!', 'success')

                return render_template('main_page.html')

    return render_template('add_doctor_page.html')




if __name__ == '__main__':
    app.run(debug=True)