import sqlite3

from domain.application.model.application import Application
from domain.application.repository.application import ApplicationRepository
from domain.timeSlots.repository.time_slot import TimeSlotRepository


def init_db():
    """
    Init database.
    """

    db_connection = sqlite3.connect(
        database="checkpoints.sqlite", check_same_thread=False
    )

    with db_connection as conn:  # commits on success, rolls back on error
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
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

        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT,
                resume_url TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS time_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                is_available INTEGER NOT NULL DEFAULT 1
            )
        """)

        clear_and_populate_time_slots()


def clear_and_populate_time_slots():
    """
    Clear and populate interview time slots.
    """

    db_connection = sqlite3.connect(
        database="checkpoints.sqlite", check_same_thread=False
    )

    TimeSlotRepository(db_connection).init_time_slots()


def populate_applications_for(job_id: int):
    """
    Populate applications for a job.

    Args:
        job_id: Job id in the DB.
    """

    print(f"--- Populating applications for job:  {job_id} ---")

    db_connection = sqlite3.connect(
        database="checkpoints.sqlite", check_same_thread=False
    )

    application_repo = ApplicationRepository(db_connection)

    resumes = [
        {
            "job_id": job_id,
            "name": "Ahmed Mamdouh",
            "email": "amamdouhdeveloper@gmail.com",
            "phone": "+201011111111",
            "resume_url": "https://drive.google.com/uc?export=download&id=1SAUCtK_FC0jHa14LyIDeGiH9ZJvf2L5W",
        },
        {
            "job_id": job_id,
            "name": "Sohail Rashid",
            "email": "sohilrashid22@gmail.com",
            "phone": "+201155555555",
            "resume_url": "https://drive.google.com/uc?export=download&id=1KH_4AJrvPtG_ZEFNGP0hWzLugzAMOXaK",
        },
    ]

    for resume in resumes:
        application_repo.create(Application.from_dict(resume))
