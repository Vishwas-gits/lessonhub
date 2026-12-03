from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.models.contract import ObjectiveContract
from backend.models.pack import AssetVersion, GeneratedAsset, LearningPack
from backend.models.quiz import QuizQuestion, QuizQuestionVersion
from backend.models.source import SourceDocument, SourceVersion


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Resource not found."
    )


def require_owned_source(db: Session, source_id: str, owner_id: str) -> SourceDocument:
    source = db.query(SourceDocument).filter(
        SourceDocument.id == source_id,
        SourceDocument.owner_id == owner_id
    ).first()
    if not source:
        raise _not_found()
    return source


def require_owned_source_version(db: Session, version_id: str, owner_id: str) -> SourceVersion:
    version = (
        db.query(SourceVersion)
        .join(SourceDocument, SourceDocument.id == SourceVersion.source_document_id)
        .filter(SourceVersion.id == version_id, SourceDocument.owner_id == owner_id)
        .first()
    )
    if not version:
        raise _not_found()
    return version


def require_owned_contract(db: Session, contract_id: str, owner_id: str) -> ObjectiveContract:
    contract = db.query(ObjectiveContract).filter(
        ObjectiveContract.id == contract_id,
        ObjectiveContract.owner_id == owner_id
    ).first()
    if not contract:
        raise _not_found()
    return contract


def require_owned_pack(db: Session, pack_id: str, owner_id: str) -> LearningPack:
    pack = db.query(LearningPack).filter(
        LearningPack.id == pack_id,
        LearningPack.owner_id == owner_id
    ).first()
    if not pack:
        raise _not_found()
    return pack


def require_owned_question_pack(db: Session, question_id: str, owner_id: str) -> LearningPack:
    pack = (
        db.query(LearningPack)
        .join(GeneratedAsset, GeneratedAsset.learning_pack_id == LearningPack.id)
        .join(QuizQuestion, QuizQuestion.asset_id == GeneratedAsset.id)
        .filter(QuizQuestion.id == question_id, LearningPack.owner_id == owner_id)
        .first()
    )
    if not pack:
        raise _not_found()
    return pack


def require_owned_asset_version_pack(
    db: Session,
    version_id: str,
    owner_id: str
) -> LearningPack:
    pack = (
        db.query(LearningPack)
        .join(GeneratedAsset, GeneratedAsset.learning_pack_id == LearningPack.id)
        .join(AssetVersion, AssetVersion.asset_id == GeneratedAsset.id)
        .filter(AssetVersion.id == version_id, LearningPack.owner_id == owner_id)
        .first()
    )
    if not pack:
        raise _not_found()
    return pack


def require_owned_question_version_pack(
    db: Session,
    version_id: str,
    owner_id: str
) -> LearningPack:
    pack = (
        db.query(LearningPack)
        .join(GeneratedAsset, GeneratedAsset.learning_pack_id == LearningPack.id)
        .join(QuizQuestion, QuizQuestion.asset_id == GeneratedAsset.id)
        .join(QuizQuestionVersion, QuizQuestionVersion.question_id == QuizQuestion.id)
        .filter(QuizQuestionVersion.id == version_id, LearningPack.owner_id == owner_id)
        .first()
    )
    if not pack:
        raise _not_found()
    return pack
