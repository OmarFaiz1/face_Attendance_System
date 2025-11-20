# backend/Entity.py
from abc import ABC, abstractmethod
from typing import Any


class Entity(ABC):
    """Abstract base class demonstrating Abstraction & Inheritance"""

    def __init__(self, id: str):
        self._id = id  # Encapsulation: protected attribute

    @property
    def id(self) -> str:
        return self._id

    @abstractmethod
    def to_dict(self) -> dict:
        """Force all subclasses to implement this (Polymorphism ready)"""
        pass

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(id={self._id})"