import sqlite3

from agent.graph.tools import send_mail

import os

from dotenv import load_dotenv

load_dotenv()

def init_db():
    db_connection = sqlite3.connect(database="test.sqlite", check_same_thread=False)

    with db_connection:  # commits on success, rolls back on error
        db_connection.execute("""
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                company TEXT,
                location TEXT,
                type TEXT,
                salary TEXT,
                description TEXT,
                requirements TEXT
            )
        """)

        db_connection.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                resume_url TEXT
            )
        """)

def create_job():
    """
    Creates a job in the database.
    Args:
        job (Job): Job to create.

    Returns:
        Job: Created job.
    """

    db_connection = sqlite3.connect(database="test.sqlite", check_same_thread=False)



    with db_connection:  # commit/rollback handled for you

        cursor = db_connection.execute(
            """
            INSERT INTO posts (title, company, location, type, salary, description, requirements)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            ("Title #1", "Company #1", "Location #1", "Job #1",
             "Salary #1", "Desc #1", "Req #1"),
        )

        job_id = cursor.lastrowid

    db_connection.row_factory = sqlite3.Row
    cursor = db_connection.cursor()

    row = cursor.execute(
        "SELECT * FROM posts WHERE id = ?", (job_id,)
    ).fetchone()

    print(dict(row))

    if row is None:
        raise RuntimeError(f"Job {job_id} was inserted but could not be read back")

    # print(dict(row))


def list_jobs():
    db_connection = sqlite3.connect(database="test.sqlite", check_same_thread=False)

    db_connection.row_factory = sqlite3.Row
    cursor = db_connection.cursor()

    rows = cursor.execute(
                    "SELECT * FROM posts",
                ).fetchall()

    # print(rows)

    # for row in rows:
    #     print(dict(row))

    return [dict(row) for row in rows]


def populate_applications():
    resumes = [
        {'name': 'Ahmed Mamdouh', 'email': 'amamdouhdeveloper@gmail.com', 'phone': '+201065332255',
         'resume_url': 'https://drive.google.com/uc?export=download&id=1SAUCtK_FC0jHa14LyIDeGiH9ZJvf2L5W'},
        {'name': 'Sohail Rashid', 'email': 'sohilrashid22@gmail.com', 'phone': '+201119782492',
         'resume_url': 'https://drive.google.com/uc?export=download&id=1KH_4AJrvPtG_ZEFNGP0hWzLugzAMOXaK'}
    ]

    db_connection = sqlite3.connect(database="test.sqlite", check_same_thread=False)

    with db_connection:  # commit/rollback handled for you

        cursor = db_connection.cursor()

        for resume in resumes:
            cursor.execute(
                """
                INSERT INTO applications (name, job_id, email, phone, resume_url)
                VALUES (?, ?, ?, ?, ?)
                """,
                (resume['name'], 1, resume['email'], resume['phone'], resume['resume_url']),
            )

def main():
    init_db()
    # print("DEBUG ENV:", {k: bool(os.getenv(k)) for k in ["EMAIL_USER", "EMAIL_PASSWORD", "SMTP_SERVER", "SMTP_PORT"]})

    # init_db()
    # populate_applications()
    # send_mail("Offer", "Congratulations! You made it!", "amamdouhdeveloper@gmail.com")

    # db_connection = sqlite3.connect(database="test.sqlite", check_same_thread=False)
    #
    # db_connection.row_factory = sqlite3.Row
    # cursor = db_connection.cursor()
    #
    # row = cursor.execute(
    #     "SELECT * FROM posts",
    # ).fetchone()
    #
    # print(row['title'])



if __name__ == "__main__":
    main()
