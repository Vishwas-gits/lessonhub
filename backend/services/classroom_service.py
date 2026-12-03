import hashlib
import secrets
from typing import List, Tuple
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.models.classroom import ClassEnrollment, ClassPackAssignment, LearningClass
from backend.models.contract import ObjectiveContract
from backend.models.pack import LearningPack
from backend.models.user import User


def _hash_join_code(join_code: str) -> str:
    return hashlib.sha256(join_code.strip().encode("utf-8")).hexdigest()


def _new_join_code() -> str:
    return secrets.token_urlsafe(18)


def create_class(db: Session, owner_id: str, name: str) -> Tuple[LearningClass, str]:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Class name cannot be empty.")

    join_code = _new_join_code()
    classroom = LearningClass(
        owner_id=owner_id,
        name=clean_name,
        join_code_hash=_hash_join_code(join_code),
    )
    db.add(classroom)
    db.commit()
    db.refresh(classroom)
    return classroom, join_code


def get_owned_class(db: Session, class_id: str, owner_id: str) -> LearningClass:
    classroom = db.query(LearningClass).filter(
        LearningClass.id == class_id,
        LearningClass.owner_id == owner_id,
        LearningClass.is_active.is_(True),
    ).first()
    if not classroom:
        raise ValueError("Class not found.")
    return classroom


def rotate_class_join_code(db: Session, classroom: LearningClass) -> str:
    join_code = _new_join_code()
    classroom.join_code_hash = _hash_join_code(join_code)
    db.commit()
    return join_code


def enroll_student(
    db: Session,
    classroom: LearningClass,
    identifier: str,
    enrollment_method: str = "teacher",
) -> User:
    clean_identifier = identifier.strip().lower()
    student = db.query(User).filter(
        User.role.ilike("student"),
        (func.lower(User.email) == clean_identifier)
        | (func.lower(User.student_id) == clean_identifier),
    ).first()
    if not student:
        raise ValueError("Student account not found.")

    _create_enrollment(db, classroom, student.id, enrollment_method)
    return student


def _create_enrollment(
    db: Session,
    classroom: LearningClass,
    student_id: str,
    enrollment_method: str,
) -> None:
    enrollment = db.get(
        ClassEnrollment,
        {"class_id": classroom.id, "student_id": student_id},
    )
    if not enrollment:
        db.add(ClassEnrollment(
            class_id=classroom.id,
            student_id=student_id,
            enrollment_method=enrollment_method,
        ))
        db.commit()


def join_class_with_code(db: Session, student_id: str, join_code: str) -> LearningClass:
    clean_code = join_code.strip()
    classroom = db.query(LearningClass).filter(
        LearningClass.join_code_hash == _hash_join_code(clean_code),
        LearningClass.is_active.is_(True),
    ).first()
    if not classroom:
        raise ValueError("Invalid or inactive class join code.")
    _create_enrollment(db, classroom, student_id, "join_code")
    return classroom


def remove_student_from_class(db: Session, classroom: LearningClass, student_id: str) -> None:
    enrollment = db.get(
        ClassEnrollment,
        {"class_id": classroom.id, "student_id": student_id},
    )
    if enrollment:
        db.delete(enrollment)
        db.commit()


def assign_pack_to_class(db: Session, classroom: LearningClass, pack_id: str) -> None:
    pack = db.query(LearningPack).filter(
        LearningPack.id == pack_id,
        LearningPack.owner_id == classroom.owner_id,
    ).first()
    if not pack:
        raise ValueError("Learning pack not found.")

    assignment = db.get(
        ClassPackAssignment,
        {"class_id": classroom.id, "pack_id": pack_id},
    )
    if not assignment:
        db.add(ClassPackAssignment(class_id=classroom.id, pack_id=pack_id))
        db.commit()


def remove_pack_from_class(db: Session, classroom: LearningClass, pack_id: str) -> None:
    assignment = db.get(
        ClassPackAssignment,
        {"class_id": classroom.id, "pack_id": pack_id},
    )
    if assignment:
        db.delete(assignment)
        db.commit()


def assigned_packs_for_class(db: Session, class_id: str) -> List[LearningPack]:
    return (
        db.query(LearningPack)
        .join(ClassPackAssignment, ClassPackAssignment.pack_id == LearningPack.id)
        .join(ObjectiveContract, ObjectiveContract.id == LearningPack.contract_id)
        .filter(ClassPackAssignment.class_id == class_id)
        .order_by(LearningPack.created_at.desc())
        .all()
    )


def students_in_class(db: Session, class_id: str) -> List[User]:
    return (
        db.query(User)
        .join(ClassEnrollment, ClassEnrollment.student_id == User.id)
        .filter(ClassEnrollment.class_id == class_id, User.role.ilike("student"))
        .order_by(User.name)
        .all()
    )


def list_teacher_classes(db: Session, owner_id: str) -> List[LearningClass]:
    return (
        db.query(LearningClass)
        .filter(LearningClass.owner_id == owner_id, LearningClass.is_active.is_(True))
        .order_by(LearningClass.created_at.desc())
        .all()
    )


def list_student_classes(db: Session, student_id: str) -> List[LearningClass]:
    return (
        db.query(LearningClass)
        .join(ClassEnrollment, ClassEnrollment.class_id == LearningClass.id)
        .filter(
            ClassEnrollment.student_id == student_id,
            LearningClass.is_active.is_(True),
        )
        .order_by(LearningClass.created_at.desc())
        .all()
    )


def student_has_pack_access(db: Session, student_id: str, pack_id: str) -> bool:
    return (
        db.query(ClassPackAssignment.class_id)
        .join(ClassEnrollment, ClassEnrollment.class_id == ClassPackAssignment.class_id)
        .join(LearningClass, LearningClass.id == ClassEnrollment.class_id)
        .filter(
            ClassPackAssignment.pack_id == pack_id,
            ClassEnrollment.student_id == student_id,
            LearningClass.is_active.is_(True),
        )
        .first()
        is not None
    )


def list_student_assigned_packs(db: Session, student_id: str) -> List[LearningPack]:
    return (
        db.query(LearningPack)
        .join(ClassPackAssignment, ClassPackAssignment.pack_id == LearningPack.id)
        .join(ClassEnrollment, ClassEnrollment.class_id == ClassPackAssignment.class_id)
        .join(LearningClass, LearningClass.id == ClassEnrollment.class_id)
        .filter(
            ClassEnrollment.student_id == student_id,
            LearningClass.is_active.is_(True),
        )
        .distinct()
        .order_by(LearningPack.created_at.desc())
        .all()
    )
