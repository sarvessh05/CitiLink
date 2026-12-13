# CitiLink — Transit & Digital Ticketing Platform

CitiLink is a high-throughput transit and digital ticketing platform designed for public bus networks (such as Nashik City Transport). It introduces a **Multi-Bus Route Corridor Travel PIN system** that decouples passenger ticket purchases from specific physical bus units, enabling frictionless boarding on *any* upcoming bus serving the route corridor.

---

## 🏛️ System Architecture Overview

* **Backend**: FastAPI (Python 3.11+), SQLAlchemy 2.0 (Asyncio), PostGIS, Alembic, Pydantic v2.
* **Citizen Mobile App**: Android Kotlin / Jetpack Compose.
* **Conductor Mobile App**: Android Kotlin / Jetpack Compose + Embedded Offline Room SQLite.
* **Admin Dashboard**: React + Vite + Tailwind CSS.

---

## 🚀 Getting Started (Backend)

### Prerequisites
* Python 3.11+
* PostgreSQL 16+ with PostGIS extension enabled

### 1. Environment Setup
Clone the repository and set up a virtual environment:

```bash
cd backend
python -m venv .venv

# On Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

# On Linux/macOS:
source .venv/bin/activate
```

Install backend dependencies:
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and set your PostgreSQL credentials:
```bash
cp .env.example .env
```

### 3. Run Migrations
```bash
alembic upgrade head
```

### 4. Run Development Server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

* **Interactive API Documentation (Swagger)**: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)
* **Alternative API Documentation (ReDoc)**: [http://localhost:8000/api/v1/redoc](http://localhost:8000/api/v1/redoc)
* **Health Check**: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)

### 5. Running Tests
```bash
pytest -v
```

---

## 🗺️ Where is What? (10-Second Quick Guide)

```text
CitiLink/
├── apps/                    <-- EVERYTHING ON A PHYSICAL DEVICE
│   ├── citizen-android/     <-- Passenger's smartphone app (Live tracking, tickets, passes, SOS)
│   └── conductor-etm/       <-- Conductor's handheld ticket machine (Cash, on-bus UPI QR, PIN verification)
├── web/                     <-- EVERYTHING IN A WEB BROWSER
│   └── admin-portal/        <-- Central Depot Web Portal (Fleet radar, bus dispatch, student pass approvals)
├── backend/                 <-- EVERYTHING POWERING SERVERS & DATA
│   ├── alembic/             <-- Database migrations & schema versioning
│   ├── app/
│   │   ├── api/             <-- HTTP REST & WebSocket endpoints (/tickets, /conductor, /passes, /sos)
│   │   ├── core/            <-- App config, database connections, logging
│   │   ├── models/          <-- Database tables (Users, Buses, Routes, Tickets, Passes, SOS)
│   │   ├── schemas/         <-- Input validation & output data shapes (Pydantic)
│   │   └── services/        <-- Core calculation engines (PIN allocator, fare calculator, geofencing)
│   ├── scripts/             <-- Transit seed data (Nashik stops, routes, buses)
│   └── tests/               <-- Automated test suites (Pytest)
├── docker/                  <-- 1-click database & Redis container setups
├── docs/                    <-- Architecture diagrams, jury defense scripts & presentation guides
├── ARCHITECTURE.md          # Complete technical & mathematical specification
├── CITILINK_FINAL.md        # Full product specification
├── README.md                # Fast setup guide for new developers
├── TASK.md                  # Master implementation roadmap
└── v1.md                    # Verified ledger of what is already built & working
```

