from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional

from database import get_db, create_tables, User, Property, Room, Booking, Payment, Complaint
from database import UserStatus, UserRole, PropertyStatus, RoomStatus, BookingStatus, PaymentStatus
from auth import hash_password, verify_password, create_access_token, get_current_user, require_role
from schemas import (
    UserRegister, UserLogin, UserOut, TokenOut,
    PropertyCreate, PropertyOut,
    RoomCreate, RoomOut,
    BookingCreate, BookingStatusUpdate, BookingOut,
    PaymentCreate, PaymentOut,
    ComplaintCreate, ComplaintUpdate, ComplaintOut
)

app = FastAPI(title="PG Management System", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    create_tables()
    # Create default admin if not exists
    db = next(get_db())
    admin = db.query(User).filter(User.email == "admin@pg.com").first()
    if not admin:
        admin = User(
            full_name="Super Admin",
            email="admin@pg.com",
            mobile="9999999999",
            hashed_password=hash_password("admin123"),
            role=UserRole.admin,
            status=UserStatus.approved
        )
        db.add(admin)
        db.commit()
    db.close()


# ══════════════════════════════════════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/auth/register", response_model=UserOut)
def register(data: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "Email already registered")
    if db.query(User).filter(User.mobile == data.mobile).first():
        raise HTTPException(400, "Mobile already registered")
    if data.role not in ["tenant", "owner"]:
        raise HTTPException(400, "Role must be tenant or owner")

    user = User(
        full_name=data.full_name,
        email=data.email,
        mobile=data.mobile,
        hashed_password=hash_password(data.password),
        role=data.role,
        status=UserStatus.pending
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/auth/login", response_model=TokenOut)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(401, "Invalid credentials")
    if user.status == UserStatus.rejected:
        raise HTTPException(403, "Account rejected by admin")
    if user.status == UserStatus.suspended:
        raise HTTPException(403, "Account suspended")
    if user.status == UserStatus.pending:
        raise HTTPException(403, "Account pending admin approval")

    token = create_access_token({"sub": user.id, "role": user.role})
    return {"access_token": token, "user": user}


@app.get("/api/auth/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/admin/users", response_model=List[UserOut])
def list_users(db: Session = Depends(get_db), admin=Depends(require_role("admin"))):
    return db.query(User).filter(User.role != UserRole.admin).all()


@app.put("/api/admin/users/{user_id}/status")
def update_user_status(user_id: int, status: str, db: Session = Depends(get_db), admin=Depends(require_role("admin"))):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    if status not in ["approved", "rejected", "suspended", "pending"]:
        raise HTTPException(400, "Invalid status")
    user.status = status
    db.commit()
    return {"message": f"User status updated to {status}"}


@app.put("/api/admin/properties/{prop_id}/status")
def update_property_status(prop_id: int, status: str, db: Session = Depends(get_db), admin=Depends(require_role("admin"))):
    prop = db.query(Property).filter(Property.id == prop_id).first()
    if not prop:
        raise HTTPException(404, "Property not found")
    prop.status = status
    db.commit()
    return {"message": f"Property status updated to {status}"}


@app.get("/api/admin/complaints", response_model=List[ComplaintOut])
def admin_complaints(db: Session = Depends(get_db), admin=Depends(require_role("admin"))):
    return db.query(Complaint).all()


@app.get("/api/admin/stats")
def admin_stats(db: Session = Depends(get_db), admin=Depends(require_role("admin"))):
    return {
        "total_users": db.query(User).filter(User.role != "admin").count(),
        "pending_users": db.query(User).filter(User.status == "pending").count(),
        "total_properties": db.query(Property).count(),
        "pending_properties": db.query(Property).filter(Property.status == "pending").count(),
        "open_complaints": db.query(Complaint).filter(Complaint.status == "open").count(),
        "total_payments": db.query(Payment).filter(Payment.status == "paid").count(),
    }


@app.get("/api/admin/properties", response_model=List[PropertyOut])
def admin_properties(db: Session = Depends(get_db), admin=Depends(require_role("admin"))):
    """Return full property list (including pending) for admin dashboard."""
    return db.query(Property).all()


# ══════════════════════════════════════════════════════════════════════════════
# PROPERTIES
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/property", response_model=PropertyOut)
def create_property(data: PropertyCreate, db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    prop = Property(**data.model_dump(), owner_id=owner.id, status=PropertyStatus.pending)
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


@app.get("/api/property", response_model=List[PropertyOut])
def list_properties(city: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Property).filter(Property.status == PropertyStatus.approved)
    if city:
        q = q.filter(Property.city.ilike(f"%{city}%"))
    return q.all()


@app.get("/api/property/my", response_model=List[PropertyOut])
def my_properties(db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    return db.query(Property).filter(Property.owner_id == owner.id).all()


@app.get("/api/property/{prop_id}", response_model=PropertyOut)
def get_property(prop_id: int, db: Session = Depends(get_db)):
    prop = db.query(Property).filter(Property.id == prop_id).first()
    if not prop:
        raise HTTPException(404, "Property not found")
    return prop


@app.put("/api/property/{prop_id}", response_model=PropertyOut)
def update_property(prop_id: int, data: PropertyCreate, db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    prop = db.query(Property).filter(Property.id == prop_id, Property.owner_id == owner.id).first()
    if not prop:
        raise HTTPException(404, "Property not found")
    for k, v in data.model_dump().items():
        setattr(prop, k, v)
    db.commit()
    db.refresh(prop)
    return prop


@app.delete("/api/property/{prop_id}")
def delete_property(prop_id: int, db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    prop = db.query(Property).filter(Property.id == prop_id, Property.owner_id == owner.id).first()
    if not prop:
        raise HTTPException(404, "Property not found")
    prop.status = PropertyStatus.inactive
    db.commit()
    return {"message": "Property deactivated"}


# ══════════════════════════════════════════════════════════════════════════════
# ROOMS
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/property/{prop_id}/rooms", response_model=RoomOut)
def create_room(prop_id: int, data: RoomCreate, db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    prop = db.query(Property).filter(Property.id == prop_id, Property.owner_id == owner.id).first()
    if not prop:
        raise HTTPException(404, "Property not found")
    room = Room(**data.model_dump(), property_id=prop_id)
    db.add(room)
    db.commit()
    db.refresh(room)
    return room


@app.get("/api/property/{prop_id}/rooms", response_model=List[RoomOut])
def list_rooms(prop_id: int, db: Session = Depends(get_db)):
    return db.query(Room).filter(Room.property_id == prop_id).all()


@app.put("/api/rooms/{room_id}", response_model=RoomOut)
def update_room(room_id: int, data: RoomCreate, db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    room = db.query(Room).filter(Room.id == room_id).first()
    if not room:
        raise HTTPException(404, "Room not found")
    for k, v in data.model_dump().items():
        setattr(room, k, v)
    db.commit()
    db.refresh(room)
    return room


# ══════════════════════════════════════════════════════════════════════════════
# BOOKINGS
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/booking", response_model=BookingOut)
def create_booking(data: BookingCreate, db: Session = Depends(get_db), tenant=Depends(require_role("tenant"))):
    room = db.query(Room).filter(Room.id == data.room_id).first()
    if not room:
        raise HTTPException(404, "Room not found")
    if room.occupied_beds >= room.capacity:
        raise HTTPException(400, "Room is full")
    booking = Booking(tenant_id=tenant.id, **data.model_dump())
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


@app.get("/api/booking/my", response_model=List[BookingOut])
def my_bookings(db: Session = Depends(get_db), tenant=Depends(require_role("tenant"))):
    return db.query(Booking).filter(Booking.tenant_id == tenant.id).all()


@app.get("/api/booking/owner", response_model=List[BookingOut])
def owner_bookings(db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    prop_ids = [p.id for p in db.query(Property).filter(Property.owner_id == owner.id).all()]
    room_ids = [r.id for r in db.query(Room).filter(Room.property_id.in_(prop_ids)).all()]
    return db.query(Booking).filter(Booking.room_id.in_(room_ids)).all()


@app.put("/api/booking/{booking_id}", response_model=BookingOut)
def update_booking(booking_id: int, data: BookingStatusUpdate, db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(404, "Booking not found")
    booking.status = data.status
    if data.status == BookingStatus.approved:
        booking.check_in_date = datetime.utcnow()
        room = db.query(Room).filter(Room.id == booking.room_id).first()
        if room:
            room.occupied_beds += 1
            if room.occupied_beds >= room.capacity:
                room.status = RoomStatus.occupied
    elif data.status == BookingStatus.checked_out:
        booking.check_out_date = datetime.utcnow()
        room = db.query(Room).filter(Room.id == booking.room_id).first()
        if room and room.occupied_beds > 0:
            room.occupied_beds -= 1
            room.status = RoomStatus.available
    db.commit()
    db.refresh(booking)
    return booking


# ══════════════════════════════════════════════════════════════════════════════
# PAYMENTS
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/payment", response_model=PaymentOut)
def create_payment(data: PaymentCreate, db: Session = Depends(get_db), tenant=Depends(require_role("tenant"))):
    payment = Payment(tenant_id=tenant.id, status=PaymentStatus.paid, paid_at=datetime.utcnow(), **data.model_dump())
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment


@app.get("/api/payment/my", response_model=List[PaymentOut])
def my_payments(db: Session = Depends(get_db), tenant=Depends(require_role("tenant"))):
    return db.query(Payment).filter(Payment.tenant_id == tenant.id).order_by(Payment.created_at.desc()).all()


@app.get("/api/payment/owner", response_model=List[PaymentOut])
def owner_payments(db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    # Get tenant IDs who are in owner's properties
    prop_ids = [p.id for p in db.query(Property).filter(Property.owner_id == owner.id).all()]
    room_ids = [r.id for r in db.query(Room).filter(Room.property_id.in_(prop_ids)).all()]
    tenant_ids = [b.tenant_id for b in db.query(Booking).filter(Booking.room_id.in_(room_ids)).all()]
    return db.query(Payment).filter(Payment.tenant_id.in_(tenant_ids)).order_by(Payment.created_at.desc()).all()


# ══════════════════════════════════════════════════════════════════════════════
# COMPLAINTS
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/complaint", response_model=ComplaintOut)
def create_complaint(data: ComplaintCreate, db: Session = Depends(get_db), tenant=Depends(require_role("tenant"))):
    complaint = Complaint(tenant_id=tenant.id, **data.model_dump())
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


@app.get("/api/complaint/my", response_model=List[ComplaintOut])
def my_complaints(db: Session = Depends(get_db), tenant=Depends(require_role("tenant"))):
    return db.query(Complaint).filter(Complaint.tenant_id == tenant.id).all()


@app.get("/api/complaint/owner", response_model=List[ComplaintOut])
def owner_complaints(db: Session = Depends(get_db), owner=Depends(require_role("owner"))):
    prop_ids = [p.id for p in db.query(Property).filter(Property.owner_id == owner.id).all()]
    return db.query(Complaint).filter(Complaint.property_id.in_(prop_ids)).all()


@app.put("/api/complaint/{complaint_id}", response_model=ComplaintOut)
def update_complaint(complaint_id: int, data: ComplaintUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(404, "Complaint not found")
    complaint.status = data.status
    complaint.resolution = data.resolution
    complaint.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(complaint)
    return complaint


@app.get("/")
def root():
    return {"message": "PG Management System API", "docs": "/docs"}
