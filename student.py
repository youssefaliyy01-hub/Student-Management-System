from dataclasses import dataclass

@dataclass
class Student:
    student_code: str
    name: str
    department: str
    level: str
    email: str = ""
    phone: str = ""
    id: int = 0
    