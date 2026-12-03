from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models.contract import ObjectiveContract
from backend.schemas.contract import ContractCreate, ContractResponse, ObjectiveResponse
from backend.services.contract_service import create_objective_contract
from backend.auth.dependencies import require_teacher
from backend.models.user import User
from backend.auth.ownership import require_owned_contract, require_owned_source_version

router = APIRouter(prefix="/contracts", tags=["Objective Contracts"])

@router.post("", response_model=ContractResponse)
def create_contract(
    payload: ContractCreate,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    require_owned_source_version(db, payload.source_version_id, teacher.id)
    try:
        contract = create_objective_contract(db, payload, owner_id=teacher.id)
        return ContractResponse(
            id=contract.id,
            source_version_id=contract.source_version_id,
            title=contract.title,
            target_learner_level=contract.target_learner_level,
            expected_difficulty=contract.expected_difficulty,
            constraints={},
            objectives=[ObjectiveResponse.model_validate(o) for o in contract.objectives],
            created_at=contract.created_at
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Contract creation failed: {str(e)}")

@router.get("/{contract_id}", response_model=ContractResponse)
def get_contract(
    contract_id: str,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    contract = require_owned_contract(db, contract_id, teacher.id)
    return ContractResponse(
        id=contract.id,
        source_version_id=contract.source_version_id,
        title=contract.title,
        target_learner_level=contract.target_learner_level,
        expected_difficulty=contract.expected_difficulty,
        constraints={},
        objectives=[ObjectiveResponse.model_validate(o) for o in contract.objectives],
        created_at=contract.created_at
    )
