from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional
from enum import Enum

class UserRole(str, Enum):
    patient = "patient"
    doctor = "doctor"
    admin = "admin"
    sys_admin = "sys_admin"

class AppointmentStatus(str, Enum):
    active = "active"
    confirmed = "confirmed"
    completed = "completed"
    cancelled = "cancelled"

# User schemas
class UserCreate(BaseModel):
    phone: str
    email: EmailStr
    password: str
    role: UserRole = UserRole.patient

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    phone: str
    email: str
    role: UserRole

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

# Doctor schemas
class DoctorBase(BaseModel):
    full_name: str
    specialization: str
    experience_years: Optional[int] = None

class DoctorResponse(DoctorBase):
    id: int
    user_id: int

    class Config:
        from_attributes = True

# Service schemas
class ServiceResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    price: float
    duration_minutes: int

    class Config:
        from_attributes = True

# Appointment schemas
class AppointmentCreate(BaseModel):
    doctor_id: int
    service_id: int
    appointment_time: datetime

class AppointmentResponse(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    service_id: int
    appointment_time: datetime
    status: AppointmentStatus
    doctor_notes: Optional[str]

    class Config:
        from_attributes = True

# Добавьте в конец файла schemas.py

class AvailableSlot(BaseModel):
    doctor_id: int
    doctor_name: str
    start_time: datetime
    end_time: datetime
    service_id: int
    service_name: str
    service_price: float
    service_duration: int

class BookAppointmentRequest(BaseModel):
    doctor_id: int
    service_id: int
    appointment_time: datetime