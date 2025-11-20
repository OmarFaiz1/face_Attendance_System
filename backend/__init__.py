# backend/__init__.py
from .Database import Database
from .Admin import Admin
from .Student import Student
from .Attendance import Attendance
from .Course import Course
from .Person import Person
from .Entity import Entity

__all__ = ['Database', 'Admin', 'Student', 'Attendance', 'Course', 'Person', 'Entity']