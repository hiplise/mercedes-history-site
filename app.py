from flask import Flask, jsonify, send_from_directory
import pyodbc
import os

app = Flask(name, static_folder=".", static_url_path="")

DATABASE = os.path.abspath("Mercedes.accdb")

def get_connection():
    connection_string = ( r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
                        rf"DBQ={DATABASE};"
                        ) 
    return pyodbc.connect(connection_string)

@app.route("/")
def home(): return send_from_directory(".", "index.html")

@app.route("/api/cars")
def get_cars():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            Автомобили.Название,
            Автомобили.[Год выпуска],
            Автомобили.Описание,
            Поколения.Обозначение,
            Классы.[Название класса],
            Двигатели.[Название двигателя],
            Двигатели.[Объём двигателя],
            Двигатели.[Тип топлива],
            Двигатели.Мощность
        FROM
            ((Автомобили
            INNER JOIN Классы
            ON Автомобили.[ID класса] = Классы.[ID класса])
            INNER JOIN Двигатели
            ON Автомобили.[ID двигателя] = Двигатели.[ID двигателя])
            INNER JOIN Поколения
            ON Автомобили.[ID поколения] = Поколения.[ID поколения]
    """)

    columns = [column[0] for column in cursor.description]
    cars = [dict(zip(columns, row)) for row in cursor.fetchall()]

    cursor.close()
    connection.close()

    return jsonify(cars)

if name == "main":
    app.run(debug=True)