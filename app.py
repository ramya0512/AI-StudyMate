
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, send_file, abort
)
import os
from google import genai
from dotenv import load_dotenv
import uuid
import sqlite3
from datetime import date
import zipfile
import io
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from utils.database import init_db, get_db_connection
from config import Config

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

client = genai.Client(api_key=api_key) if api_key else None
app = Flask(__name__)
app.config.from_object(Config)

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path, "static", "uploads"
)

app.config["MATERIAL_FOLDER"] = os.path.join(
    app.instance_path, "study_materials"
)

app.config["MAX_CONTENT_LENGTH"] = 22 * 1024 * 1024

MAX_IMAGE_SIZE = 2 * 1024 * 1024
MAX_MATERIAL_SIZE = 20 * 1024 * 1024

ALLOWED_IMAGES = {"png", "jpg", "jpeg"}
ALLOWED_MATERIALS = {"pdf", "doc", "docx"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(app.config["MATERIAL_FOLDER"], exist_ok=True)
os.makedirs(app.instance_path, exist_ok=True)


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def initialize_study_materials():

    connection = get_db_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS study_materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL,
                file_path TEXT NOT NULL,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (student_id)
                    REFERENCES students(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (subject_id)
                    REFERENCES subjects(id)
                    ON DELETE CASCADE
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_material_student_subject
            ON study_materials(student_id, subject_id)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_material_uploaded
            ON study_materials(uploaded_at)
        """)

        connection.commit()

    finally:
        connection.close()


with app.app_context():
    init_db()
    initialize_study_materials()

# --------------------------------------------------
# LEARNING GOALS DATABASE
# --------------------------------------------------

def initialize_learning_goals():

    connection = get_db_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS learning_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                goal_title TEXT NOT NULL,
                subject TEXT NOT NULL,
                target_date TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (student_id)
                    REFERENCES students(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    finally:
        connection.close()

# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def is_logged_in():
    return "student_id" in session


def allowed_extension(filename, allowed_extensions):

    if "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension in allowed_extensions


def get_owned_subject(connection, subject_id):

    return connection.execute("""
        SELECT *
        FROM subjects
        WHERE id = ? AND student_id = ?
    """, (
        subject_id,
        session["student_id"]
    )).fetchone()


def get_owned_material(connection, material_id):

    return connection.execute("""
        SELECT m.*, s.subject_name
        FROM study_materials m
        JOIN subjects s ON s.id = m.subject_id
        WHERE m.id = ?
        AND m.student_id = ?
        AND s.student_id = ?
    """, (
        material_id,
        session["student_id"],
        session["student_id"]
    )).fetchone()


def validate_material_content(filename, data):

    extension = filename.rsplit(".", 1)[1].lower()

    if extension == "pdf":
        return data.startswith(b"%PDF-")

    if extension == "doc":
        # Microsoft Word legacy OLE document signature
        return data.startswith(
            bytes.fromhex("D0CF11E0A1B11AE1")
        )

    if extension == "docx":

        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                return (
                    "word/document.xml" in archive.namelist()
                    and archive.testzip() is None
                )
        except (zipfile.BadZipFile, OSError):
            return False

    return False


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# --------------------------------------------------
# STUDENT REGISTRATION
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password", ""
        )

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

            connection.execute("""
                INSERT INTO students (name, email, password)
                VALUES (?, ?, ?)
            """, (
                name,
                email,
                hashed_password
            ))

            connection.commit()

            return render_template(
                "register.html",
                message="Registration successful! Please login."
            )

        except sqlite3.IntegrityError:

            return render_template(
                "register.html",
                message="Email already registered!"
            )

        except Exception:

            connection.rollback()

            return render_template(
                "register.html",
                message="Registration failed. Please try again."
            )

        finally:
            connection.close()

    return render_template("register.html")


# --------------------------------------------------
# STUDENT LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        connection = get_db_connection()

        try:

            student = connection.execute("""
                SELECT *
                FROM students
                WHERE email = ?
            """, (email,)).fetchone()

            if student and check_password_hash(
                student["password"], password
            ):

                session.clear()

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


# --------------------------------------------------
# STUDENT PROFILE
# --------------------------------------------------

@app.route("/profile", methods=["GET", "POST"])
def profile():

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            college = request.form.get("college", "").strip()
            department = request.form.get(
                "department", ""
            ).strip()

            year = request.form.get(
                "year_of_study", ""
            ).strip()

            interests = request.form.get(
                "learning_interests", ""
            ).strip()

            if not name:

                flash("Name is required!", "error")
                return redirect(url_for("profile"))

            image = request.files.get("profile_picture")
            image_path = None

            if image and image.filename:

                filename = secure_filename(image.filename)

                if not allowed_extension(
                    filename, ALLOWED_IMAGES
                ):

                    flash(
                        "Only JPG, JPEG and PNG images are allowed!",
                        "error"
                    )

                    return redirect(url_for("profile"))

                image_data = image.read(MAX_IMAGE_SIZE + 1)

                if len(image_data) > MAX_IMAGE_SIZE:

                    flash("Image must be below 2 MB!", "error")

                    return redirect(url_for("profile"))

                extension = filename.rsplit(".", 1)[1].lower()

                unique_filename = (
                    f"{uuid.uuid4().hex}.{extension}"
                )

                image.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        unique_filename
                    )
                )

                image_path = "uploads/" + unique_filename

            if image_path:

                connection.execute("""
                    UPDATE students
                    SET name = ?,
                        college = ?,
                        department = ?,
                        year_of_study = ?,
                        learning_interests = ?,
                        profile_picture = ?
                    WHERE id = ?
                """, (
                    name,
                    college,
                    department,
                    year,
                    interests,
                    image_path,
                    session["student_id"]
                ))

            else:

                connection.execute("""
                    UPDATE students
                    SET name = ?,
                        college = ?,
                        department = ?,
                        year_of_study = ?,
                        learning_interests = ?
                    WHERE id = ?
                """, (
                    name,
                    college,
                    department,
                    year,
                    interests,
                    session["student_id"]
                ))

            connection.commit()

            session["student_name"] = name

            flash("Profile updated successfully!", "success")

            return redirect(url_for("profile"))

        student = connection.execute("""
            SELECT id, name, email, college, department,
                   year_of_study, learning_interests,
                   profile_picture
            FROM students
            WHERE id = ?
        """, (session["student_id"],)).fetchone()

        return render_template(
            "profile.html",
            student=student
        )

    finally:
        connection.close()


# --------------------------------------------------
# STUDENT DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        student = connection.execute("""
            SELECT name, profile_picture
            FROM students
            WHERE id = ?
        """, (session["student_id"],)).fetchone()

        if not student:

            session.clear()

            return redirect(url_for("login"))

        session["student_name"] = student["name"]

        subjects_count = connection.execute("""
            SELECT COUNT(*) AS total
            FROM subjects
            WHERE student_id = ?
        """, (session["student_id"],)).fetchone()["total"]

        topic_stats = connection.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(
                    CASE WHEN t.status = 'Completed'
                    THEN 1 ELSE 0 END
                ) AS completed
            FROM syllabus_topics t
            JOIN subjects s ON s.id = t.subject_id
            WHERE s.student_id = ?
        """, (session["student_id"],)).fetchone()

        total_topics = topic_stats["total"] or 0
        completed_topics = topic_stats["completed"] or 0

        progress = (
            round(completed_topics / total_topics * 100)
            if total_topics else 0
        )
        print("Completed Topics:", completed_topics)
        print("Total Topics:", total_topics)
        print("Progress:", progress)

        materials_count = connection.execute("""
            SELECT COUNT(*) AS total
            FROM study_materials
            WHERE student_id = ?
        """, (session["student_id"],)).fetchone()["total"]

        recent_materials = connection.execute("""
            SELECT m.*, s.subject_name
            FROM study_materials m
            JOIN subjects s ON s.id = m.subject_id
            WHERE m.student_id = ?
            ORDER BY m.uploaded_at DESC
            LIMIT 5
        """, (session["student_id"],)).fetchall()

        return render_template(
            "dashboard.html",
            student_name=student["name"],
            profile_picture=student["profile_picture"],
            subjects_count=subjects_count,
            total_topics=total_topics,
            completed_topics=completed_topics,
            progress=progress,
            materials_count=materials_count,
            recent_materials=recent_materials
        )

    finally:
        connection.close()


# --------------------------------------------------
# SUBJECT MANAGEMENT
# --------------------------------------------------

@app.route("/subjects")
def subjects():

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        student_subjects = connection.execute("""
            SELECT *
            FROM subjects
            WHERE student_id = ?
            ORDER BY created_at DESC
        """, (session["student_id"],)).fetchall()

        return render_template(
            "subjects.html",
            subjects=student_subjects
        )

    finally:
        connection.close()


# --------------------------------------------------
# ADD SUBJECT
# --------------------------------------------------

@app.route("/add_subject", methods=["POST"])
def add_subject():

    if not is_logged_in():
        return redirect(url_for("login"))

    subject_name = request.form.get(
        "subject_name", ""
    ).strip()

    subject_code = request.form.get(
        "subject_code", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    if not subject_name:

        flash("Please enter a subject name.", "error")

        return redirect(url_for("subjects"))

    connection = get_db_connection()

    try:

        connection.execute("""
            INSERT INTO subjects
            (student_id, subject_name, subject_code, description)
            VALUES (?, ?, ?, ?)
        """, (
            session["student_id"],
            subject_name,
            subject_code,
            description
        ))

        connection.commit()

        flash("Subject added successfully!", "success")

    except Exception:

        connection.rollback()

        flash("Unable to add subject.", "error")

    finally:
        connection.close()

    return redirect(url_for("subjects"))


# --------------------------------------------------
# SUBJECT TOPICS AND LEARNING PROGRESS
# --------------------------------------------------

@app.route("/subject/<int:subject_id>")
def subject_topics(subject_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        subject = get_owned_subject(
            connection, subject_id
        )

        if not subject:

            flash("Subject not found.", "error")

            return redirect(url_for("subjects"))

        topics = connection.execute("""
            SELECT *
            FROM syllabus_topics
            WHERE subject_id = ?
            ORDER BY id ASC
        """, (subject_id,)).fetchall()

        total_topics = len(topics)

        completed_topics = sum(
            1 for topic in topics
            if (topic["status"] or "").strip() == "Completed"
        )

        in_progress_topics = sum(
            1 for topic in topics
            if (topic["status"] or "").strip() == "In Progress"
        )

        # Existing topics are initially saved as "Pending".
        # Count Pending (and legacy Not Started) as not started.
        not_started_topics = sum(
            1 for topic in topics
            if (topic["status"] or "").strip() in ("Pending", "Not Started")
        )

        progress = (
            round(completed_topics / total_topics * 100)
            if total_topics else 0
        )

        return render_template(
            "subject_topics.html",
            subject=subject,
            topics=topics,
            total_topics=total_topics,
            completed_topics=completed_topics,
            in_progress_topics=in_progress_topics,
            not_started_topics=not_started_topics,
            progress=progress
        )

    finally:
        connection.close()


# --------------------------------------------------
# ADD SYLLABUS TOPIC
# --------------------------------------------------

@app.route(
    "/subject/<int:subject_id>/add_topic",
    methods=["POST"]
)
def add_topic(subject_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    topic_name = request.form.get(
        "topic_name", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    if not topic_name:

        flash("Topic name is required!", "error")

        return redirect(url_for(
            "subject_topics",
            subject_id=subject_id
        ))

    connection = get_db_connection()

    try:

        subject = get_owned_subject(
            connection, subject_id
        )

        if not subject:

            flash("Subject not found.", "error")

            return redirect(url_for("subjects"))

        connection.execute("""
            INSERT INTO syllabus_topics
            (subject_id, topic_name, description, status)
            VALUES (?, ?, ?, 'Pending')
        """, (
            subject_id,
            topic_name,
            description
        ))

        connection.commit()

        flash("Topic added successfully!", "success")

    except Exception:

        connection.rollback()

        flash("Unable to add topic.", "error")

    finally:
        connection.close()

    return redirect(url_for(
        "subject_topics",
        subject_id=subject_id
    ))


# --------------------------------------------------
# EDIT SYLLABUS TOPIC
# --------------------------------------------------

@app.route(
    "/subject/<int:subject_id>/edit_topic/<int:topic_id>",
    methods=["POST"]
)
def edit_topic(subject_id, topic_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    topic_name = request.form.get(
        "topic_name", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    if not topic_name:

        flash("Topic name is required!", "error")

        return redirect(url_for(
            "subject_topics",
            subject_id=subject_id
        ))

    connection = get_db_connection()

    try:

        topic = connection.execute("""
            SELECT t.id
            FROM syllabus_topics t
            JOIN subjects s ON t.subject_id = s.id
            WHERE t.id = ?
            AND s.id = ?
            AND s.student_id = ?
        """, (
            topic_id,
            subject_id,
            session["student_id"]
        )).fetchone()

        if not topic:

            flash("Topic not found.", "error")

            return redirect(url_for("subjects"))

        connection.execute("""
            UPDATE syllabus_topics
            SET topic_name = ?, description = ?
            WHERE id = ? AND subject_id = ?
        """, (
            topic_name,
            description,
            topic_id,
            subject_id
        ))

        connection.commit()

        flash("Topic updated successfully!", "success")

    except Exception:

        connection.rollback()

        flash("Unable to update topic.", "error")

    finally:
        connection.close()

    return redirect(url_for(
        "subject_topics",
        subject_id=subject_id
    ))


# --------------------------------------------------
# DELETE SYLLABUS TOPIC
# --------------------------------------------------

@app.route(
    "/subject/<int:subject_id>/delete_topic/<int:topic_id>",
    methods=["POST"]
)
def delete_topic(subject_id, topic_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        topic = connection.execute("""
            SELECT t.id
            FROM syllabus_topics t
            JOIN subjects s ON t.subject_id = s.id
            WHERE t.id = ?
            AND s.id = ?
            AND s.student_id = ?
        """, (
            topic_id,
            subject_id,
            session["student_id"]
        )).fetchone()

        if not topic:

            flash("Topic not found.", "error")

            return redirect(url_for("subjects"))

        connection.execute("""
            DELETE FROM syllabus_topics
            WHERE id = ? AND subject_id = ?
        """, (topic_id, subject_id))

        connection.commit()

        flash("Topic deleted successfully!", "success")

    except Exception:

        connection.rollback()

        flash("Unable to delete topic.", "error")

    finally:
        connection.close()

    return redirect(url_for(
        "subject_topics",
        subject_id=subject_id
    ))


# --------------------------------------------------
# TOGGLE TOPIC COMPLETION
# --------------------------------------------------

@app.route(
    "/subject/<int:subject_id>/toggle_topic/<int:topic_id>",
    methods=["POST"]
)
def toggle_topic(subject_id, topic_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        topic = connection.execute("""
            SELECT t.id, t.status
            FROM syllabus_topics t
            JOIN subjects s ON t.subject_id = s.id
            WHERE t.id = ?
            AND s.id = ?
            AND s.student_id = ?
        """, (
            topic_id,
            subject_id,
            session["student_id"]
        )).fetchone()

        if not topic:

            flash("Topic not found.", "error")

            return redirect(url_for("subjects"))

        new_status = (
            "Pending"
            if topic["status"] == "Completed"
            else "Completed"
        )

        connection.execute("""
            UPDATE syllabus_topics
            SET status = ?
            WHERE id = ? AND subject_id = ?
        """, (
            new_status,
            topic_id,
            subject_id
        ))

        connection.commit()

        flash(
            f"Topic marked as {new_status}!",
            "success"
        )

    except Exception:

        connection.rollback()

        flash("Unable to update topic status.", "error")

    finally:
        connection.close()

    return redirect(url_for(
        "subject_topics",
        subject_id=subject_id
    ))

# --------------------------------------------------
# UPDATE TOPIC PROGRESS STATUS
# --------------------------------------------------

@app.route(
    "/subject/<int:subject_id>/update_topic_status/<int:topic_id>",
    methods=["POST"]
)
def update_topic_status(subject_id, topic_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    new_status = request.form.get("status", "").strip()

    allowed_statuses = [
        "Pending",
        "In Progress",
        "Completed"
    ]

    if new_status not in allowed_statuses:
        flash("Invalid topic status!", "error")
        return redirect(url_for(
            "subject_topics",
            subject_id=subject_id
        ))

    connection = get_db_connection()

    try:
        # Verify topic belongs to the logged-in student
        topic = connection.execute("""
            SELECT t.id
            FROM syllabus_topics t
            JOIN subjects s ON t.subject_id = s.id
            WHERE t.id = ?
            AND s.id = ?
            AND s.student_id = ?
        """, (
            topic_id,
            subject_id,
            session["student_id"]
        )).fetchone()

        if not topic:
            flash("Topic not found!", "error")
            return redirect(url_for("subjects"))

        # Update topic status
        cursor = connection.execute("""
            UPDATE syllabus_topics
            SET status = ?
            WHERE id = ? AND subject_id = ?
        """, (
            new_status,
            topic_id,
            subject_id
        ))

        connection.commit()

        # Debug information
        print("DEBUG STATUS:", new_status)
        print("DEBUG TOPIC ID:", topic_id)
        print("DEBUG ROWS UPDATED:", cursor.rowcount)

        # Verify database update
        check = connection.execute("""
            SELECT id, status
            FROM syllabus_topics
            WHERE id = ?
        """, (topic_id,)).fetchone()

        print("DEBUG DATABASE STATUS:", check)

        if check and check["status"] == new_status:
            flash(
                f"Topic status updated to {new_status}!",
                "success"
            )
        else:
            flash(
                "Topic status update verification failed!",
                "error"
            )

    except Exception as e:
        connection.rollback()
        print("STATUS UPDATE ERROR:", e)
        flash("Unable to update topic progress.", "error")

    finally:
        connection.close()

    return redirect(url_for(
        "subject_topics",
        subject_id=subject_id
    ))


# ==================================================
# AI STUDYMATE - STUDY MATERIALS MANAGEMENT
# ==================================================


# --------------------------------------------------
# SUBJECT-WISE STUDY MATERIALS
# --------------------------------------------------

@app.route("/study-materials/<int:subject_id>")
def study_materials(subject_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()

    file_type = request.args.get(
        "file_type", ""
    ).strip().lower()

    connection = get_db_connection()

    try:

        subject = get_owned_subject(
            connection, subject_id
        )

        if not subject:

            flash("Subject not found.", "error")

            return redirect(url_for("subjects"))

        query = """
            SELECT *
            FROM study_materials
            WHERE student_id = ?
            AND subject_id = ?
        """

        parameters = [
            session["student_id"],
            subject_id
        ]

        if search:

            query += """
                AND (
                    title LIKE ?
                    OR original_filename LIKE ?
                    OR description LIKE ?
                )
            """

            search_value = f"%{search}%"

            parameters.extend([
                search_value,
                search_value,
                search_value
            ])

        if file_type in ALLOWED_MATERIALS:

            query += """
                AND LOWER(original_filename) LIKE ?
            """

            parameters.append(f"%.{file_type}")

        query += " ORDER BY uploaded_at DESC"

        materials = connection.execute(
            query, parameters
        ).fetchall()

        recent_materials = connection.execute("""
            SELECT *
            FROM study_materials
            WHERE student_id = ?
            AND subject_id = ?
            ORDER BY uploaded_at DESC
            LIMIT 5
        """, (
            session["student_id"],
            subject_id
        )).fetchall()

        return render_template(
            "study_materials.html",
            subject=subject,
            materials=materials,
            recent_materials=recent_materials,
            search=search,
            file_type=file_type
        )

    finally:
        connection.close()


# --------------------------------------------------
# UPLOAD STUDY MATERIAL
# --------------------------------------------------

@app.route(
    "/study-materials/<int:subject_id>/upload",
    methods=["POST"]
)
def upload_material(subject_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        subject = get_owned_subject(
            connection, subject_id
        )

        if not subject:

            flash("Subject not found.", "error")

            return redirect(url_for("subjects"))

        title = request.form.get("title", "").strip()

        description = request.form.get(
            "description", ""
        ).strip()

        uploaded_file = request.files.get("material_file")

        if not title:

            flash("Material title is required!", "error")

            return redirect(url_for(
                "study_materials",
                subject_id=subject_id
            ))

        if not uploaded_file or not uploaded_file.filename:

            flash("Please select a file!", "error")

            return redirect(url_for(
                "study_materials",
                subject_id=subject_id
            ))

        original_filename = secure_filename(
            uploaded_file.filename
        )

        if not original_filename or not allowed_extension(
            original_filename,
            ALLOWED_MATERIALS
        ):

            flash(
                "Only PDF, DOC and DOCX files are allowed!",
                "error"
            )

            return redirect(url_for(
                "study_materials",
                subject_id=subject_id
            ))

        file_data = uploaded_file.read(
            MAX_MATERIAL_SIZE + 1
        )

        if len(file_data) == 0:

            flash("Uploaded file is empty!", "error")

            return redirect(url_for(
                "study_materials",
                subject_id=subject_id
            ))

        if len(file_data) > MAX_MATERIAL_SIZE:

            flash(
                "File size must not exceed 20 MB!",
                "error"
            )

            return redirect(url_for(
                "study_materials",
                subject_id=subject_id
            ))

        if not validate_material_content(
            original_filename,
            file_data
        ):

            flash(
                "Invalid or corrupted document file!",
                "error"
            )

            return redirect(url_for(
                "study_materials",
                subject_id=subject_id
            ))

        extension = original_filename.rsplit(
            ".", 1
        )[1].lower()

        stored_filename = (
            f"{uuid.uuid4().hex}.{extension}"
        )

        student_folder = os.path.join(
            app.config["MATERIAL_FOLDER"],
            str(session["student_id"])
        )

        os.makedirs(
            student_folder,
            exist_ok=True
        )

        full_path = os.path.join(
            student_folder,
            stored_filename
        )

        with open(full_path, "wb") as file:
            file.write(file_data)

        relative_path = os.path.relpath(
            full_path,
            app.root_path
        )

        try:

            connection.execute("""
                INSERT INTO study_materials (
                    student_id,
                    subject_id,
                    title,
                    description,
                    original_filename,
                    stored_filename,
                    file_path
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                session["student_id"],
                subject_id,
                title,
                description,
                original_filename,
                stored_filename,
                relative_path
            ))

            connection.commit()

        except Exception:

            connection.rollback()

            if os.path.exists(full_path):
                os.remove(full_path)

            raise

        flash(
            "Study material uploaded successfully!",
            "success"
        )

    except Exception:

        connection.rollback()

        flash(
            "Upload failed. Please try again.",
            "error"
        )

    finally:
        connection.close()

    return redirect(url_for(
        "study_materials",
        subject_id=subject_id
    ))


# --------------------------------------------------
# VIEW STUDY MATERIAL
# PDF: Opens in browser preview.
# DOC/DOCX: Opens through download.
# --------------------------------------------------

@app.route("/materials/<int:material_id>/view")
def view_material(material_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        material = get_owned_material(
            connection, material_id
        )

        if not material:
            abort(404)

        extension = material["original_filename"].rsplit(
            ".", 1
        )[-1].lower()

        if extension != "pdf":

            flash(
                "Browser preview is available for PDF files. "
                "Download this document to view it.",
                "info"
            )

            return redirect(url_for(
                "study_materials",
                subject_id=material["subject_id"]
            ))

        full_path = os.path.abspath(
            os.path.join(
                app.root_path,
                material["file_path"]
            )
        )

        if not os.path.isfile(full_path):
            abort(404)

        return send_file(
            full_path,
            mimetype="application/pdf",
            as_attachment=False,
            download_name=material["original_filename"]
        )

    finally:
        connection.close()


# --------------------------------------------------
# DOWNLOAD STUDY MATERIAL
# --------------------------------------------------

@app.route("/materials/<int:material_id>/download")
def download_material(material_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        material = get_owned_material(
            connection, material_id
        )

        if not material:
            abort(404)

        full_path = os.path.abspath(
            os.path.join(
                app.root_path,
                material["file_path"]
            )
        )

        if not os.path.isfile(full_path):
            abort(404)

        return send_file(
            full_path,
            as_attachment=True,
            download_name=material["original_filename"]
        )

    finally:
        connection.close()


# --------------------------------------------------
# DELETE STUDY MATERIAL
# --------------------------------------------------

@app.route(
    "/materials/<int:material_id>/delete",
    methods=["POST"]
)
def delete_material(material_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        material = get_owned_material(
            connection, material_id
        )

        if not material:

            flash("Material not found.", "error")

            return redirect(url_for("subjects"))

        full_path = os.path.abspath(
            os.path.join(
                app.root_path,
                material["file_path"]
            )
        )

        connection.execute("""
            DELETE FROM study_materials
            WHERE id = ?
            AND student_id = ?
        """, (
            material_id,
            session["student_id"]
        ))

        connection.commit()

        if os.path.isfile(full_path):
            os.remove(full_path)

        flash(
            "Study material deleted successfully!",
            "success"
        )

        return redirect(url_for(
            "study_materials",
            subject_id=material["subject_id"]
        ))

    except Exception:

        connection.rollback()

        flash(
            "Unable to delete study material.",
            "error"
        )

        return redirect(url_for("subjects"))

    finally:
        connection.close()


# ==================================================
# FUTURE AI INTEGRATION
# ==================================================


# --------------------------------------------------
# AI SUMMARY - PREPARED ROUTE
# Actual AI model/API integration is a later phase.
# --------------------------------------------------

@app.route(
    "/materials/<int:material_id>/ai-summary",
    methods=["POST"]
)
def generate_ai_summary(material_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        material = get_owned_material(
            connection, material_id
        )

        if not material:
            abort(404)

        flash(
            "AI Summary integration is prepared "
            "for the next development phase.",
            "info"
        )

        return redirect(url_for(
            "study_materials",
            subject_id=material["subject_id"]
        ))

    finally:
        connection.close()


# --------------------------------------------------
# AI QUIZ - PREPARED ROUTE
# Actual AI question generation is a later phase.
# --------------------------------------------------

@app.route(
    "/materials/<int:material_id>/ai-quiz",
    methods=["POST"]
)
def generate_ai_quiz(material_id):

    if not is_logged_in():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:

        material = get_owned_material(
            connection, material_id
        )

        if not material:
            abort(404)

        flash(
            "AI Quiz integration is prepared "
            "for the next development phase.",
            "info"
        )

        return redirect(url_for(
            "study_materials",
            subject_id=material["subject_id"]
        ))

    finally:
        connection.close()


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# --------------------------------------------------
# FILE SIZE ERROR
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    flash(
        "File is too large. Maximum upload size is 20 MB "
        "for study materials.",
        "error"
    )

    return redirect(
        request.referrer or url_for("subjects")
    )
@app.route('/ai-study-assistant', methods=['GET', 'POST'])
def ai_study_assistant():

    answer = ""

    if request.method == 'POST':

        question = request.form.get('question', '').strip()

        if not question:
            flash("Please enter your question.", "warning")

        elif not client:
            flash("Gemini API key is missing.", "danger")

        else:
            try:
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=f"""
                    You are an AI Study Assistant.
                    Explain concepts in simple English.
                    Give examples wherever necessary.

                    Student Question: {question}
                    """
                )

                answer = response.text

            except Exception as e:
                flash(f"AI Error: {str(e)}", "danger")

    return render_template(
        'ai_study_assistant.html',
        answer=answer
    )
@app.route('/ai-quiz', methods=['GET', 'POST'])
def ai_quiz():

    if request.method == 'POST':
        return render_template('ai_quiz.html')

    return render_template('ai_quiz.html')


@app.route('/recommendations', methods=['GET', 'POST'])
def recommendations():

    if not is_logged_in():
        return redirect(url_for('login'))

    connection = get_db_connection()

    try:
        student_id = session['student_id']

        # Get student details
        student = connection.execute("""
            SELECT name, department, year_of_study,
                   learning_interests
            FROM students
            WHERE id = ?
        """, (student_id,)).fetchone()

        # Get all subjects
        subjects = connection.execute("""
            SELECT id, subject_name, subject_code
            FROM subjects
            WHERE student_id = ?
            ORDER BY subject_name
        """, (student_id,)).fetchall()

        subject_data = []
        all_pending = []
        all_progress = []
        all_completed = []

        # Get topic progress for each subject
        for subject in subjects:

            topics = connection.execute("""
                SELECT topic_name, description, status
                FROM syllabus_topics
                WHERE subject_id = ?
                ORDER BY id
            """, (subject['id'],)).fetchall()

            total = len(topics)

            completed = [
                t['topic_name'] for t in topics
                if (t['status'] or '').strip() == 'Completed'
            ]

            in_progress = [
                t['topic_name'] for t in topics
                if (t['status'] or '').strip() == 'In Progress'
            ]

            pending = [
                t['topic_name'] for t in topics
                if (t['status'] or '').strip()
                in ['Pending', 'Not Started']
            ]

            progress = (
                round(len(completed) / total * 100)
                if total else 0
            )

            subject_data.append({
                'id': subject['id'],
                'name': subject['subject_name'],
                'code': subject['subject_code'],
                'total': total,
                'completed': len(completed),
                'in_progress': len(in_progress),
                'pending': len(pending),
                'progress': progress,
                'completed_topics': completed,
                'in_progress_topics': in_progress,
                'pending_topics': pending
            })

            for topic in pending:
                all_pending.append({
                    'subject': subject['subject_name'],
                    'topic': topic
                })

            for topic in in_progress:
                all_progress.append({
                    'subject': subject['subject_name'],
                    'topic': topic
                })

            for topic in completed:
                all_completed.append({
                    'subject': subject['subject_name'],
                    'topic': topic
                })

        # Overall statistics
        total_topics = sum(s['total'] for s in subject_data)
        completed_count = sum(s['completed'] for s in subject_data)
        pending_count = sum(s['pending'] for s in subject_data)
        progress_count = sum(s['in_progress'] for s in subject_data)

        overall_progress = (
            round(completed_count / total_topics * 100)
            if total_topics else 0
        )

        ai_recommendation = ""
        error_message = ""

        # Generate Gemini AI recommendations
        if request.method == 'POST':

            if not subject_data:
                error_message = "Please add subjects and topics first."

            elif not client:
                error_message = "Gemini API key is missing. Check your .env file."

            else:
                try:
                    learning_data = {
                        'student': dict(student) if student else {},
                        'subjects': subject_data,
                        'overall_progress': overall_progress,
                        'total_topics': total_topics,
                        'completed_topics': completed_count,
                        'pending_topics': pending_count,
                        'in_progress_topics': progress_count
                    }

                    prompt = f"""
You are an expert AI Study Planner for college students.

Analyze the following actual student learning data.

STUDENT DATA:
{learning_data}

Generate a personalized study recommendation in simple English.

Include these sections:

1. OVERALL LEARNING ANALYSIS
Explain the student's current syllabus progress.

2. SUBJECT-WISE ANALYSIS
Analyze every subject separately.
Mention completed, pending and in-progress topics.

3. TOPICS TO PRIORITIZE
Suggest which pending or in-progress topics
the student should study first.
Do not falsely claim that a topic is weak
just because it is pending.

4. WHAT TO STUDY NEXT
Recommend the next topic for each subject
based on the available topic order.

5. DAILY STUDY PLAN
Create a practical 3-hour study schedule.

6. REVISION PLAN
Suggest how to revise completed topics.

7. PERSONALIZED LEARNING TIPS
Give at least five useful tips.

IMPORTANT:
- Use only the provided student data.
- Do not invent quiz marks or exam scores.
- Do not invent completed topics.
- If a subject has no topics, recommend adding its syllabus.
- Give practical suggestions.
- Use clear headings and bullet points.
"""

                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=prompt
                    )

                    ai_recommendation = (
                        response.text or
                        "AI did not return a recommendation. Please try again."
                    )

                except Exception as e:
                    print("RECOMMENDATION AI ERROR:", e)
                    error_message = (
                        "Unable to generate AI recommendations. "
                        "Please check your Gemini API and try again."
                    )

        return render_template(
            'recommendations.html',
            student=student,
            subjects=subject_data,
            total_topics=total_topics,
            completed_count=completed_count,
            pending_count=pending_count,
            progress_count=progress_count,
            overall_progress=overall_progress,
            all_pending=all_pending,
            all_progress=all_progress,
            all_completed=all_completed,
            ai_recommendation=ai_recommendation,
            error_message=error_message
        )

    finally:
        connection.close()


# --------------------------------------------------
# LEARNING GOALS
# --------------------------------------------------

@app.route('/learning-goals', methods=['GET', 'POST'])
def learning_goals():

    if not is_logged_in():
        return redirect(url_for('login'))

    connection = get_db_connection()

    try:

        if request.method == 'POST':

            goal_title = request.form.get(
                'goal_title', ''
            ).strip()

            subject = request.form.get(
                'subject', ''
            ).strip()

            target_date = request.form.get(
                'target_date', ''
            ).strip()

            description = request.form.get(
                'description', ''
            ).strip()

            if not goal_title or not subject or not target_date:

                flash(
                    "Please fill all required fields!",
                    "error"
                )

            else:

                connection.execute("""
                    INSERT INTO learning_goals (
                        student_id,
                        goal_title,
                        subject,
                        target_date,
                        description,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    session['student_id'],
                    goal_title,
                    subject,
                    target_date,
                    description,
                    'Pending'
                ))

                connection.commit()

                flash(
                    "Learning goal created successfully!",
                    "success"
                )

                return redirect(url_for('learning_goals'))

        # Fetch student goals
        goals = connection.execute("""
            SELECT *
            FROM learning_goals
            WHERE student_id = ?
            ORDER BY created_at DESC
        """, (
            session['student_id'],
        )).fetchall()

        # Goal statistics
        total_goals = len(goals)

        completed_goals = sum(
            1 for goal in goals
            if goal['status'] == 'Completed'
        )

        pending_goals = total_goals - completed_goals

        # Dynamic progress percentage
        progress = (
            round((completed_goals / total_goals) * 100)
            if total_goals > 0 else 0
        )

        # Today's date
        today = date.today().isoformat()

        return render_template(
            'learning_goals.html',
            goals=goals,
            total_goals=total_goals,
            completed_goals=completed_goals,
            pending_goals=pending_goals,
            progress=progress,
            today=today
        )

    finally:
        connection.close()


# --------------------------------------------------
# MARK LEARNING GOAL AS COMPLETED
# --------------------------------------------------

@app.route(
    '/complete-goal/<int:goal_id>',
    methods=['POST']
)
def complete_goal(goal_id):

    if not is_logged_in():
        return redirect(url_for('login'))

    connection = get_db_connection()

    try:

        # Update only the logged-in student's goal
        result = connection.execute("""
            UPDATE learning_goals
            SET status = 'Completed'
            WHERE id = ?
            AND student_id = ?
            AND status != 'Completed'
        """, (
            goal_id,
            session['student_id']
        ))

        connection.commit()

        if result.rowcount > 0:
            flash(
                "Goal marked as completed!",
                "success"
            )
        else:
            flash(
                "Goal not found or already completed!",
                "error"
            )

    finally:
        connection.close()

    return redirect(url_for('learning_goals'))


# --------------------------------------------------
# INITIALIZE LEARNING GOALS TABLE
# --------------------------------------------------

def initialize_learning_goals():

    connection = get_db_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS learning_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                goal_title TEXT NOT NULL,
                subject TEXT NOT NULL,
                target_date TEXT NOT NULL,
                description TEXT,
                status TEXT DEFAULT 'Pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()

        print("Learning Goals table initialized successfully!")

    finally:
        connection.close()


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    initialize_learning_goals()

    app.run(
        debug=True,
        port=5002
    )

# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        port=5002
    )
