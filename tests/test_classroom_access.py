import hashlib
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient

from backend.database import SessionLocal, get_db
from backend.main import app
from backend.models import LearningClass, LearningPack, User, UserSession
from backend.schemas.contract import ContractCreate, ObjectiveItem
from backend.services.contract_service import create_objective_contract
from backend.services.source_service import create_source_document_and_version


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def create_test_user(db, role):
    user_id = str(uuid.uuid4())
    user = User(
        id=user_id,
        name=f"Test {role}",
        email=f"{role}_{user_id[:8]}@foundry.edu",
        student_id=f"STU-{user_id[:8].upper()}" if role == "student" else None,
        password_hash="test-hash",
        role=role,
    )
    db.add(user)
    db.flush()
    token = f"lf_sess_test_{user_id}"
    db.add(UserSession(
        token=token,
        user_id=user.id,
        role=role,
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    ))
    db.commit()
    return user, {"Authorization": f"Bearer {token}"}


def create_owned_pack(db, teacher):
    source = create_source_document_and_version(
        db,
        f"Class source {uuid.uuid4().hex[:8]}",
        "Class assignment test source content.",
        owner_id=teacher.id,
    )
    contract = create_objective_contract(
        db,
        ContractCreate(
            source_version_id=source.id,
            title="Class access pack",
            target_learner_level="Grade 8",
            expected_difficulty="Medium",
            objectives=[
                ObjectiveItem(code="LO-01", description="Learn the topic", bloom_level="Understand"),
                ObjectiveItem(code="LO-02", description="Apply the topic", bloom_level="Apply"),
            ],
            constraints={},
        ),
        owner_id=teacher.id,
    )
    pack = LearningPack(
        contract_id=contract.id,
        source_version_id=source.id,
        owner_id=teacher.id,
    )
    db.add(pack)
    db.commit()
    return pack


def test_teacher_enrollment_and_pack_assignment_grant_only_assigned_student_access(client, db):
    teacher, teacher_headers = create_test_user(db, "teacher")
    student, student_headers = create_test_user(db, "student")
    pack = create_owned_pack(db, teacher)

    created = client.post(
        "/api/v1/teacher/classes",
        headers=teacher_headers,
        json={"name": "Biology 8A"},
    )
    assert created.status_code == 201
    class_data = created.json()
    assert class_data["join_code"]
    assert class_data["student_count"] == 0

    enrolled = client.post(
        f"/api/v1/teacher/classes/{class_data['id']}/students",
        headers=teacher_headers,
        json={"identifier": student.email},
    )
    assert enrolled.status_code == 200
    assert enrolled.json()["id"] == student.id

    assigned = client.post(
        f"/api/v1/teacher/classes/{class_data['id']}/packs/{pack.id}",
        headers=teacher_headers,
    )
    assert assigned.status_code == 200

    dashboard = client.get("/api/v1/student/dashboard", headers=student_headers)
    assert dashboard.status_code == 200
    assert [item["pack_id"] for item in dashboard.json()["available_packs"]] == [pack.id]

    projection = client.get(f"/api/v1/student/packs/{pack.id}", headers=student_headers)
    assert projection.status_code == 200

    removed = client.delete(
        f"/api/v1/teacher/classes/{class_data['id']}/students/{student.id}",
        headers=teacher_headers,
    )
    assert removed.status_code == 200
    denied = client.get(f"/api/v1/student/packs/{pack.id}", headers=student_headers)
    assert denied.status_code == 404


def test_student_join_code_is_hashed_rotatable_and_enforces_membership(client, db):
    teacher, teacher_headers = create_test_user(db, "teacher")
    student, student_headers = create_test_user(db, "student")
    created = client.post(
        "/api/v1/teacher/classes",
        headers=teacher_headers,
        json={"name": "Chemistry"},
    )
    class_data = created.json()
    join_code = class_data["join_code"]

    stored = db.query(LearningClass).filter(LearningClass.id == class_data["id"]).first()
    assert stored is not None
    assert stored.join_code_hash != join_code
    assert stored.join_code_hash == hashlib.sha256(join_code.encode("utf-8")).hexdigest()

    joined = client.post(
        "/api/v1/student/classes/join",
        headers=student_headers,
        json={"join_code": join_code},
    )
    assert joined.status_code == 200
    assert joined.json()["id"] == class_data["id"]

    rotated = client.post(
        f"/api/v1/teacher/classes/{class_data['id']}/join-code",
        headers=teacher_headers,
    )
    assert rotated.status_code == 200
    invalidated = client.post(
        "/api/v1/student/classes/join",
        headers=student_headers,
        json={"join_code": join_code},
    )
    assert invalidated.status_code == 404

    rejoined = client.post(
        "/api/v1/student/classes/join",
        headers=student_headers,
        json={"join_code": rotated.json()["join_code"]},
    )
    assert rejoined.status_code == 200
    assert len(client.get("/api/v1/student/classes", headers=student_headers).json()) == 1


def test_class_and_pack_management_are_teacher_scoped(client, db):
    teacher_a, headers_a = create_test_user(db, "teacher")
    teacher_b, headers_b = create_test_user(db, "teacher")
    student, student_headers = create_test_user(db, "student")
    pack_a = create_owned_pack(db, teacher_a)
    pack_b = create_owned_pack(db, teacher_b)
    created = client.post(
        "/api/v1/teacher/classes",
        headers=headers_a,
        json={"name": "Physics"},
    )
    class_id = created.json()["id"]

    foreign_class = client.get(
        f"/api/v1/teacher/classes/{class_id}",
        headers=headers_b,
    )
    assert foreign_class.status_code == 404

    foreign_pack = client.post(
        f"/api/v1/teacher/classes/{class_id}/packs/{pack_b.id}",
        headers=headers_a,
    )
    assert foreign_pack.status_code == 404

    unassigned = client.get(
        f"/api/v1/student/packs/{pack_a.id}",
        headers=student_headers,
    )
    assert unassigned.status_code == 404
    assert client.get(f"/api/v1/student/packs/{pack_a.id}").status_code == 401
