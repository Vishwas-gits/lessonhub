import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String
from backend.database import Base


class LearningClass(Base):
    __tablename__ = "learning_classes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(120), nullable=False)
    join_code_hash = Column(String(64), nullable=False, unique=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class ClassEnrollment(Base):
    __tablename__ = "class_enrollments"

    class_id = Column(
        String(36),
        ForeignKey("learning_classes.id", ondelete="CASCADE"),
        primary_key=True,
    )
    student_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    enrollment_method = Column(String(16), nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class ClassPackAssignment(Base):
    __tablename__ = "class_pack_assignments"

    class_id = Column(
        String(36),
        ForeignKey("learning_classes.id", ondelete="CASCADE"),
        primary_key=True,
    )
    pack_id = Column(
        String(36),
        ForeignKey("learning_packs.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
