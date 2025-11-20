# backend/Person.py
from .Entity import Entity


class Person(Entity):
    """Base class for Admin and Student - shows Inheritance"""

    def __init__(self, id: str, name: str):
        super().__init__(id)
        self._name = name.strip()

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str):
        self._name = value.strip()

    def to_dict(self) -> dict:
        return {"name": self._name, "id": self._id}