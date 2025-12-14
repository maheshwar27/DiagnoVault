import PyPDF2
from openpyxl import Workbook
import pandas as pd
import re
import mysql.connector
import matplotlib.pyplot as plt
from datetime import datetime
import matplotlib.dates as mdates
import numpy as np
import sys
import os
from glob import glob

# Function to extract text from PDF
def extract_text_from_pdf(file_path):
    with open(file_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        text = ""
        for page_num in range(len(pdf_reader.pages)):
            page = pdf_reader.pages[page_num]
            text += page.extract_text()
    return text

# Function to save text to Excel
def save_to_excel(text, excel_path='output.xlsx'):
    workbook = Workbook()
    sheet = workbook.active
    lines = text.split('\n')
    for row, line in enumerate(lines, start=1):
        sheet.cell(row=row, column=1, value=line)
    workbook.save(excel_path)

# Function to extract values with units from text
def extract_values_with_units(row_text):
    numeric_pattern = re.compile(
        r'(\d+(\.\d+)?)\D*?(?=(mg/dl|%|g/dl|pg|fL|Million/cu\.mm|mg/dL|g/dL|Cells/cu.mm|cells/cu.mm))')

    # Find all numeric values in the row before the specified text pattern
    numeric_values = [match.group(1) for match in numeric_pattern.finditer(row_text)]

    # Extract units by removing numeric values
    units = re.sub(r'\d+(\.\d+)?', '', row_text).strip()

    # Insert a comma before the following text in the units variable
    units = re.sub(r'(mg/dl|%|g/dl|pg|fL|Million/cu\.mm|mg/dL|g/dL|Cells/cu.mm|cells/cu.mm)', r',\1', units)

    # Remove specified characters from units
    units = re.sub(r'[>\-<]', '', units)

    # Split units by commas, convert to lower case, and remove specified words
    units_list = [word.strip() for word in units.split(' ') if
                  word.strip().lower() not in ['electrical', 'impedance', 'impedence', 'electronic', 'pulse', '&',
                                               'calculated', 'spectrophotometer', 'references']]

    # Join the list back into units
    units = ' '.join(units_list).strip()

    # Check if units contain any of the specified words
    if any(word in units for word in ['Normal', 'Diabetes', 'Prediabetes']):
        return [], []

    # Remove consecutive commas
    units = re.sub(r',{2,}', ',', units)
    units = re.sub(r'[>\-<>()\d]', '', units)
    # Remove space between commas
    units = re.sub(r',\s*,', ',', units)
    units_list = [word.strip() for word in units.split(' ') if
                  word.strip().lower() not in ['electrical', 'impedance', 'impedence', 'electronic', 'pulse', '&',
                                               'calculated', 'spectrophotometer', 'references']]

    # Join the list back into units
    units = ' '.join(units_list).strip()

    # Check if units contain any of the specified words
    if any(word in units for word in ['Normal', 'Diabetes', 'Prediabetes']):
        return [], []

    # (New code) Check if units consist of more than 4 words
    if len(units.split()) > 4:
        glucose_fasting_words = ['GLUCOSE', 'FASTING', 'mg/dL']
        # Keep only words present in 'glucose_fasting_words'
        units_list = [word for word in units_list if word in glucose_fasting_words]
        # If none of the specified words are found, remove the entry
        if not units_list:
            return [], []

    return numeric_values, units


# Function to read and extract values from an Excel file
def read_excel_extract_values(excel_path, date):
    df = pd.read_excel(excel_path, index_col=None)
    extracted_values_list = []

    for column_name in df.columns:
        for index, value in df[column_name].items():
            numeric_values, units = extract_values_with_units(value)

            if numeric_values:
                # Assuming each numeric value is a separate parameter
                for numeric_value in numeric_values:
                    combined_value = f"{numeric_value}, {date}"
                    extracted_values_list.append((f"Parameter_{index}", combined_value, units))

    return extracted_values_list


def myfun(extracted_values1):
   units_list = []
   for parameter_name, combined_value, units1 in extracted_values1:
       if len(units1.split()) > 4:
           print(len(units1.split()))
           glucose_fasting_words = ['GLUCOSE,', 'FASTING', ',mg/dL']
           # Keep only words present in 'glucose_fasting_words'
           units2 = units1.split()
           matched_words = [word for word in units2 if word in glucose_fasting_words]
           if matched_words:
               units_list.append((parameter_name, combined_value, ' '.join(matched_words)))
       else:
           units_list.append((parameter_name, combined_value, units1))
   return units_list
# Function to insert values into the database
def insert_values_to_database(extracted_values, uid):
    mydb = mysql.connector.connect(host='localhost', user='root', passwd='new_Reality', database='mydatabase')
    cur = mydb.cursor()
    variable_list = []
    units_list = []
    search_variable = (f'user_{uid}', uid)
    for parameter_name, combined_value, units in revised:
        x = units.rfind(',')
        y = len(units)
        index = x - y
        variable_list.append(units[0:index])
        units_list.append(units[index + 1:])
    # Assuming you have already populated variable_list and units_list
    for (parameter_name, combined_value, _), new_parameter, new_units in zip(extracted_values, variable_list,
                                                                             units_list):
        combined_value = combined_value.replace(' ', '').replace("'", '')
        new_parameter = new_parameter.replace(' ', '').replace("'", '')
        new_units = new_units.replace(' ', '').replace("'", '')
        cur.execute(f"INSERT INTO {search_variable} (value, parameter) VALUES (%s, %s)",
                    (combined_value, new_parameter),search_variable)

        mydb.commit()



mydb = mysql.connector.connect(host='localhost', user='root', passwd='new_Reality', database='mydatabase')
cur = mydb.cursor()

# for parameter_name, combined_value, units in revised:
#     print(f"Parameter: {parameter_name}, Combined Value: {combined_value}, Units: {units}")


def extraction_dbdata(par_search,uid):
    mydb = mysql.connector.connect(host='localhost', user='root', passwd='new_Reality', database='mydatabase')
    cur = mydb.cursor()
    search_variable=f"user_{uid}",uid
    cur.execute(f"select value from {search_variable} where parameter=%s", (par_search,), search_variable)
    result = cur.fetchall()
    value_list = []
    date_list = []
    for sort in result:
        # Access the first (and only) element in the tuple
        numeric_value = sort[0]

        # Now you can use the find method on the numeric_value
        index = numeric_value.find(',')
        value_list = numeric_value[:index]
        date_list = numeric_value[index:]
    value_arr = np.array(value_list)
    date_arr = np.array(date_list)
    date_arr = ['2023-01-01', '2023-01-02', '2023-01-03', '2023-01-04']
    value_arr = [10, 15, 8, 12]

    # Convert date strings to datetime objects
    date_arr = [datetime.strptime(date, '%Y-%m-%d') for date in date_arr]

    # Plotting
    plt.figure(figsize=(10, 6))
    plt.plot(date_arr, value_arr, marker='o', linestyle='-', color='b', label='Values')

    # Formatting the x-axis to show dates nicely
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    plt.gca().xaxis.set_major_locator(mdates.DayLocator())

    # Rotating date labels for better visibility
    plt.gcf().autofmt_xdate()

    # Adding labels and title
    plt.xlabel('Date')
    plt.ylabel('Values')
    plt.title('Values Against Date')

    # Adding legend
    plt.legend()

    # Show the plot
    plt.show()
def main():
    global uid
    if len(sys.argv) != 3:
        print("Usage: python3 pyextr.py <uid>")
        return None, None

    uid = sys.argv[1]
    print(f"UID received in pyextr.py: {uid}")

    global received_date
    recieved_date = None
    if len(sys.argv) > 1:
        received_date = sys.argv[2]
        print(f"Received date: {received_date}")

    else:
        print("No date argument received")

    return received_date, uid



    # uid = 123  # Replace with the actual UID
    # medical_tests = get_medical_tests(uid)
    # print("Medical tests:", medical_tests)
# Function to get medical tests
def get_medical_tests(uid):
    try:
        with mysql.connector.connect(
                host='localhost', user='root', password='new_Reality', database='mydatabase') as mydb:
            cursor = mydb.cursor()

            query = f"SELECT DISTINCT parameter FROM user_{uid}"
            cursor.execute(query)
            rows = cursor.fetchall()


            parameters_set = set()
            for row in rows:
                parameters = row[0].split(',')[0].strip().lower()
                parameters_set.add(parameters)

            single_parameters = list(parameters_set)
            return single_parameters

    except mysql.connector.Error as error:
        print("Error retrieving data from database:", error)
        return []

    # Usage example
    # uid = 123  # Replace with the actual UID


# medical_tests = get_medical_tests(uid)
# print("Medical tests:", medical_tests)


def get_latest_file(directory, extension):
    files = glob(os.path.join(directory, f'*.{extension}'))
    if not files:
        return None
    return max(files, key=os.path.getctime)
def main():
    global uid
    if len(sys.argv) != 3:
        print("Usage: python3 pyextr.py <uid>")
        return None, None

    uid = sys.argv[1]
    print(f"UID received in pyextr.py: {uid}")

    received_date = None
    if len(sys.argv) > 1:
        received_date = sys.argv[2]
        print(f"Received date: {received_date}")
    else:
        print("No date argument received")

    return received_date, uid

if __name__ == "__main__":
    latest_pdf_file = get_latest_file('/Users/anvesh3124/PycharmProjects/htmltest/uploads', 'pdf')
    pdf_file_path = latest_pdf_file
    excel_path = 'output.xlsx'

    date_got, uid = main()

    extracted_text = extract_text_from_pdf(pdf_file_path)
    save_to_excel(extracted_text, excel_path)

    extracted_values = read_excel_extract_values(excel_path, date_got)
    revised = myfun(extracted_values)
    insert_values_to_database(revised,uid)

    medical_tests = get_medical_tests(uid)
    print("Medical tests:", medical_tests)

    parameter_name = "HAEMOGLOBIN"
    extraction_dbdata(parameter_name, uid)


