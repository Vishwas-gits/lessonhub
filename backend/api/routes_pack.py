from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.auth.dependencies import require_teacher
from backend.auth.ownership import require_owned_contract, require_owned_pack
from backend.models.user import User
from backend.models.pack import LearningPack
from backend.services.pack_service import generate_and_save_learning_pack, get_pack_details

router = APIRouter(prefix="/packs", tags=["Learning Packs"])

class GeneratePackRequest(BaseModel):
    contract_id: str

@router.post("/generate")
def generate_pack(
    payload: GeneratePackRequest,
    teacher: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    try:
        require_owned_contract(db, payload.contract_id, teacher.id)
        pack = generate_and_save_learning_pack(db, payload.contract_id, owner_id=teacher.id)
        return get_pack_details(db, pack.id)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        raise HTTPException(status_code=502, detail=str(re))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

@router.get("/{pack_id}")
def get_pack(
    pack_id: str,
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    try:
        require_owned_pack(db, pack_id, user.id)
        return get_pack_details(db, pack_id)
    except HTTPException:
        raise
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("")
def list_packs(
    user: User = Depends(require_teacher),
    db: Session = Depends(get_db)
):
    query = db.query(LearningPack).filter(LearningPack.owner_id == user.id)
    
    packs = query.order_by(LearningPack.created_at.desc()).all()
    results = []
    for p in packs:
        results.append({
            "id": p.id,
            "contract_id": p.contract_id,
            "contract_title": p.contract.title if p.contract else "Untitled",
            "source_version_id": p.source_version_id,
            "owner_id": p.owner_id,
            "created_at": p.created_at.isoformat()
        })
    return results
