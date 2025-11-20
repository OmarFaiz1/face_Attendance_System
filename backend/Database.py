# backend/Database.py
import pandas as pd
import os
from datetime import datetime
from typing import Set


class Database:
    def __init__(self):
        self.base = "data"
        self.attendance_dir = os.path.join(self.base, "attendance")
        self.files = {
            "degrees": "degrees.csv",
            "sections": "sections.csv",
            "courses": "courses.csv",
            "students": "students.csv"
        }
        self._ensure_dirs_and_files()

    def _ensure_dirs_and_files(self):
        os.makedirs(self.attendance_dir, exist_ok=True)

        defaults = {
            "degrees": ["degree_name"],
            "sections": ["section_name"],
            "courses": ["degree", "section", "course_name", "days", "start_time", "end_time"],
            "students": ["name", "roll_number", "degree", "section"]
        }

        for key, cols in defaults.items():
            path = os.path.join(self.base, self.files[key])
            if not os.path.exists(path) or os.path.getsize(path) == 0:
                pd.DataFrame(columns=cols).to_csv(path, index=False)

    def _path(self, name: str) -> str:
        if name in self.files:
            return os.path.join(self.base, self.files[name])
        raise KeyError(f"Unknown file: {name}")

    def read_csv(self, name: str) -> pd.DataFrame:
        path = self._path(name)
        try:
            df = pd.read_csv(path)
        except (FileNotFoundError, pd.errors.EmptyDataError):
            df = pd.DataFrame()
        return df

    def write_csv(self, name: str, df: pd.DataFrame):
        df.to_csv(self._path(name), index=False)

    def append_row(self, name: str, row_dict: dict):
        df = self.read_csv(name)
        df = pd.concat([df, pd.DataFrame([row_dict])], ignore_index=True)
        self.write_csv(name, df)

    def delete_row(self, name: str, col: str, value):
        df = self.read_csv(name)
        df = df[df[col] != value]
        self.write_csv(name, df)

    def query(self, name: str, filters: dict) -> pd.DataFrame:
        df = self.read_csv(name)
        for col, val in filters.items():
            df = df[df[col] == val]
        return df

    # ———————— ATTENDANCE FOLDER SYSTEM ————————

    def _attendance_path(self, degree: str, section: str, course_name: str) -> str:
        folder = os.path.join(self.attendance_dir, degree.upper(), section.upper())
        os.makedirs(folder, exist_ok=True)
        return os.path.join(folder, f"{course_name}_section{section.upper()}_attendance.csv")

    def get_attendance_df(self, degree: str, section: str, course_name: str) -> pd.DataFrame:
        path = self._attendance_path(degree, section, course_name)
        if not os.path.exists(path):
            # Create new attendance sheet with all students
            students_df = self.query("students", {"degree": degree.upper(), "section": section.upper()})
            if students_df.empty:
                return pd.DataFrame()
            init_df = students_df[["roll_number", "name"]].copy()
            init_df["Percentage"] = 100.0
            init_df.to_csv(path, index=False)
            return init_df
        try:
            return pd.read_csv(path)
        except pd.errors.EmptyDataError:
            return pd.DataFrame()

    def mark_attendance(
        self,
        roll: str,
        degree: str,
        section: str,
        course_name: str,
        date_str: str,
        status: str  # P, A, L
    ):
        path = self._attendance_path(degree, section, course_name)
        df = self.get_attendance_df(degree, section, course_name)

        # Add date column if not exists
        if date_str not in df.columns:
            df[date_str] = "A"  # default absent

        # Mark attendance
        mask = df["roll_number"] == roll
        df.loc[mask, date_str] = status

        # Recalculate percentage (2L = 1A)
        date_cols = [c for c in df.columns if "-" in c]  # date columns
        if date_cols:
            stats = df[date_cols].applymap(lambda x: x.strip() if isinstance(x, str) else "A")
            P = (stats == "P").sum(axis=1)
            A = (stats == "A").sum(axis=1)
            L = (stats == "L").sum(axis=1)
            total = P + A + L
            effective_absent = A + (L // 2)
            percentage = ((total - effective_absent) / total * 100).round(2)
            percentage[total == 0] = 100.0
            df["Percentage"] = percentage

        # Sort by roll number for readability
        df = df.sort_values("roll_number").reset_index(drop=True)
        df.to_csv(path, index=False)

    def delete_attendance_csv(self, degree: str, section: str, course_name: str):
        path = self._attendance_path(degree, section, course_name)
        if os.path.exists(path):
            os.remove(path)

    def delete_student_attendance(self, roll: str):
        """Remove student row from ALL attendance sheets"""
        for deg_dir in os.listdir(self.attendance_dir):
            deg_path = os.path.join(self.attendance_dir, deg_dir)
            if not os.path.isdir(deg_path):
                continue
            for sec_dir in os.listdir(deg_path):
                sec_path = os.path.join(deg_path, sec_dir)
                if not os.path.isdir(sec_path):
                    continue
                for file in os.listdir(sec_path):
                    if file.endswith(".csv"):
                        fpath = os.path.join(sec_path, file)
                        df = pd.read_csv(fpath)
                        df = df[df["roll_number"] != roll]
                        df.to_csv(fpath, index=False)