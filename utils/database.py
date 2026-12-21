
import sqlite3
from config import Config


def get_db_connection():
    connection = sqlite3.connect(Config.DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():

    connection = get_db_connection()

    try:
        # Disable foreign keys temporarily for safe table migration
        connection.execute("PRAGMA foreign_keys = OFF")

        # --------------------------------------------------
        # STUDENTS TABLE
        # --------------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Add missing profile columns
        existing_columns = {
            column["name"]
            for column in connection.execute(
                "PRAGMA table_info(students)"
            ).fetchall()
        }

        new_columns = {
            "college": "TEXT",
            "department": "TEXT",
            "year_of_study": "TEXT",
            "learning_interests": "TEXT",
            "profile_picture": "TEXT"
        }

        for column_name, column_type in new_columns.items():

            if column_name not in existing_columns:

                connection.execute(
                    f"ALTER TABLE students ADD COLUMN "
                    f"{column_name} {column_type}"
                )

        # --------------------------------------------------
        # SUBJECTS TABLE
        # --------------------------------------------------

        connection.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                subject_name TEXT NOT NULL,
                subject_code TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (student_id)
                REFERENCES students(id)
                ON DELETE CASCADE
            )
        """)

        # --------------------------------------------------
        # SYLLABUS TOPICS TABLE
        # --------------------------------------------------

        table_info = connection.execute("""
            SELECT sql
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'syllabus_topics'
        """).fetchone()

        if table_info is None:

            # Create new table with all three statuses
            connection.execute("""
                CREATE TABLE syllabus_topics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject_id INTEGER NOT NULL,
                    topic_name TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'Pending'
                        CHECK (
                            status IN (
                                'Pending',
                                'In Progress',
                                'Completed'
                            )
                        ),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (subject_id)
                    REFERENCES subjects(id)
                    ON DELETE CASCADE
                )
            """)

        elif "In Progress" not in table_info["sql"]:

            print("Migrating syllabus_topics table...")

            # Create replacement table
            connection.execute("""
                CREATE TABLE syllabus_topics_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject_id INTEGER NOT NULL,
                    topic_name TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'Pending'
                        CHECK (
                            status IN (
                                'Pending',
                                'In Progress',
                                'Completed'
                            )
                        ),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    FOREIGN KEY (subject_id)
                    REFERENCES subjects(id)
                    ON DELETE CASCADE
                )
            """)

            # Copy all existing records without changing IDs
            connection.execute("""
                INSERT INTO syllabus_topics_new (
                    id,
                    subject_id,
                    topic_name,
                    description,
                    status,
                    created_at
                )
                SELECT
                    id,
                    subject_id,
                    topic_name,
                    description,
                    status,
                    created_at
                FROM syllabus_topics
            """)

            # Replace old table
            connection.execute("""
                DROP TABLE syllabus_topics
            """)

            connection.execute("""
                ALTER TABLE syllabus_topics_new
                RENAME TO syllabus_topics
            """)

            print("Syllabus topics migration completed!")

        # --------------------------------------------------
        # STUDY MATERIALS TABLE
        # --------------------------------------------------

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

        # --------------------------------------------------
        # INDEXES
        # --------------------------------------------------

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

        # --------------------------------------------------
        # COMMIT
        # --------------------------------------------------

        connection.commit()

        print("AI StudyMate database initialized successfully!")

        # Verify allowed statuses
        print("Allowed topic statuses:")
        print("Pending")
        print("In Progress")
        print("Completed")

    except Exception as e:

        connection.rollback()

        print("DATABASE INITIALIZATION ERROR:", e)

        raise

    finally:

        connection.execute("PRAGMA foreign_keys = ON")
        connection.close()
