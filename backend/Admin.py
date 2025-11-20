# backend/Admin.py
from .Person import Person
# from .Course import Course          # ← not used anywhere → can be removed
from .Student import Student         # ← MOVED TO THE TOP (this fixes the crash)
from typing import Dict, Any, Set
import pandas as pd   # needed for the few places where pd is used indirectly


class Admin(Person):
    """
    Demonstrates:
    - Inheritance (from Person → Entity)
    - Polymorphism (override methods)
    - Association (manages Students, Courses)
    """

    def __init__(self, db, password: str):
        super().__init__("ADMIN", "Admin")
        self.db = db
        self.password = password

    # ====================== DEGREES ======================
    def add_degree(self, name: str) -> Dict[str, Any]:
        name = name.strip().upper()
        df = self.db.read_csv("degrees")
        if name in df["degree_name"].values:
            return {"success": False, "message": "Degree already exists"}
        self.db.append_row("degrees", {"degree_name": name})
        return {"success": True, "message": "Degree added"}

    def edit_degree(self, old_name: str, new_name: str) -> Dict[str, Any]:
        new_name = new_name.strip().upper()
        old_name = old_name.upper()
        df = self.db.read_csv("degrees")
        if old_name not in df["degree_name"].values:
            return {"success": False, "message": "Degree not found"}
        if new_name != old_name and new_name in df["degree_name"].values:
            return {"success": False, "message": "New name already exists"}
        df.loc[df["degree_name"] == old_name, "degree_name"] = new_name
        self.db.write_csv("degrees", df)
        return {"success": True, "message": "Degree updated"}

    def delete_degree(self, name: str) -> Dict[str, Any]:
        self.db.delete_row("degrees", "degree_name", name.upper())
        return {"success": True, "message": "Degree deleted"}

    def get_degrees(self) -> list:
        df = self.db.read_csv("degrees")
        return df["degree_name"].tolist() if not df.empty else []

    # ====================== SECTIONS ======================
    def add_section(self, name: str) -> Dict[str, Any]:
        name = name.strip().upper()
        df = self.db.read_csv("sections")
        if name in df["section_name"].values:
            return {"success": False, "message": "Section already exists"}
        self.db.append_row("sections", {"section_name": name})
        return {"success": True, "message": "Section added"}

    def edit_section(self, old_name: str, new_name: str) -> Dict[str, Any]:
        new_name = new_name.strip().upper()
        old_name = old_name.upper()
        df = self.db.read_csv("sections")
        if old_name not in df["section_name"].values:
            return {"success": False, "message": "Section not found"}
        if new_name != old_name and new_name in df["section_name"].values:
            return {"success": False, "message": "New name already exists"}
        df.loc[df["section_name"] == old_name, "section_name"] = new_name
        self.db.write_csv("sections", df)
        return {"success": True, "message": "Section updated"}

    def delete_section(self, name: str) -> Dict[str, Any]:
        self.db.delete_row("sections", "section_name", name.upper())
        return {"success": True, "message": "Section deleted"}

    def get_sections(self) -> list:
        df = self.db.read_csv("sections")
        return df["section_name"].tolist() if not df.empty else []

    # ====================== COURSES ======================
    def add_course(self, degree: str, section: str, course_name: str, days: Set[str],
                   start_time: str, end_time: str) -> Dict[str, Any]:
        try:
            from datetime import datetime
            s = datetime.strptime(start_time, "%H:%M")
            e = datetime.strptime(end_time, "%H:%M")
            if e <= s:
                return {"success": False, "message": "End time must be after start"}
        except Exception:
            return {"success": False, "message": "Invalid time format (HH:MM)"}

        df = self.db.read_csv("courses")
        exists = df[(df['degree'] == degree.upper()) &
                    (df['section'] == section.upper()) &
                    (df['course_name'] == course_name)]
        if not exists.empty:
            return {"success": False, "message": "Course already exists"}

        self.db.append_row("courses", {
            "degree": degree.upper(),
            "section": section.upper(),
            "course_name": course_name,
            "days": ",".join(sorted(days)),
            "start_time": start_time,
            "end_time": end_time
        })
        return {"success": True, "message": "Course added"}

    def edit_course(self, degree: str, section: str, old_course_name: str,
                    new_course_name: str, days: Set[str],
                    start_time: str, end_time: str) -> Dict[str, Any]:
        try:
            from datetime import datetime
            s = datetime.strptime(start_time, "%H:%M")
            e = datetime.strptime(end_time, "%H:%M")
            if e <= s:
                return {"success": False, "message": "End time must be after start"}
        except Exception:
            return {"success": False, "message": "Invalid time format (HH:MM)"}

        df = self.db.read_csv("courses")
        mask = (df['degree'] == degree.upper()) & \
               (df['section'] == section.upper()) & \
               (df['course_name'] == old_course_name)
        if not mask.any():
            return {"success": False, "message": "Course not found"}

        df.loc[mask, 'course_name'] = new_course_name
        df.loc[mask, 'days'] = ",".join(sorted(days))
        df.loc[mask, 'start_time'] = start_time
        df.loc[mask, 'end_time'] = end_time
        self.db.write_csv("courses", df)
        return {"success": True, "message": "Course updated"}

    def delete_course(self, degree: str, section: str, course_name: str) -> Dict[str, Any]:
        df = self.db.read_csv("courses")
        df = df[~((df['degree'] == degree.upper()) &
                  (df['section'] == section.upper()) &
                  (df['course_name'] == course_name))]
        self.db.write_csv("courses", df)
        self.db.delete_attendance_csv(degree, section, course_name)
        return {"success": True, "message": "Course deleted"}

    def get_courses(self, degree: str, section: str) -> list:
        df = self.db.read_csv("courses")
        filtered = df[(df['degree'] == degree.upper()) & (df['section'] == section.upper())]
        return filtered.to_dict(orient="records")

    # ====================== STUDENTS ======================
    def update_student(self, roll: str, new_name: str = None, new_roll: str = None,
                       new_degree: str = None, new_section: str = None) -> Dict[str, Any]:
        student_data = self.db.query("students", {"roll_number": roll})
        if student_data.empty:
            return {"success": False, "message": "Student not found"}

        s = self._create_student_from_row(student_data.iloc[0])
        success, msg = s.update_details(new_name, new_roll, new_degree, new_section)
        return {"success": success, "message": msg}

    def delete_student(self, roll: str) -> Dict[str, Any]:
        student_data = self.db.query("students", {"roll_number": roll})
        if student_data.empty:
            return {"success": False, "message": "Student not found"}

        s = self._create_student_from_row(student_data.iloc[0])
        s.delete()
        self.db.delete_student_attendance(roll)
        return {"success": True, "message": "Student deleted"}

    # NOW SAFE – Student is already imported at the top
    def _create_student_from_row(self, row):
        return Student(self.db, self.db.fr,
                       row["roll_number"], row["name"],
                       row["degree"], row["section"])

    # Optional: proper to_dict for Admin (not used now but nice to have)
    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "role": "Admin"}