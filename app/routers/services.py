from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Service
from app.schemas import ServiceResponse
from typing import List

router = APIRouter(prefix="/api/services", tags=["services"])

@router.get("/", response_model=List[ServiceResponse])
async def get_all_services(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Service).where(Service.is_active == True))
    services = result.scalars().all()
    return services