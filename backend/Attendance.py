# backend/Attendance.py
from datetime import datetime
import pandas as pd   # ← THIS WAS MISSING! This is the real crash cause!
from typing import Tuple, Optional


class Attendance:
    def __init__(self, db):
        self.db = db

    def _get_current_course(self, degree: str, section: str, now: datetime = None) -> Tuple[Optional[str], Optional[dict]]:
        if now is None:
            now = datetime.now()
        today = now.strftime("%a")  # Mon, Tue...
        time_str = now.strftime("%H:%M")

        courses_df = self.db.read_csv("courses")
        matching = courses_df[
            (courses_df["degree"] == degree.upper()) &
            (courses_df["section"] == section.upper()) &
            (courses_df["days"].str.contains(today)) &
            (courses_df["start_time"] <= time_str) &
            (courses_df["end_time"] >= time_str)
        ]

        if matching.empty:
            return None, None
        row = matching.iloc[0]
        return row["course_name"], row.to_dict()

    def mark_attendance(self, roll: str, now: datetime = None, force_manual: bool = False):
        if now is None:
            now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")

        student_df = self.db.query("students", {"roll_number": roll})
        if student_df.empty:
            return {"success": False, "message": "Student not found"}

        student = student_df.iloc[0]
        degree, section = student["degree"], student["section"]

        if force_manual:
            course_name = "Manual"
        else:
            course_name, course_data = self._get_current_course(degree, section, now)
            if not course_name:
                return {"success": False, "message": "No class running right now"}

        # Determine status (Late if >20 mins)
        status = "P"
        if not force_manual and course_data:
            start_dt = datetime.strptime(f"{date_str} {course_data['start_time']}", "%Y-%m-%d %H:%M")
            # ← pd.Timedelta was used here but pandas was never imported!
            if now > start_dt + pd.Timedelta(minutes=20):
                status = "L"

        self.db.mark_attendance(roll, degree, section, course_name, date_str, status)

        return {
            "success": True,
            "message": f"Marked {status} for {course_name} on {date_str}"
        }