# 🏠 PG Management System – MVP

A full-stack Paying Guest management platform with role-based dashboards (Admin, Owner, Tenant) built using **FastAPI (backend)** + **vanilla HTML/JS (frontend)**.

---

## 🚀 Quick Start (Local)

### 1) Clone the repo

```bash
git clone <repo-url> pg-management
cd pg-management
```

### 2) Start the backend (FastAPI)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate       # macOS/Linux
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3) Start the frontend (static site)

```bash
cd frontend
python -m http.server 3000
```

Then open: **http://localhost:3000**

> ✅ Tip: If you need to restart quickly, run `./start.sh` from the repo root (Linux/macOS).

---

## 🔐 Default Admin Login

| Role  | Email        | Password |
| ----- | ------------ | -------- |
| Admin | admin@pg.com | admin123 |

> New owners/tenants must register and then be approved by the admin.

---

## 🧩 Project Structure

```
pg-management/
├── backend/               # FastAPI backend + SQLite
│   ├── main.py            # API routes
│   ├── database.py        # SQLAlchemy models + DB setup
│   ├── auth.py            # JWT auth + password hashing
│   ├── schemas.py         # Pydantic models
│   └── requirements.txt   # Python deps
│
├── frontend/              # Static frontend (HTML + JS)
│   ├── index.html         # Landing / home page
│   ├── assets/
│   │   ├── app.js         # shared API helpers + auth
│   │   └── style.css      # UI styles
│   └── pages/             # Role-based dashboards
│       ├── login.html
│       ├── register.html
│       ├── tenant.html
│       ├── owner.html
│       └── admin.html
│
├── start.sh               # One-command startup script (Linux/macOS)
└── README.md
```

---

## 📌 How to Use

### 1) Register (Owner/Tenant)

- Go to **Register** page
- Fill details & submit
- Admin must approve your account before you can log in

### 2) Admin Workflow

- Log in as **admin@pg.com / admin123**
- Approve new users from the **Users** section
- Approve / reject new PG properties from the **Properties** section
- View and manage complaints

### 3) Owner Workflow

- Register as owner
- Create a property, then add rooms
- Approve or reject bookings from tenants
- View payments and complaints

### 4) Tenant Workflow

- Register as tenant
- Search approved PGs, book rooms, and pay rent
- Raise complaints if needed

---

## 📡 API Reference (FastAPI)

The easiest way to explore the backend is via Swagger UI:

👉 **http://localhost:8000/docs**

Key endpoints:

| Method | Endpoint                | Description                    |
| ------ | ----------------------- | ------------------------------ |
| POST   | /api/auth/register      | Register a new user            |
| POST   | /api/auth/login         | Login + get JWT token          |
| GET    | /api/property           | Get approved PGs               |
| POST   | /api/property           | Create property (owner only)   |
| POST   | /api/property/:id/rooms | Add room to a property         |
| POST   | /api/booking            | Create a booking request       |
| PUT    | /api/booking/:id        | Approve/reject booking (owner) |
| POST   | /api/payment            | Record a payment               |
| POST   | /api/complaint          | Raise a complaint              |
| PUT    | /api/complaint/:id      | Update complaint status        |

---

## 🛠️ Troubleshooting

### “401 Unauthorized” on admin endpoints

- Make sure you log in as **admin@pg.com**
- Clear browser storage (`localStorage.clear()`) and re-login

### “bcrypt password cannot be longer than 72 bytes”

This repo already truncates passwords and pins bcrypt compatibility. If you see this error, reinstall deps:

```bash
cd backend
pip install -r requirements.txt
```

---

## 🌱 What’s Next (Ideas)

- Email notifications (SMTP)
- PDF receipts
- KYC/document uploads
- Payment gateway integration (Razorpay)
- Mobile app (React Native)
- Multi-city marketplace
