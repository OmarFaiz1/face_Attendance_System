# backend/Student.py
from .Person import Person
import os


class Student(Person):
    def __init__(self, db, fr, roll_number: str, name: str, degree: str, section: str):
        super().__init__(roll_number, name)
        self._degree = degree.upper()
        self._section = section.upper()
        self.db = db
        self.fr = fr

    @property
    def degree(self) -> str:
        return self._degree

    @property
    def section(self) -> str:
        return self._section

    @degree.setter
    def degree(self, value: str):
        self._degree = value.upper()

    @section.setter
    def section(self, value: str):
        self._section = value.upper()

    def enroll(self, pil_images):
        if len(pil_images) != 4:
            return False, "Exactly 4 photos required"

        success, msg = self.fr.enroll_multi(pil_images, self._id)
        if not success:
            return False, msg

        self.db.append_row("students", {
            "name": self._name,
            "roll_number": self._id,
            "degree": self._degree,
            "section": self._section
        })
        return True, "Enrolled successfully"

    def update_details(self, new_name=None, new_roll=None, new_degree=None, new_section=None):
        """Admin uses this to update student"""
        df = self.db.read_csv("students")
        mask = df["roll_number"] == self._id

        if new_name:
            self._name = new_name.strip()
            df.loc[mask, "name"] = new_name.strip()

        if new_roll and new_roll != self._id:
            if new_roll in df["roll_number"].values:
                return False, "New roll number already exists"
            # ← Fixed: delete old face data FIRST, then change roll
            try:
                self.fr.delete_student(self._id)  # delete old embeddings
            except:
                pass  # ignore if not exist
            self._id = new_roll
            df.loc[mask, "roll_number"] = new_roll

        if new_degree:
            self._degree = new_degree.upper()
            df.loc[mask, "degree"] = new_degree.upper()
        if new_section:
            self._section = new_section.upper()
            df.loc[mask, "section"] = new_section.upper()

        self.db.write_csv("students", df)
        return True, "Student updated"

    def delete(self):
        try:
            self.fr.delete_student(self._id)
        except:
            pass  # safe delete
        self.db.delete_row("students", "roll_number", self._id)

    def to_dict(self) -> dict:
        return {
            "name": self._name,
            "roll_number": self._id,
            "degree": self._degree,
            "section": self._section
        }