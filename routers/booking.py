from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from datetime import datetime, timedelta
from typing import List, Optional
from database import get_db
from models import User, Doctor, Service, Appointment, DoctorService
from schemas import AvailableSlot, BookAppointmentRequest, AppointmentResponse
from auth import get_current_user
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/api/booking", tags=["booking"])


@router.get("/available-slots", response_model=List[AvailableSlot])
async def get_available_slots(
        service_id: Optional[int] = Query(None),
        doctor_id: Optional[int] = Query(None),
        date_from: Optional[datetime] = Query(None),
        date_to: Optional[datetime] = Query(None),
        db: AsyncSession = Depends(get_db)
):
    # Устанавливаем диапазон дат
    if not date_from:
        date_from = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if not date_to:
        date_to = date_from + timedelta(days=4)

    # Получаем услугу, если указана
    service = None
    if service_id:
        result = await db.execute(select(Service).where(Service.id == service_id))
        service = result.scalar_one_or_none()
        if not service:
            raise HTTPException(status_code=404, detail="Service not found")

    # Формируем запрос на врачей
    doctors_query = select(Doctor)

    if doctor_id:
        doctors_query = doctors_query.where(Doctor.id == doctor_id)

    # Если указана услуга, фильтруем врачей, которые предоставляют эту услугу
    if service_id and not doctor_id:
        doctors_query = doctors_query.join(DoctorService).where(DoctorService.service_id == service_id)

    result = await db.execute(doctors_query)
    doctors = result.scalars().all()

    # Получаем существующие записи
    appointments_query = select(Appointment).where(
        and_(
            Appointment.appointment_time >= date_from,
            Appointment.appointment_time <= date_to,
            Appointment.status != "cancelled"
        )
    )
    if doctor_id:
        appointments_query = appointments_query.where(Appointment.doctor_id == doctor_id)

    result = await db.execute(appointments_query)
    existing_appointments = result.scalars().all()

    # Занятые слоты
    busy_slots = {(apt.doctor_id, apt.appointment_time): True for apt in existing_appointments}

    # Получаем услуги для каждого врача
    available_slots = []
    WORK_START = 9
    WORK_END = 18

    for doctor in doctors:
        # Получаем услуги конкретного врача
        services_result = await db.execute(
            select(Service)
            .join(DoctorService, DoctorService.service_id == Service.id)
            .where(DoctorService.doctor_id == doctor.id)
            .where(Service.is_active == True)
        )
        doctor_services = services_result.scalars().all()

        # Если указана услуга, используем только её
        services_to_use = [s for s in doctor_services if service_id is None or s.id == service_id]

        for service_item in services_to_use:
            # Генерируем слоты для каждого дня
            current_date = date_from.date()
            end_date = date_to.date()

            while current_date <= end_date:
                if current_date.weekday() >= 6:  # пропускаем выходные
                    current_date += timedelta(days=1)
                    continue

                slot_start = datetime.combine(current_date, datetime.min.time().replace(hour=WORK_START))
                slot_end = datetime.combine(current_date, datetime.min.time().replace(hour=WORK_END))

                current_slot = slot_start
                while current_slot + timedelta(minutes=service_item.duration_minutes) <= slot_end:
                    slot_end_time = current_slot + timedelta(minutes=service_item.duration_minutes)

                    is_busy = busy_slots.get((doctor.id, current_slot), False)

                    if not is_busy and current_slot > datetime.now():
                        available_slots.append(AvailableSlot(
                            doctor_id=doctor.id,
                            doctor_name=doctor.full_name,
                            start_time=current_slot,
                            end_time=slot_end_time,
                            service_id=service_item.id,
                            service_name=service_item.name,
                            service_price=float(service_item.price),
                            service_duration=service_item.duration_minutes
                        ))

                    current_slot += timedelta(minutes=service_item.duration_minutes)

                current_date += timedelta(days=1)

    # Сортируем по дате и врачу
    available_slots.sort(key=lambda x: (x.start_time, x.doctor_id))

    return available_slots


@router.post("/book", response_model=AppointmentResponse)
async def book_appointment(
        booking: BookAppointmentRequest,
        current_user=Depends(get_current_user),
        db: AsyncSession = Depends(get_db)
):
    """Создать запись на приём"""

    # Проверяем, что пользователь пациент
    if current_user.role != "patient":
        raise HTTPException(status_code=403, detail="Only patients can book appointments")

    # Проверяем существование врача
    doctor_result = await db.execute(select(Doctor).where(Doctor.id == booking.doctor_id))
    doctor = doctor_result.scalar_one_or_none()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")

    # Проверяем существование услуги
    service_result = await db.execute(select(Service).where(Service.id == booking.service_id))
    service = service_result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    # Проверяем, что время не в прошлом
    if booking.appointment_time < datetime.now():
        raise HTTPException(status_code=400, detail="Cannot book appointment in the past")

    # Проверяем, что слот не занят
    existing_result = await db.execute(
        select(Appointment).where(
            and_(
                Appointment.doctor_id == booking.doctor_id,
                Appointment.appointment_time == booking.appointment_time,
                Appointment.status != "cancelled"
            )
        )
    )
    if existing_result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Time slot already taken")

    # Создаём запись
    new_appointment = Appointment(
        patient_id=current_user.id,
        doctor_id=booking.doctor_id,
        service_id=booking.service_id,
        appointment_time=booking.appointment_time,
        status="active"
    )

    db.add(new_appointment)
    await db.commit()
    await db.refresh(new_appointment)

    return new_appointment


@router.get("/doctor-services/{doctor_id}")
async def get_doctor_services(
        doctor_id: int,
        db: AsyncSession = Depends(get_db)
):
    """Получить список услуг, которые может предоставить врач"""

    # Получаем услуги, связанные с врачом через таблицу doctor_services
    result = await db.execute(
        select(Service)
        .join(DoctorService, DoctorService.service_id == Service.id)
        .where(DoctorService.doctor_id == doctor_id)
        .where(Service.is_active == True)
    )
    services = result.scalars().all()

    return [
        {
            "id": s.id,
            "name": s.name,
            "description": s.description,
            "price": float(s.price),
            "duration_minutes": s.duration_minutes
        }
        for s in services
    ]