from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models import Service
from schemas import ServiceResponse
from typing import List

router = APIRouter(prefix="/api/services", tags=["services"])

@router.get("/", response_model=List[ServiceResponse])
async def get_all_services(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Service).where(Service.is_active == True))
    services = result.scalars().all()
    return services