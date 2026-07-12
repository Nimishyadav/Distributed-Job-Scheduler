from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("/{run_id}", response_model=schemas.JobRunRead)
async def get_run(run_id: str, db: AsyncSession = Depends(get_db)):
    run = await crud.get_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    return run
