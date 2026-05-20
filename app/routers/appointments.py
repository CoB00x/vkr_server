from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.database import get_db
from app.models import Appointment, Doctor, Service, UserRole
from app.schemas import AppointmentCreate, AppointmentResponse
from app.auth import get_current_user
from typing import List
from datetime import datetime

router = APIRouter(prefix="/api/appointments", tags=["appointments"])


@router.post("/", response_model=AppointmentResponse)
async def create_appointment(
        appointment_data: AppointmentCreate,
        current_user=Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """Запись на приём (доступно только авторизованным пациентам)"""
    # Проверяем существование врача
    doctor_result = await db.execute(select(Doctor).where(Doctor.id == appointment_data.doctor_id))
    doctor = doctor_result.scalar_one_or_none()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    # Проверяем существование услуги
    service_result = await db.execute(select(Service).where(Service.id == appointment_data.service_id))
    service = service_result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    # Проверяем, не занято ли время
    conflict_result = await db.execute(
        select(Appointment).where(
            and_(
                Appointment.doctor_id == appointment_data.doctor_id,
                Appointment.appointment_time == appointment_data.appointment_time,
                Appointment.status != "cancelled"
            )
        )
    )
    if conflict_result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Time slot already taken")

    new_appointment = Appointment(
        patient_id=current_user.id,
        doctor_id=appointment_data.doctor_id,
        service_id=appointment_data.service_id,
        appointment_time=appointment_data.appointment_time,
        status="active"
    )
    db.add(new_appointment)
    await db.commit()
    await db.refresh(new_appointment)
    return new_appointment


@router.get("/", response_model=List[AppointmentResponse])
async def get_my_appointments(
        current_user=Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
        only_future: bool = True
):
    """Получить записи текущего пользователя"""
    query = select(Appointment).where(Appointment.patient_id == current_user.id)
    if only_future:
        query = query.where(Appointment.appointment_time >= datetime.now())
    query = query.order_by(Appointment.appointment_time)

    result = await db.execute(query)
    appointments = result.scalars().all()
    return appointments


@router.delete("/{appointment_id}")
async def cancel_appointment(
        appointment_id: int,
        current_user=Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """Отменить запись на приём"""
    result = await db.execute(select(Appointment).where(Appointment.id == appointment_id))
    appointment = result.scalar_one_or_none()

    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.patient_id != current_user.id and current_user.role not in [UserRole.admin, UserRole.sys_admin]:
        raise HTTPException(status_code=403, detail="Not authorized to cancel this appointment")

    appointment.status = "cancelled"
    await db.commit()
    return {"message": "Appointment cancelled successfully"}