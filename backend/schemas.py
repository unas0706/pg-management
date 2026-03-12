from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ── Auth ───────────────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    full_name: str
    email: str
    mobile: str
    password: str
    role: str = "tenant"  # tenant | owner

class UserLogin(BaseModel):
    email: str
    password: str

class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    mobile: str
    role: str
    status: str
    created_at: datetime
    class Config:
        from_attributes = True

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ── Property ───────────────────────────────────────────────────────────────────
class PropertyCreate(BaseModel):
    name: str
    address: str
    city: str
    facilities: Optional[str] = ""
    rent_min: float = 0
    rent_max: float = 0

class PropertyOut(BaseModel):
    id: int
    owner_id: int
    name: str
    address: str
    city: str
    facilities: Optional[str]
    rent_min: float
    rent_max: float
    status: str
    rating: float
    created_at: datetime
    class Config:
        from_attributes = True


# ── Room ───────────────────────────────────────────────────────────────────────
class RoomCreate(BaseModel):
    room_number: str
    capacity: int = 1
    rent: float
    amenities: Optional[str] = ""

class RoomOut(BaseModel):
    id: int
    property_id: int
    room_number: str
    capacity: int
    occupied_beds: int
    rent: float
    status: str
    amenities: Optional[str]
    class Config:
        from_attributes = True


# ── Booking ────────────────────────────────────────────────────────────────────
class BookingCreate(BaseModel):
    room_id: int
    message: Optional[str] = ""

class BookingStatusUpdate(BaseModel):
    status: str  # approved | rejected | checked_out

class BookingOut(BaseModel):
    id: int
    tenant_id: int
    room_id: int
    status: str
    message: Optional[str]
    check_in_date: Optional[datetime]
    check_out_date: Optional[datetime]
    created_at: datetime
    class Config:
        from_attributes = True


# ── Payment ────────────────────────────────────────────────────────────────────
class PaymentCreate(BaseModel):
    booking_id: Optional[int] = None
    amount: float
    month: str
    method: str = "online"

class PaymentOut(BaseModel):
    id: int
    tenant_id: int
    booking_id: Optional[int]
    amount: float
    month: str
    status: str
    method: str
    created_at: datetime
    paid_at: Optional[datetime]
    class Config:
        from_attributes = True


# ── Complaint ──────────────────────────────────────────────────────────────────
class ComplaintCreate(BaseModel):
    property_id: int
    title: str
    description: str
    room_number: Optional[str] = ""

class ComplaintUpdate(BaseModel):
    status: str
    resolution: Optional[str] = ""

class ComplaintOut(BaseModel):
    id: int
    tenant_id: int
    property_id: int
    title: str
    description: str
    room_number: Optional[str]
    status: str
    resolution: Optional[str]
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True
