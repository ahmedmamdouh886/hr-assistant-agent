import sqlite3

from domain.job.model.job import Job


class JobRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(self, job: Job) -> Job:
        with self._conn:  # commit/rollback handled for you
            cursor = self._conn.cursor()

            cursor.execute(
                """
                INSERT INTO jobs (title, company, location, type, salary, description, requirements)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job.title,
                    job.company,
                    job.location,
                    job.type,
                    job.salary,
                    job.description,
                    ", ".join(job.requirements if job.requirements is not None else ""),
                ),
            )

        job.id = cursor.lastrowid

        return job

    def find_by_job_id(self, job_id: int) -> Job | None:
        conn = self._conn
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        row = cursor.execute(
            "SELECT * FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()

        return Job(**row) if row else None
