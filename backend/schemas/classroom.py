from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ClassCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class StudentEnrollmentRequest(BaseModel):
    identifier: str = Field(..., min_length=2, max_length=255)


class JoinClassRequest(BaseModel):
    join_code: str = Field(..., min_length=12, max_length=100)


class AssignedPackSummary(BaseModel):
    pack_id: str
    title: str


class EnrolledStudentSummary(BaseModel):
    id: str
    name: str
    email: str
    student_id: Optional[str] = None


class StudentClassSummary(BaseModel):
    id: str
    name: str
    created_at: datetime
    assigned_packs: List[AssignedPackSummary] = Field(default_factory=list)


class TeacherClassDetail(StudentClassSummary):
    student_count: int
    students: List[EnrolledStudentSummary] = Field(default_factory=list)


class CreatedClassResponse(TeacherClassDetail):
    join_code: str


class JoinCodeResponse(BaseModel):
    class_id: str
    join_code: str
