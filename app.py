
from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from utils.database import init_db, get_db_connection
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Database initialization
with app.app_context():
    init_db()


# Home Page
@app.route("/")
def home():
    return render_template("index.html")


# Student Registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not name or not email or not password:
            return render_template(
                "register.html",
                message="Please fill all fields!"
            )

        if password != confirm_password:
            return render_template(
                "register.html",
                message="Passwords do not match!"
            )

        if len(password) < 8:
            return render_template(
                "register.html",
                message="Password must contain at least 8 characters!"
            )

        hashed_password = generate_password_hash(password)

        connection = get_db_connection()

        try:
            connection.execute(
                """
                INSERT INTO students (name, email, password)
                VALUES (?, ?, ?)
                """,
                (name, email, hashed_password)
            )

            connection.commit()

            return render_template(
                "register.html",
                message="Registration successful! Please login."
            )

        except Exception as e:

            if "UNIQUE constraint failed" in str(e):
                message = "Email already registered!"
            else:
                message = "Registration failed. Please try again."

            return render_template(
                "register.html",
                message=message
            )

        finally:
            connection.close()

    return render_template("register.html")


# Student Login
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        try:
            student = connection.execute(
                "SELECT * FROM students WHERE email = ?",
                (email,)
            ).fetchone()

            if student and check_password_hash(
                student["password"], password
            ):

                session["student_id"] = student["id"]
                session["student_name"] = student["name"]

                return redirect(url_for("dashboard"))

            return render_template(
                "login.html",
                message="Invalid email or password!"
            )

        finally:
            connection.close()

    return render_template("login.html")


# Student Dashboard
@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        student_name=session["student_name"]
    )


# Student Logout
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# Run Application
if __name__ == "__main__":
    app.run(debug=True, port=5002)
