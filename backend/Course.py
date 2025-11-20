# backend/Course.py
from .Entity import Entity
from typing import List, Set
from datetime import datetime


class Course(Entity):
    """
    Demonstrates:
    - Inheritance (from Entity)
    - Association (has days, time)
    - Encapsulation (private days set)
    """

    DAYS = {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat"}

    def __init__(self, course_name: str, degree: str, section: str, days: Set[str], start_time: str, end_time: str):
        super().__init__(course_name)
        self._degree = degree.upper()
        self._section = section.upper()
        self._days = days  # Set for quick lookup
        self._start_time = start_time
        self._end_time = end_time

    @property
    def degree(self) -> str:
        return self._degree

    @property
    def section(self) -> str:
        return self._section

    @property
    def days(self) -> Set[str]:
        return self._days.copy()

    @days.setter
    def days(self, value: Set[str]):
        self._days = value & Course.DAYS  # Validate

    @property
    def start_time(self) -> str:
        return self._start_time

    @property
    def end_time(self) -> str:
        return self._end_time

    def is_class_today(self, date: datetime = None) -> bool:
        """Polymorphism: Check if today is a lecture day"""
        if date is None:
            date = datetime.now()
        day_abbr = date.strftime("%a")  # Mon, Tue, etc.
        return day_abbr in self._days

    def to_dict(self) -> dict:
        return {
            "course_name": self._id,
            "degree": self._degree,
            "section": self._section,
            "days": ",".join(sorted(self._days)),
            "start_time": self._start_time,
            "end_time": self._end_time
        }

    def __str__(self) -> str:
        return f"{self._id} ({self._degree} {self._section}) on {', '.join(sorted(self._days))}"