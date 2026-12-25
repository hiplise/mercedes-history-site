from flask import Flask, jsonify, send_from_directory, render_template, request, redirect, session
import pyodbc
import os
import uuid
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder=".", static_url_path="")

app.secret_key = "mercedes_admin_secret_key_2026"

DATABASE = os.path.abspath("Mercedes.accdb")
IMAGE_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}

ADMIN_LOGIN = "admin"
ADMIN_PASSWORD = "admin"


# Подключение к Access
def get_connection():
    connection_string = (
        r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
        rf"DBQ={DATABASE};"
    )
    return pyodbc.connect(connection_string)


# Проверка формата фотографии
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Проверка администратора
def is_admin():
    return session.get("admin")


# Главная страница
@app.route("/")
def home():
    return send_from_directory(".", "index.html")


# История
@app.route("/history.html")
def history():
    return send_from_directory(".", "history.html")


# Каталог
@app.route("/models.html")
def models():
    return send_from_directory(".", "models.html")


# Вход
@app.route("/login.html")
def login_page():
    return render_template("login.html")


# Авторизация
@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username")
    password = request.form.get("password")

    if username == ADMIN_LOGIN and password == ADMIN_PASSWORD:
        session["admin"] = True
        return redirect("/admin")

    return render_template(
        "login.html",
        error="Неверный логин или пароль"
    )


# Панель администратора
@app.route("/admin")
def admin():
    if not is_admin():
        return redirect("/login.html")

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT * FROM [Поколения]")
        generations = cursor.fetchall()

        cursor.execute("SELECT * FROM [Классы]")
        classes = cursor.fetchall()

        cursor.execute("SELECT * FROM [Двигатели]")
        engines = cursor.fetchall()

        cursor.execute("SELECT * FROM [Страны]")
        countries = cursor.fetchall()

        cursor.execute("SELECT * FROM [Автомобили]")
        car_rows = cursor.fetchall()

        generation_names = {}

        for item in generations:
            generation_names[item[0]] = item[1]

        cars = []

        for car in car_rows:
            cars.append({
                "id": car[0],
                "name": car[1],
                "generation": generation_names.get(car[2], "Не указано"),
                "year": car[5],
                "photo": car[7]
            })

        stats = {
            "cars": len(car_rows),
            "generations": len(generations),
            "engines": len(engines),
            "classes": len(classes)
        }

        return render_template(
            "admin.html",
            generations=generations,
            classes=classes,
            engines=engines,
            countries=countries,
            cars=cars,
            stats=stats
        )

    finally:
        cursor.close()
        connection.close()


