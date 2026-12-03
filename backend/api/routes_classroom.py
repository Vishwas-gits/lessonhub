from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.auth.dependencies import require_student, require_teacher
from backend.database import get_db
from backend.models.classroom import LearningClass
from backend.models.pack import LearningPack
from backend.models.user import User
from backend.schemas.classroom import (
    AssignedPackSummary,
    ClassCreateRequest,
    CreatedClassResponse,
    EnrolledStudentSummary,
    JoinClassRequest,
    JoinCodeResponse,
    StudentClassSummary,
    StudentEnrollmentRequest,
    TeacherClassDetail,
)
from backend.services.classroom_service import (
    assign_pack_to_class,
    assigned_packs_for_class,
    create_class,
    enroll_student,
    get_owned_class,
    join_class_with_code,
    list_student_classes,
    list_teacher_classes,
    remove_pack_from_class,
    remove_student_from_class,
    rotate_class_join_code,
    students_in_class,
)

router = APIRouter(tags=["Classrooms"])


def _assigned_pack_summaries(db: Session, class_id: str) -> List[AssignedPackSummary]:
    return [
        AssignedPackSummary(pack_id=pack.id, title=pack.contract.title)
        for pack in assigned_packs_for_class(db, class_id)
    ]


def _student_class_summary(db: Session, classroom: LearningClass) -> StudentClassSummary:
    return StudentClassSummary(
        id=classroom.id,
        name=classroom.name,
        created_at=classroom.created_at,
        assigned_packs=_assigned_pack_summaries(db, classroom.id),
    )


def _teacher_class_detail(db: Session, classroom: LearningClass) -> TeacherClassDetail:
    students = students_in_class(db, classroom.id)
    return TeacherClassDetail(
        id=classroom.id,
        name=classroom.name,
        created_at=classroom.created_at,
        assigned_packs=_assigned_pack_summaries(db, classroom.id),
        student_count=len(students),
        students=[
            EnrolledStudentSummary(
                id=student.id,
                name=student.name,
                email=student.email,
                student_id=student.student_id,
            )
            for student in students
        ],
    )


@router.get("/teacher/classes", response_model=List[TeacherClassDetail])
def get_teacher_classes(
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    return [
        _teacher_class_detail(db, classroom)
        for classroom in list_teacher_classes(db, teacher.id)
    ]


@router.post(
    "/teacher/classes",
    response_model=CreatedClassResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_teacher_class(
    payload: ClassCreateRequest,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    try:
        classroom, join_code = create_class(db, teacher.id, payload.name)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    detail = _teacher_class_detail(db, classroom)
    return CreatedClassResponse(**detail.model_dump(), join_code=join_code)


@router.get("/teacher/classes/{class_id}", response_model=TeacherClassDetail)
def get_teacher_class(
    class_id: str,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    try:
        classroom = get_owned_class(db, class_id, teacher.id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    return _teacher_class_detail(db, classroom)


@router.post("/teacher/classes/{class_id}/join-code", response_model=JoinCodeResponse)
def regenerate_teacher_class_join_code(
    class_id: str,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    try:
        classroom = get_owned_class(db, class_id, teacher.id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    join_code = rotate_class_join_code(db, classroom)
    return JoinCodeResponse(class_id=classroom.id, join_code=join_code)


@router.post(
    "/teacher/classes/{class_id}/students",
    response_model=EnrolledStudentSummary,
)
def add_teacher_class_student(
    class_id: str,
    payload: StudentEnrollmentRequest,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    try:
        classroom = get_owned_class(db, class_id, teacher.id)
        student = enroll_student(db, classroom, payload.identifier)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    return EnrolledStudentSummary(
        id=student.id,
        name=student.name,
        email=student.email,
        student_id=student.student_id,
    )


@router.delete("/teacher/classes/{class_id}/students/{student_id}")
def remove_teacher_class_student(
    class_id: str,
    student_id: str,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    try:
        classroom = get_owned_class(db, class_id, teacher.id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    remove_student_from_class(db, classroom, student_id)
    return {"removed": True}


@router.post(
    "/teacher/classes/{class_id}/packs/{pack_id}",
    response_model=AssignedPackSummary,
)
def assign_teacher_class_pack(
    class_id: str,
    pack_id: str,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    try:
        classroom = get_owned_class(db, class_id, teacher.id)
        assign_pack_to_class(db, classroom, pack_id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    pack = db.query(LearningPack).filter(LearningPack.id == pack_id).first()
    return AssignedPackSummary(pack_id=pack.id, title=pack.contract.title)


@router.delete("/teacher/classes/{class_id}/packs/{pack_id}")
def remove_teacher_class_pack(
    class_id: str,
    pack_id: str,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db),
):
    try:
        classroom = get_owned_class(db, class_id, teacher.id)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    remove_pack_from_class(db, classroom, pack_id)
    return {"removed": True}


@router.get("/student/classes", response_model=List[StudentClassSummary])
def get_student_classes(
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    return [
        _student_class_summary(db, classroom)
        for classroom in list_student_classes(db, student.id)
    ]


@router.post("/student/classes/join", response_model=StudentClassSummary)
def join_student_class(
    payload: JoinClassRequest,
    student: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    try:
        classroom = join_class_with_code(db, student.id, payload.join_code)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    return _student_class_summary(db, classroom)
