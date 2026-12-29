import sqlite3
from typing import Any, List

from domain.application.model.application import Application


class ApplicationRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(self, application: Application) -> Application:
        with self._conn:  # commit/rollback handled for you
            cursor = self._conn.cursor()

            cursor.execute(
                """
                INSERT INTO applications (name, job_id, email, phone, resume_url)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    application.name,
                    application.job_id,
                    application.email,
                    application.phone,
                    application.resume_url,
                ),
            )

        application.id = cursor.lastrowid

        return application

    def find_by_job_id(self, job_id: int) -> Application | None:
        row = self._conn.execute(
            "SELECT * FROM applications WHERE job_id = ?", (job_id,)
        ).fetchone()

        return Application(*row) if row else None

    def list_resumes_by_job_id(self, job_id: int) -> List[dict]:
        conn = self._conn
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor = cursor.execute(
            "SELECT * FROM applications WHERE job_id = ?", (job_id,)
        )

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    def find_by_email(self, email: str) -> Application | None:
        row = self._conn.execute(
            "SELECT * FROM applications WHERE email = ?", (email,)
        ).fetchone()

        return Application(*row) if row else None


