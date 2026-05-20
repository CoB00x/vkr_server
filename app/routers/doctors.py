from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models import Doctor
from app.schemas import DoctorResponse
from typing import List

router = APIRouter(prefix="/api/doctors", tags=["doctors"])

@router.get("/", response_model=List[DoctorResponse])
async def get_all_doctors(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Doctor))
    doctors = result.scalars().all()
    return doctors

@router.get("/{doctor_id}", response_model=DoctorResponse)
async def get_doctor(doctor_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Doctor).where(Doctor.id == doctor_id))
    doctor = result.scalar_one_or_none()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doctor

@router.get("/{doctor_id}/available-times")
async def get_available_times(doctor_id: int, date: str, db: AsyncSession = Depends(get_db)):
    """
    Возвращает доступные временные слоты для врача на конкретную дату.
    Здесь должна быть логика расчета свободных слотов на основе расписания и существующих записей.
    """
    # Упрощенная реализация для примера
    return {"available_times": ["09:00", "09:30", "10:00", "10:30"]}