# Добавление поколения
@app.route("/admin/add-generation", methods=["POST"])
def add_generation():
    if not is_admin():
        return redirect("/login.html")

    connection = None
    cursor = None

    try:
        name = request.form.get("name", "").strip()
        start_year = int(request.form.get("start_year"))
        end_year = int(request.form.get("end_year"))
        description = request.form.get("description", "").strip()

        if not name or not description:
            return "Заполните все поля", 400

        if start_year < 1886 or end_year > 2100:
            return "Укажите корректные годы", 400

        if start_year > end_year:
            return "Год начала не может быть больше года окончания", 400

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM [Поколения] WHERE [Обозначение] = ?",
            name
        )

        if cursor.fetchone()[0] > 0:
            return "Такое поколение уже существует", 400

        cursor.execute("""
            INSERT INTO [Поколения]
            ([Обозначение], [Год начала выпуска],
             [Год окончания выпуска], [Описание])
            VALUES (?, ?, ?, ?)
        """, name, start_year, end_year, description)

        connection.commit()

        return redirect("/admin?generation_added=1")

    except ValueError:
        return "Проверьте правильность введённых годов", 400

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Ошибка добавления поколения: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# Добавление класса
@app.route("/admin/add-class", methods=["POST"])
def add_class():
    if not is_admin():
        return redirect("/login.html")

    connection = None
    cursor = None

    try:
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name or not description:
            return "Заполните все поля", 400

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM [Классы] WHERE [Название класса] = ?",
            name
        )

        if cursor.fetchone()[0] > 0:
            return "Такой класс уже существует", 400

        cursor.execute("""
            INSERT INTO [Классы]
            ([Название класса], [Описание])
            VALUES (?, ?)
        """, name, description)

        connection.commit()

        return redirect("/admin?class_added=1")

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Ошибка добавления класса: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# Добавление двигателя
@app.route("/admin/add-engine", methods=["POST"])
def add_engine():
    if not is_admin():
        return redirect("/login.html")

    connection = None
    cursor = None

    try:
        name = request.form.get("name", "").strip()
        volume = request.form.get("volume", "").strip()
        fuel = request.form.get("fuel", "").strip()
        cylinders = int(request.form.get("cylinders"))
        power = int(request.form.get("power"))
        description = request.form.get("description", "").strip()

        if not all([name, volume, fuel, description]):
            return "Заполните все поля", 400

        if cylinders <= 0 or power <= 0:
            return "Количество цилиндров и мощность должны быть больше нуля", 400

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM [Двигатели] WHERE [Название] = ?",
            name
        )

        if cursor.fetchone()[0] > 0:
            return "Такой двигатель уже существует", 400

        cursor.execute("""
            INSERT INTO [Двигатели]
            ([Название], [Объем], [Тип топлива],
             [Количество цилиндров], [Мощность], [Описание])
            VALUES (?, ?, ?, ?, ?, ?)
        """, name, volume, fuel, cylinders, power, description)

        connection.commit()

        return redirect("/admin?engine_added=1")

    except ValueError:
        return "Проверьте количество цилиндров и мощность", 400

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Ошибка добавления двигателя: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# Добавление страны производства
@app.route("/admin/add-country", methods=["POST"])
def add_country():
    if not is_admin():
        return redirect("/login.html")

    connection = None
    cursor = None

    try:
        name = request.form.get("name", "").strip()
        city = request.form.get("city", "").strip()
        description = request.form.get("description", "").strip()

        if not name or not city or not description:
            return "Заполните все поля", 400

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM [Страны]
            WHERE [Название страны] = ? AND [Город] = ?
        """, name, city)

        if cursor.fetchone()[0] > 0:
            return "Такая страна и город уже существуют", 400

        cursor.execute("""
            INSERT INTO [Страны]
            ([Название страны], [Город], [Описание])
            VALUES (?, ?, ?)
        """, name, city, description)

        connection.commit()

        return redirect("/admin?country_added=1")

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Ошибка добавления страны: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# Добавление автомобиля с фотографией
@app.route("/admin/add-car", methods=["POST"])
def add_car():
    if not is_admin():
        return redirect("/login.html")

    connection = None
    cursor = None
    full_path = None

    try:
        name = request.form.get("name")
        year = int(request.form.get("year"))
        generation_id = int(request.form.get("generation_id"))
        class_id = int(request.form.get("class_id"))
        engine_id = int(request.form.get("engine_id"))
        country_id = int(request.form.get("country_id"))
        description = request.form.get("description")

        photo = request.files.get("photo")

        if not name or not description:
            return "Заполните все обязательные поля", 400

        if not photo or photo.filename == "":
            return "Выберите фотографию автомобиля", 400

        if not allowed_file(photo.filename):
            return "Разрешены только JPG, JPEG, PNG и WEBP", 400

        os.makedirs(IMAGE_FOLDER, exist_ok=True)

        safe_name = secure_filename(photo.filename)
        extension = safe_name.rsplit(".", 1)[1].lower()

        filename = f"{uuid.uuid4().hex}.{extension}"
        full_path = os.path.join(IMAGE_FOLDER, filename)

        photo.save(full_path)

        photo_path = "images/" + filename

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO [Автомобили]
            ([Название], [ID поколения], [ID класса],
             [ID двигателя], [Год выпуска], [Описание], [Фото])
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, name, generation_id, class_id,
             engine_id, year, description, photo_path)

        cursor.execute("SELECT @@IDENTITY")
        car_id = cursor.fetchone()[0]

        cursor.execute("""
            INSERT INTO [Производство]
            ([ID автомобиля], [ID страны],
             [Год начала производства], [Год окончания производства])
            VALUES (?, ?, ?, ?)
        """, car_id, country_id, year, year)

        connection.commit()

        return redirect("/admin?success=1")

    except Exception as error:
        if connection:
            connection.rollback()

        if full_path and os.path.exists(full_path):
            os.remove(full_path)

        return f"Ошибка добавления автомобиля: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# Удаление автомобиля
@app.route("/admin/delete-car/<int:car_id>", methods=["POST"])
def delete_car(car_id):
    if not is_admin():
        return redirect("/login.html")

    connection = None
    cursor = None
    photo_path = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT [Фото] FROM [Автомобили] WHERE [ID автомобиля] = ?",
            car_id
        )

        car = cursor.fetchone()

        if not car:
            return "Автомобиль не найден", 404

        photo_path = car[0]

        cursor.execute(
            "DELETE FROM [Производство] WHERE [ID автомобиля] = ?",
            car_id
        )

        cursor.execute(
            "DELETE FROM [Автомобили] WHERE [ID автомобиля] = ?",
            car_id
        )

        connection.commit()

        if photo_path:
            cursor.execute(
                "SELECT COUNT(*) FROM [Автомобили] WHERE [Фото] = ?",
                photo_path
            )

            count = cursor.fetchone()[0]

            if count == 0:
                full_path = os.path.join(
                    os.path.dirname(os.path.abspath(__file__)),
                    photo_path
                )

                if os.path.isfile(full_path):
                    os.remove(full_path)

        return redirect("/admin?deleted=1")

    except Exception as error:
        if connection:
            connection.rollback()

        return f"Ошибка удаления автомобиля: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# Редактирование автомобиля
@app.route("/admin/edit-car/<int:car_id>", methods=["GET", "POST"])
def edit_car(car_id):
    if not is_admin():
        return redirect("/login.html")

    connection = None
    cursor = None
    new_photo_path = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        if request.method == "POST":
            name = request.form.get("name")
            year = int(request.form.get("year"))
            generation_id = int(request.form.get("generation_id"))
            class_id = int(request.form.get("class_id"))
            engine_id = int(request.form.get("engine_id"))
            description = request.form.get("description")

            if not name or not description:
                return "Заполните обязательные поля", 400

            cursor.execute(
                "SELECT [Фото] FROM [Автомобили] WHERE [ID автомобиля] = ?",
                car_id
            )

            old_car = cursor.fetchone()

            if not old_car:
                return "Автомобиль не найден", 404

            old_photo_path = old_car[0]
            photo = request.files.get("photo")

            if photo and photo.filename:
                if not allowed_file(photo.filename):
                    return "Разрешены только JPG, JPEG, PNG и WEBP", 400

                os.makedirs(IMAGE_FOLDER, exist_ok=True)

                safe_name = secure_filename(photo.filename)
                extension = safe_name.rsplit(".", 1)[1].lower()

                filename = f"{uuid.uuid4().hex}.{extension}"
                new_photo_path = os.path.join(IMAGE_FOLDER, filename)

                photo.save(new_photo_path)
                photo_path = "images/" + filename
            else:
                photo_path = old_photo_path

            cursor.execute("""
                UPDATE [Автомобили]
                SET [Название] = ?,
                    [ID поколения] = ?,
                    [ID класса] = ?,
                    [ID двигателя] = ?,
                    [Год выпуска] = ?,
                    [Описание] = ?,
                    [Фото] = ?
                WHERE [ID автомобиля] = ?
            """, name, generation_id, class_id, engine_id,
                 year, description, photo_path, car_id)

            connection.commit()

            if new_photo_path and old_photo_path:
                cursor.execute(
                    "SELECT COUNT(*) FROM [Автомобили] WHERE [Фото] = ?",
                    old_photo_path
                )

                count = cursor.fetchone()[0]

                if count == 0:
                    old_full_path = os.path.join(
                        os.path.dirname(os.path.abspath(__file__)),
                        old_photo_path
                    )

                    if os.path.isfile(old_full_path):
                        os.remove(old_full_path)

            return redirect("/admin?updated=1")

        cursor.execute(
            "SELECT * FROM [Автомобили] WHERE [ID автомобиля] = ?",
            car_id
        )

        car = cursor.fetchone()

        if not car:
            return "Автомобиль не найден", 404

        cursor.execute("SELECT * FROM [Поколения]")
        generations = cursor.fetchall()

        cursor.execute("SELECT * FROM [Классы]")
        classes = cursor.fetchall()

        cursor.execute("SELECT * FROM [Двигатели]")
        engines = cursor.fetchall()

        return render_template(
            "edit_car.html",
            car=car,
            generations=generations,
            classes=classes,
            engines=engines
        )

    except Exception as error:
        if connection:
            connection.rollback()

        if new_photo_path and os.path.exists(new_photo_path):
            os.remove(new_photo_path)

        return f"Ошибка редактирования автомобиля: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# Выход
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# Получение автомобилей из Access
@app.route("/api/cars")
def get_cars():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT * FROM [Автомобили]")
        car_rows = cursor.fetchall()

        cursor.execute("SELECT * FROM [Двигатели]")
        engine_rows = cursor.fetchall()

        engines = {}

        for engine in engine_rows:
            engines[engine[0]] = engine

        cars = []

        for car in car_rows:
            engine = engines.get(car[4])

            result = {
                "ID": car[0],
                "Название": car[1],
                "Год выпуска": car[5],
                "Описание": car[6],
                "Фото": car[7]
            }

            if engine:
                result["Двигатель"] = engine[1]
                result["Объем"] = engine[2]
                result["Тип топлива"] = engine[3]
                result["Мощность"] = engine[5]

            cars.append(result)

        return jsonify(cars)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6799, debug=True)
