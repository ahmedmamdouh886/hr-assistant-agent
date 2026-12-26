import sqlite3
from typing import List


class TimeSlotRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def list_available_time_slots(self) -> List[dict] | None:
        conn = self._conn
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        rows = cursor.execute(
            "SELECT * FROM time_slots WHERE is_available = 1",
        ).fetchall()

        return [dict(row) for row in rows]

    def find_by(self, time_slot_id: int) -> dict | None:
        conn = self._conn
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        return dict(
            cursor.execute(
                "SELECT id, date, time FROM time_slots WHERE is_available = 1 AND id = ?",
                (time_slot_id,),
            ).fetchone()
        )

    def init_time_slots(self):
        """
        Initialize time slots.
        """

        time_slots = [
            ("05/01/2027", "08 AM"),
            ("05/01/2027", "08:30 AM"),
            ("05/01/2027", "09:00 AM"),
            ("06/01/2027", "09:30 AM"),
            ("06/01/2027", "10:00 AM"),
            ("06/01/2027", "10:30 AM"),
            ("07/01/2027", "11:00 AM"),
            ("07/01/2027", "11:30 AM"),
            ("07/01/2027", "12:00 PM"),
        ]

        with self._conn as conn:  # commit/rollback handled for you
            conn.execute("""
                DELETE FROM time_slots;
            """)

            for time_slot in time_slots:
                conn.execute(
                    """
                    INSERT INTO time_slots (date, time, is_available)
                    VALUES (?, ?, ?)
                    """,
                    (time_slot[0], time_slot[1], 1),
                )
