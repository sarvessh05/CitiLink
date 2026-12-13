# CitiLink — Master Implementation Roadmap (TASK.md)

> **Platform Architecture**:
> * 📱 **Citizen Mobile App** (`apps/citizen-android`): Native Android smartphone app (Kotlin / Jetpack Compose).
> * 📟 **Conductor Ticketing System / ETM** (`apps/conductor-etm`): Electronic Ticketing Machine (Android POS handheld terminal like Sunmi/Pax with on-screen Dynamic UPI QR, cash ticketing, and big-keypad PIN verification).
> * 🖥️ **Admin Depot & Municipal Portal** (`web/admin-portal`): Central Web Dashboard (React + TypeScript + Vite + Tailwind CSS).
> * ⚙️ **Backend Transit Processing Engine** (`backend`): FastAPI (AsyncIO), PostgreSQL 16 + PostGIS, Redis.

---

## 🗺️ Where is What? (10-Second Non-Tech Guide)

```text
CitiLink/
├── apps/                    <-- EVERYTHING ON A PHYSICAL DEVICE
│   ├── citizen-android/     <-- Passenger's smartphone app (Live tracking, tickets, passes, SOS)
│   └── conductor-etm/       <-- Conductor's handheld ticket machine (Cash, on-bus UPI QR, PIN verification)
├── web/                     <-- EVERYTHING IN A WEB BROWSER
│   └── admin-portal/        <-- Central Depot Web Portal (Fleet radar, bus dispatch, student pass approvals)
├── backend/                 <-- EVERYTHING POWERING SERVERS & DATA
│   ├── app/
│   │   ├── api/             <-- HTTP REST & WebSocket endpoints
│   │   ├── core/            <-- App config, database connections, logging
│   │   ├── models/          <-- Database tables (Users, Buses, Routes, Tickets, Passes, SOS)
│   │   ├── schemas/         <-- Input validation & output data formats
│   │   └── services/        <-- Core calculation engines (PIN allocator, fare calculator, geofencing)
│   ├── scripts/             <-- Transit seed data (Nashik stops, routes, buses)
│   └── tests/               <-- Automated test suites
├── docker/                  <-- 1-click database & Redis container setups
├── docs/                    <-- Visual architecture diagrams, jury defense scripts & presentation guides
├── ARCHITECTURE.md          # Complete technical & mathematical specification
├── CITILINK_FINAL.md        # Full product specification
├── README.md                # Fast setup guide for new developers
├── TASK.md                  # Master implementation roadmap (You are here)
└── v1.md                    # Verified ledger of what is already built & working
```

---

## 📌 Roadmap Overview & Current Progress

```text
[Phase 1] Architecture, DB & Models (100% DONE) ──► [Phase 2] Auth & RBAC (100% DONE) ──► [Phase 3] Route PIN Engine (100% DONE)
                                                                                                  │
[Phase 6] Conductor ETM System ◄── [Phase 5] Digital Passes & KYC ◄── [Phase 4] Ticketing & UPI (100% DONE)
         │
         ▼
[Phase 7] GPS Telemetry & Occupancy (100% DONE) ──► [Phase 8] Realtime & SOS (100% DONE) ──► [Phase 9] Citizen App (100% DONE)
                                                                                                  │
[Phase 11] Production & Chaos (100% DONE) ◄────────────────────── [Phase 10] Admin Web Portal (100% DONE)
```

---

## 🗄️ Phase 1: Database Architecture, Domain Models & Migrations (PostgreSQL + PostGIS)

*Prerequisite: Run local PostgreSQL 16 with PostGIS extension.*

- [x] **Task 1.0: Crystal-Clear Workspace Architecture & Directory Hygiene**
  - [x] Enforce standard self-explanatory top-level directory layout (`apps/`, `web/`, `backend/`, `docs/`, `docker/`).
  - [x] Add the "Where is What?" 10-second plain-English navigation guide to `TASK.md` and `README.md`.
  - [x] Establish predictable naming conventions across mobile, web, and backend (e.g. `HomeScreen.kt`, `user.py`, `transit.py`, `pass_and_sos.py`).

- [x] **Task 1.1: Docker Compose Local Infrastructure**
  - [x] Create `docker-compose.yml` defining:
    - PostgreSQL 16 with `postgis/postgis:16-3.4` image, mapped to port `5432`.
    - Redis 7 (`redis:7-alpine`) mapped to port `6379` for caching and pub/sub.
  - [x] Add database healthcheck, init SQL script (`docker/init-db.sql`), and volume persistence (`postgres_data`).
  - [x] Acceptance: `docker compose up -d` brings up healthy PostgreSQL with PostGIS enabled.

- [x] **Task 1.2: SQLAlchemy 2.0 Async Domain Models**
  - [x] Implement `app/models/user.py`:
    - `User`: `id` (UUID), `phone_number` (unique), `full_name`, `role` (`CITIZEN`, `CONDUCTOR`, `ADMIN`), `is_senior_citizen`, `senior_kyc_verified`, timestamps.
    - `ConductorProfile`: `id`, `user_id` (FK), `employee_id` (unique), `depot_name`, `secure_pin_hash`, `is_active`.
  - [x] Implement `app/models/transit.py`:
    - `Stop`: `id`, `name`, `code` (e.g. `CBS_03`), `coordinates` (PostGIS `Geometry(Point, 4326)`), `terminal_name`, `stand_label`.
    - `Route`: `id`, `route_number` (e.g. `Route 12`), `name`, `corridor_code`, `direction`, `polyline`, `base_fare`, `fare_per_km`.
    - `RouteStop`: `id`, `route_id`, `stop_id`, `sequence_order`, `distance_from_origin_km`, `stage_fare_inr`.
    - `Bus`: `id`, `registration_number`, `fleet_number`, `seated_capacity`, `standing_capacity`, `total_capacity`, `is_electric`, `gps_imei`.
    - `TripRun`: `id`, `route_id`, `bus_id`, `conductor_id`, `direction`, `status`, `current_stop_sequence`, `current_occupancy`.
  - [x] Implement `app/models/ticketing.py`:
    - `Ticket`: `id`, `ticket_number`, `user_id`, `route_id`, `from_stop_id`, `to_stop_id`, `from_stop_sequence`, `to_stop_sequence`, `passenger_count`, `fare_amount`, `ticket_status`, `allocated_pin` (`142` or `42`), `is_senior_pool`, `bound_trip_run_id`, `payment_id`, `valid_until`.
    - `PinAllocation`: `id`, `route_id`, `ticket_id`, `pin`, `pool_type`, `status`, `is_active`, `expires_at`.
    - `BoardingEvent`: `id`, `client_event_id` (UUID for idempotent offline sync), `trip_run_id`, `ticket_id`, `stop_id`, `validation_method`, `passenger_count`, `device_timestamp`.
    - `BusGpsLog`: `id` (bigint), `bus_id`, `trip_run_id`, `location` (PostGIS Point), `speed_kmh`, `heading_deg`, `recorded_at`.
  - [x] Implement Pass, SOS & Favorites Models (`app/models/pass_and_sos.py`):
    - `TransitPass`: `id`, `user_id`, `pass_number`, `pass_type` (`STUDENT_CONCESSION`, `MONTHLY_COMMUTER`), `status` (`PENDING`, `APPROVED`, `ACTIVE`, `EXPIRED`, `REJECTED`), `valid_from`, `valid_until`, `price_paid`, `document_urls` (JSON array: college ID, bonafide), `rejection_reason`.
    - `EmergencySosAlert`: `id`, `user_id`, `trip_run_id`, `bus_id`, `latitude`, `longitude`, `status` (`TRIGGERED`, `ACKNOWLEDGED`, `RESOLVED`), `created_at`, `resolved_at`.
    - `FavoriteRoute`: `id`, `user_id`, `name` (e.g. "Home ➔ College"), `from_stop_id`, `to_stop_id`, `route_id`.

- [x] **Task 1.3: Alembic Database Migration Pipeline**
  - [x] Configure `alembic/env.py` to import all SQLAlchemy models with GeoAlchemy2 PostGIS geometry reflection.
  - [x] Generate baseline migration: `001_initial_schema.py` in `alembic/versions/`.
  - [x] Add spatial indexes: GIST index on `stops.coordinates` and `bus_gps_logs.location`.
  - [x] Add compound indexes: `pin_allocations (route_id, pin, is_active)` for fast collision checks.
  - [x] Verified migration chain: `alembic history` passes with `<base> -> 001_initial_schema (head)`.

- [x] **Task 1.4: Nashik Transit Network Seeder Script**
  - [x] Create `scripts/seed_nashik.py`:
    - Seed Route 12 stops (CBS, Ashok Stambh, Ravivar Karanja, Panchavati Karanja, Nimani).
    - Seed Spiritual Corridor: Route 166 (CBS ➔ Trimbakeshwar Jyotirlinga).
    - Seed Intermodal Corridor: Route 201 (CBS ➔ Dwarka Circle ➔ Nashik Road Railway Station).
    - Seed RouteStops with stage fare matrices.
    - Seed 6 electric and diesel buses (`Bus #101` to `Bus #106`).
    - Seed test conductor profile (`EMP-1204`, PIN `7788`) and passenger profiles.
    - Seed sample active travel PINs (`142` standard and `42` senior) and student monthly pass.
  - [x] Acceptance: Database seeder created, validated against GPS bounding box, and tests passing.

- [x] **Task 1.5: Database Model Unit & Integration Tests**
  - [x] Implement `tests/test_models.py` and `tests/test_seed.py` verifying model instantiation, calculated properties (`bus.total_capacity`), enums, seed bounding boxes, and bcrypt hashing (**8/8 tests passing**).

---

## 🔐 Phase 2: Authentication, User Profiles & Role-Based Access Control (RBAC) (100% DONE)

- [x] **Task 2.1: Citizen Phone OTP Authentication**
  - [x] Implement `app/services/auth_service.py`:
    - `request_otp(phone: str)`: Generates 6-digit cryptographic OTP, caches in Redis with 5-minute TTL (with memory fallback).
    - `verify_otp(phone: str, otp: str)`: Validates OTP, creates citizen `User` if new, returns JWT tokens.
  - [x] Endpoints:
    - `POST /api/v1/auth/citizen/otp/request`
    - `POST /api/v1/auth/citizen/otp/verify`

- [x] **Task 2.2: Conductor ETM Authentication**
  - [x] Implement `verify_conductor_credentials(employee_id: str, pin: str)`:
    - Validates against `ConductorProfile` and bcrypt hashed PIN for ETM login.
  - [x] Endpoint:
    - `POST /api/v1/auth/conductor/login`

- [x] **Task 2.3: Admin Web Login & RBAC Middleware**
  - [x] Implement `POST /api/v1/auth/admin/login` for municipal depot administrators.
  - [x] Implement FastAPI security dependencies:
    - `require_role(allowed_roles: List[UserRole])` enforcing permissions for `CITIZEN`, `CONDUCTOR`, and `ADMIN`.

- [x] **Task 2.4: User Profile & Senior Citizen KYC**
  - [x] Endpoint: `GET /api/v1/users/me` returning profile, active passes, and active travel PINs.
  - [x] Endpoint: `POST /api/v1/users/kyc-senior` to verify Aadhaar/DOB (simulation) and flip `senior_kyc_verified = True`.

- [x] **Task 2.5: Security & Token Validation Test Suite**
  - [x] Implement `tests/test_auth.py` verifying OTP generation, valid/invalid verification, role restrictions, and token expiration (**10/10 tests passing, 18/18 total test suite passing**).

---

## 🎯 Phase 3: Route-Corridor Multi-Bus PIN Engine (Core IP) (100% DONE)

*The core breakthrough: Decoupling ticket booking from a single physical vehicle to the entire route corridor.*

- [x] **Task 3.1: Dual PIN Pool Manager**
  - [x] Implement `app/services/pin_allocator.py`:
    - Standard Pool: Integers `100` to `999` (900 unique codes).
    - Senior Pool: Integers `10` to `99` (90 unique codes).
  - [x] Preserve leading zeros strictly via string formatting (`f"{pin:02d}"` or `f"{pin:03d}"`).

- [x] **Task 3.2: High-Concurrency Corridor PIN Allocator**
  - [x] Implement `allocate_corridor_pin(db: AsyncSession, route_id: UUID, is_senior: bool, ticket_id: UUID, validity_minutes: int = 90) -> str`:
    - Uses route-scoped async locking and PostgreSQL partial unique index (`uq_active_route_pin`) for atomic, collision-free allocations.
    - Inserts allocation record and returns allocated PIN string.

- [x] **Task 3.3: Route-Corridor Scope & Collision Safeguards**
  - [x] Enforce database invariant: At any given moment $T$, a PIN $P$ can belong to **at most one** unboarded ticket on `route_id`.
  - [x] Ensure that different routes (e.g. Route 12 and Route 166) can safely allocate the same PIN (`142`) concurrently without conflict.

- [x] **Task 3.4: PIN Deallocation & Pool Recycling**
  - [x] Implement `release_pin(db, ticket_id)` & `release_pin_by_code(db, route_id, pin)`:
    - Frees PIN back to corridor pool upon ticket `BOARDED`, `COMPLETED`, `CANCELLED`, or `NO_SHOW`.
    - Implemented background `expire_stale_pins(db, route_id)` to automatically reclaim unboarded expired allocations.

- [x] **Task 3.5: Concurrent PIN Stress Test Suite**
  - [x] Implement `tests/test_pin_allocator.py`:
    - Spawned 200 concurrent async allocation requests on Route 12 corridor.
    - Verified zero collisions, zero duplicates, exactly 200 unique PINs, and correct string lengths (**10/10 tests passing, 28/28 total test suite passing**).

---

## 💳 Phase 4: Digital Ticketing, Fare Engine & On-Bus Dynamic UPI QR System

*Handling both pre-booked citizen tickets and on-bus walk-in payments ("Bhaiya, Google Pay chalega kya?").*

- [x] **Task 4.1: Fare Calculation Engine**
  - [x] Implement `app/services/fare_service.py`:
    - Calculates stage fare between `from_stop_sequence` and `to_stop_sequence`.
    - Multiplier: `fare = stage_rate * passenger_count`.
    - Senior concession: 50% discount if `senior_kyc_verified = True`.

- [x] **Task 4.2: Citizen Ticket Reservation Endpoint**
  - [x] Implement `POST /api/v1/tickets/book`:
    - Request: `route_id`, `from_stop_id`, `to_stop_id`, `passenger_count`, `is_senior_citizen`.
    - Reserves corridor PIN (`100–999` or Senior `10–99`), creates `Ticket` in state `BOOKED`.
    - Returns `ticket_id`, `fare_amount`, `validity_minutes`, and Razorpay order ID.

- [x] **Task 4.3: Citizen Online Payment Verification**
  - [x] Implement `POST /api/v1/tickets/verify-payment`:
    - Verifies Razorpay/UPI signature, transitions ticket to `PAID`, activates 90-minute validity window.

- [x] **Task 4.4: Conductor ETM On-Bus Dynamic UPI QR Generator**
  - [x] Implement `POST /api/v1/conductor/upi-qr/generate`:
    - Input: `trip_run_id`, `from_stop_id`, `to_stop_id`, `passenger_count`, `fare_amount`.
    - Generates dynamic UPI Intent string (`upi://pay?pa=citilink@upi&pn=CitiLink+Nashik&am=15.00&tr=TXN_...`) for the exact ticket fare.
    - Displays on conductor's ETM screen for passenger to scan with GPay/PhonePe/Paytm.
  - [x] Webhook / Polling Endpoint: `GET /api/v1/conductor/upi-qr/{txn_id}/status` returning instant `PAID` confirmation, triggering soundbox chime and printing physical slip.
  - [x] Confirm payment endpoint: `POST /api/v1/conductor/upi-qr/{txn_id}/confirm` issuing instant `BOARDED` ticket and incrementing bus occupancy.

- [x] **Task 4.5: Dynamic QR Code Payload & Anti-Screenshot Hash**
  - [x] Implement signed JWT/HMAC payload for backup QR verification on the citizen's phone (`app/services/qr_service.py`).
  - [x] Generates 16-character dynamic visual anti-screenshot badge hash.

- [x] **Task 4.6: Active Ticket Details & Travel History Endpoints**
  - [x] Endpoint: `GET /api/v1/tickets/active` returning passenger's active travel PIN cards with live validity timers and auto-recycling stale PINs.
  - [x] Endpoint: `GET /api/v1/tickets/history` returning past completed trip receipts with pagination.
  - [x] Endpoint: `GET /api/v1/tickets/{ticket_id}` returning single ticket detail with ownership isolation.
  - [x] Comprehensive test suite in `tests/test_ticketing.py` (**10/10 tests passing, 38/38 total test suite passing**).

---

## 🎓 Phase 5: Digital Monthly Pass & Student Bonafide Concession Subsystem

*Eliminating the 2-hour queue at the central bus depot by bringing student verification and monthly passes 100% online.*

- [x] **Task 5.1: Pass Application Submission API**
  - [x] Endpoint: `POST /api/v1/passes/apply`:
    - Multipart form upload:
      - `pass_type`: `STUDENT_CONCESSION` or `MONTHLY_COMMUTER`.
      - `institution_name`: e.g. "K.T.H.M. College, Nashik".
      - `student_id_card`: Image file (JPEG/PNG).
      - `bonafide_certificate`: Document file (PDF/Image).
    - Creates `TransitPass` with status `PENDING`.
  - [x] Endpoint: `GET /api/v1/passes/my` returning citizen's active & historical passes with live rotating anti-fraud color ring.
  - [x] Endpoint: `GET /api/v1/passes/{pass_id}` returning single pass with live security badge.

- [x] **Task 5.2: Secure Document Upload & Storage Service**
  - [x] Implement `app/services/document_service.py`:
    - Validates file MIME types (JPEG, PNG, WEBP, PDF), enforces 5MB size limits, stores securely in `media/passes/`, and returns secure access URLs.

- [x] **Task 5.3: Admin Pass Review & Approval Queue API**
  - [x] Endpoint: `GET /api/v1/admin/passes/pending`:
    - Returns list of pending student applications with uploaded documents.
  - [x] Endpoint: `POST /api/v1/admin/passes/{pass_id}/review`:
    - Actions: `APPROVE` (sets validity dates and subsidized fee configured by admin) or `REJECT` (requires rejection reason e.g. "Illegible bonafide certificate").

- [x] **Task 5.4: Pass Payment & Anti-Fraud Digital Pass Generation**
  - [x] Endpoint: `POST /api/v1/passes/{pass_id}/activate`:
    - Verifies student pass payment, activates pass.
  - [x] Generates anti-fraud digital pass (`app/services/pass_service.py`):
    - Rotating dynamic security color ring synced with 5-minute server epochs.
    - Encrypted offline-verifiable HMAC-SHA256 QR code.

- [x] **Task 5.5: Conductor ETM Pass Verification API**
  - [x] Endpoint: `POST /api/v1/conductor/passes/verify`:
    - Conductor scans student's digital pass QR or enters pass number manually; terminal instantly returns valid student status, photo, institution name, and expiry date.
  - [x] Comprehensive test suite in `tests/test_passes.py` (**7/7 tests passing, 45/45 total test suite passing**).

---

## 📟 Phase 6: Conductor ETM Ticket Machine System (`apps/conductor-etm`) (100% DONE)

*A dedicated application built for handheld Electronic Ticketing Machines (Android POS terminals like Sunmi V2 / Pax).*

- [x] **Task 6.1: Conductor ETM Project Scaffold**
  - [x] Initialize Android Kotlin project in `apps/conductor-etm/`:
    - Optimized for 5-inch vertical handheld POS touchscreens with high-contrast sunlight-readable OLED dark theme tokens.
    - Configure Room SQLite (`manifest_tickets`, `local_boarding_events`, `active_trip`) for sub-50ms offline verification and Android WorkManager for background sync.
    - Verified Gradle 9.6.0 build compiles cleanly with **0 errors**.

- [x] **Task 6.2: Conductor Authentication & Trip Setup UI**
  - [x] Build high-speed Login screen (`LoginScreen.kt`): Conductor ID (`EMP-1204`) + 4-digit PIN (`7788`) with instant validation and demo presets.
  - [x] Build Trip Setup screen (`TripSetupScreen.kt`):
    - Select Bus (e.g. `Bus #101 • MH-15-GV-0101 • Electric`).
    - Select Route (e.g. `Route 12: CBS ➔ Panchavati ➔ Nimani`) and Direction (`UP`/`DOWN`).
    - Tap `[START TRIP]` $\rightarrow$ Calls `POST /api/v1/conductor/trips/start` and downloads Route 12 manifest into local Room DB.

- [x] **Task 6.3: High-Speed 3x4 Numeric Keypad for PIN Validation**
  - [x] Big-button touch keypad (`EtmKeypad.kt`) with haptic feedback and tactile layout.
  - [x] Sub-50ms local Room lookup:
    - 2-digit input auto-checks Senior Citizen pool (`10`–`99`).
    - 3-digit input auto-checks Standard Citizen pool (`100`–`999`).
  - [x] Displays confirmation card (`BoardingConfirmationCard.kt`): Passenger Name, Group Count, Origin ➔ Dest, Fare Paid.
  - [x] Tap `[CONFIRM BOARD]` $\rightarrow$ Atomically binds ticket to this bus, increments occupancy counter, and queues local event.

- [x] **Task 6.4: On-Bus Dynamic UPI QR Screen & Cash Boarding**
  - [x] Quick Destination Grid (`CashBoardingSheet.kt`): Tap destination stop (e.g. `Ravivar Karanja`) + passenger count stepper (`1`, `2`, `3+`) + Senior 60+ discount toggle.
  - [x] Dual Action Buttons:
    - `[CASH ₹15]`: Issues physical ticket, records cash sale, increments occupancy, and queues local event.
    - `[UPI QR ₹15]`: Renders large dynamic UPI QR on the ETM screen $\rightarrow$ Polls payment completion $\rightarrow$ Sounds Marathi confirmation soundbox chime (`"CitiLink वर ₹15.00 प्राप्त झाले"`) $\rightarrow$ Increments occupancy.

- [x] **Task 6.5: Camera QR Scanner for Tickets & Student Passes**
  - [x] Pass Verifier Screen supporting camera QR scan and alphanumeric pass number fallback (`CP-2026-STU-8821`), validating student status, institution name, and remaining days.

- [x] **Task 6.6: Offline-First Manifest Sync & Idempotent Event Queue**
  - [x] Implement `OfflineSyncWorker` via Android WorkManager:
    - Queues local boarding and cash events with UUID `client_event_id`.
    - Detects network reconnect and flushes queue to `POST /api/v1/conductor/sync`.
    - Re-downloads updated route manifest seamlessly with idempotent server deduplication.
  - [x] Backend ETM test suite in `backend/tests/test_conductor_etm.py` (**6/6 tests passing, 51/51 total test suite passing**).

---

## 🛰️ Phase 7: Real-Time GPS Telemetry, Geofencing & Sensorless Occupancy (100% DONE)

*Deriving transit intelligence without expensive automated passenger counting cameras.*

- [x] **Task 7.1: High-Frequency GPS Ingestion API**
  - [x] Endpoint: `POST /api/v1/gps/telemetry`:
    - Input: `bus_id`, `trip_run_id`, `latitude`, `longitude`, `speed_kmh`, `heading_deg`, `timestamp`.
    - Records entry in `bus_gps_logs` (dual-engine PostGIS + SQLite BigInteger autoincrement compatibility).
  - [x] Endpoint: `GET /api/v1/gps/corridor/{route_id}/buses`:
    - Returns real-time fleet radar of all active corridor buses, including coordinates, speed, heading, sequence, and crowd tiers.

- [x] **Task 7.2: PostGIS Spatial Geofencing Worker**
  - [x] Implement spatial stop matching with 35m radius (`app/services/geofence_service.py`):
    - Computes distance between bus coordinates and route stops using Haversine algorithm and PostGIS `ST_DWithin` geometries.
  - [x] Automatically advances `TripRun.current_stop_sequence` when bus enters a new stop geofence.
  - [x] Emits spatial events: `ENTERED_STOP`, `DEPARTED_STOP`, `IN_TRANSIT`, and `TERMINATED`.

- [x] **Task 7.3: Sensorless Segment Occupancy Calculator**
  - [x] Implement `app/services/occupancy_service.py`:
    - Computes active onboard headcount on segment $S_k \rightarrow S_{k+1}$:
      $$\text{Occupancy} = \sum \text{Boarded Digital} + \sum \text{On-Bus UPI} + \sum \text{Cash}$$
    - Classifies availability: 🟢 Good ($\le 60\%$), 🟡 Limited ($60\text{--}90\%$), 🔴 Crowded ($> 90\%$).
    - Diagnostic endpoint: `GET /api/v1/gps/trip/{trip_run_id}/occupancy`.

- [x] **Task 7.4: Automated Destination Alighting Worker**
  - [x] Implement `app/services/alighting_service.py`:
    - When `TripRun.current_stop_sequence` passes a ticket's `to_stop_sequence`:
      - Automatically transitions ticket to `COMPLETED` and sets `completed_at`.
      - Decrements bus occupancy, releases seat count, and auto-completes trips reaching route terminus.

- [x] **Task 7.5: Background No-Show Automation Daemon**
  - [x] Implement `app/services/noshow_service.py`:
    - Identifies `PAID` tickets where all corridor buses have passed origin by $+2$ buffer stops or 90-minute reservation window expired.
    - Transitions ticket to `NO_SHOW` and safely recycles the corridor PIN back into the pool.
    - REST trigger: `POST /api/v1/gps/no-show/scan`.
  - [x] Comprehensive test suite in `tests/test_gps_and_occupancy.py` (**11/11 tests passing, 62/62 total test suite passing**).

---

## ⚡ Phase 8: Real-Time Telemetry Streaming & Emergency SOS Dispatch (100% DONE)

- [x] **Task 8.1: Redis PubSub Event Bus**
  - [x] Implement Redis-backed Pub/Sub channel architecture (`app/services/pubsub_service.py`):
    - Channels: `route:{route_id}:telemetry`, `sos:alerts`, and `trip:{trip_run_id}:occupancy`.
    - Resilient dual-engine architecture: Publishes to Redis cluster when active, with automatic thread-safe async in-memory queue fallback for sub-millisecond local dispatch and offline environments.

- [x] **Task 8.2: Live Route Corridor Bus WebSocket**
  - [x] Endpoint: `WS /api/v1/routes/{route_id}/stream`:
    - Sends initial fleet snapshot frame upon connection (`active_buses_count`, bus positions, speed, heading, crowd tiers).
    - Subscribes to live PubSub channel to push real-time `BUS_UPDATE` events as GPS fixes arrive.
    - Emits 3-second heartbeat ticks to keep client connections active.
  - [x] Complementary REST endpoints: `GET /api/v1/routes` and `GET /api/v1/routes/{route_id}` returning complete stop sequences with stage fares.

- [x] **Task 8.3: Emergency SOS Distress API & Dispatch**
  - [x] Endpoint: `POST /api/v1/sos/trigger`:
    - Input: `latitude`, `longitude`, `user_id`, `trip_run_id`, `bus_id`, `notes`.
    - Automatically resolves bus registration, fleet number, and route name from active trip runs.
    - Creates `EmergencySosAlert` in state `TRIGGERED`.
    - Broadcasts high-priority alert immediately across Redis PubSub and WebSocket subscribers.
  - [x] Endpoint: `GET /api/v1/sos/active`:
    - Returns all active (`TRIGGERED` or `ACKNOWLEDGED`) alerts for the central Depot Console.
  - [x] Lifecycle endpoints:
    - `POST /api/v1/sos/{alert_id}/acknowledge`: Conductor or dispatcher acknowledges distress beacon.
    - `POST /api/v1/sos/{alert_id}/resolve`: Admin or transit police marks alert resolved with action notes.
  - [x] Endpoint: `WS /api/v1/sos/stream`:
    - Real-time WebSocket stream delivering instant distress alerts directly to Depot Admin Console and conductor ETM screens without polling.
  - [x] Comprehensive test suite in `tests/test_sos_and_streaming.py` (**9/9 tests passing, 71/71 total test suite passing**).

---

## 📱 Phase 9: Citizen Android Mobile App — Features & Backend Integration (`apps/citizen-android`)

*Wiring the existing high-polish Jetpack Compose UI to live backend APIs, backwards router, fast favorites, anti-fraud passes, SOS dispatch, and offline SQLite caching.*

- [x] **Task 9.1: Live API Mode Activation**
  - [x] Switched `isLiveApiMode = true` by default in [`CitiLinkRepository.kt`](file:///c:/Users/Lenovo/Documents/VSCode/CitiLink/apps/citizen-android/app/src/main/java/com/citilink/citizen/data/CitiLinkRepository.kt).
  - [x] Configurable dynamic server LAN IP / emulator base URL (`http://10.0.2.2:8000/` or `http://192.168.x.x:8000/`) in [`ApiClient.kt`](file:///c:/Users/Lenovo/Documents/VSCode/CitiLink/apps/citizen-android/app/src/main/java/com/citilink/citizen/data/remote/ApiClient.kt) with live ping verification.
  - [x] Resilient offline fallback: seamlessly handles server timeouts/offline state without crashing.

- [x] **Task 9.2: HubConnect — Train / Flight Least-Time Router**
  - [x] Upgraded [`HubConnectScreen.kt`](file:///c:/Users/Lenovo/Documents/VSCode/CitiLink/apps/citizen-android/app/src/main/java/com/citilink/citizen/ui/screens/HubConnectScreen.kt):
    - Input: Intermodal Hub (Nashik Road Station / Ozar Airport) + scheduled departure time (e.g. Panchavati Exp, Vande Bharat, Tapovan Exp, Godavari Exp, flights).
    - Backwards routing solver: Computes required departure time using buffer cushion and transit time.
    - Route comparisons: **Direct Bus** (Route 201, ₹15) vs **1-Transfer Route** (Feeder Route 104 ➔ CBS Bay 1 Transfer ➔ Route 201, ₹25).
    - Dwarka Circle delay cushion (+12 min) automatically factored into schedule.
    - 1-tap `[BOOK CORRIDOR TRAVEL PIN]` button: directly reserves and opens the allocated active PIN.

- [x] **Task 9.3: Everyday & Favorite Commutes (1-Tap Fast Booking)**
  - [x] Added "My Everyday Commutes" section on Home Screen:
    - User quick-picks "College Commute (KTHM, ₹10)", "Workplace Commute (Ambad MIDC, ₹25)", or "Train Shuttle (Nashik Road Stn, ₹15)".
    - 1-tap fast booking: Immediately reserves corridor PIN without picking stops, transitioning directly to active travel PIN.

- [x] **Task 9.4: Nashik Spiritual Hotpicks**
  - [x] Added dedicated high-frequency pilgrimage corridor cards on Home Screen:
    - **Trimbakeshwar Jyotirlinga Express** (Route 166, ₹35, "Every 10 min" live frequency badge, 1-tap booking).
    - **Panchavati Heritage & Ramkund Loop** (Route 12, ₹10, "Continuous Loop" badge, 1-tap booking).

- [x] **Task 9.5: Digital Student Pass & Bonafide Upload Flow**
  - [x] Built dedicated [`StudentPassScreen.kt`](file:///c:/Users/Lenovo/Documents/VSCode/CitiLink/apps/citizen-android/app/src/main/java/com/citilink/citizen/ui/screens/StudentPassScreen.kt):
    - Input student and college / university name (e.g. K.T.H.M. College, BYK College).
    - Photo upload simulators for Student ID card and Bonafide Certificate / Fee receipt with checkmarks.
    - Application review state card: `Under Review by Depot Admin` with simulated approval trigger.
    - Anti-Fraud Digital Student Pass:
      - 5-minute dynamic rotating security color ring animated with Compose infinite transition.
      - Offline HMAC-verifiable QR code modal for conductor terminal scanning.
      - 50% concession badge, student details, and validity countdown.

- [x] **Task 9.6: In-Transit Emergency SOS Button**
  - [x] Added Emergency SOS actions in Top Navigation Bar and Active PIN card:
    - One tap triggers `POST /api/v1/sos/trigger` with live GPS coordinates (`19.9975, 73.7898`) and bus context.
    - Active distress alert banner with alert reference code.
    - Direct phone dialers for Transit Police (`112`) and Takkar Bazaar Depot Central Control (`0253-2309308`).
    - Resolve / safe state reset option.

- [x] **Task 9.7: Local Room/SQLite Ticket & Pass Storage**
  - [x] Implemented native SQLite cache [`CitizenLocalStore.kt`](file:///c:/Users/Lenovo/Documents/VSCode/CitiLink/apps/citizen-android/app/src/main/java/com/citilink/citizen/data/local/CitizenLocalStore.kt) (`citilink_citizen.db`):
    - Caches active travel PINs, student monthly concession passes, and favorite commutes for instant offline viewing.
  - [x] Verified compilation: `./gradlew.bat compileDebugKotlin` in `apps/citizen-android` passes with **0 errors**.

---

## 🖥️ Phase 10: Depot Admin Municipal Web Portal (`web/admin-portal`)

*Central control dashboard for depot managers and municipal transit authorities.*

- [x] **Task 10.1: Project Setup & Dashboard Scaffold**
  - [x] Initialized modern React 18 + Vite 5 + TypeScript application in `web/admin-portal/`.
  - [x] Configured Tailwind CSS with municipal OCC design system tokens, Material Symbols Outlined, Google Fonts (Plus Jakarta Sans & Inter), and React Router v6.
  - [x] Verified compilation: `npm run build` succeeds in 1.25s producing optimized production bundle.

- [x] **Task 10.2: Admin Authentication & Layout Shell**
  - [x] Built Admin Login view (`LoginView.tsx`) with credentials auto-fill and direct `POST /api/v1/auth/admin/login` connection + offline demo fallback.
  - [x] Built OCC Navigation Sidebar (`Sidebar.tsx`) with 4 operational sections:
    - Operations: Live Fleet Radar, Route Dispatch & Injector, Fleet & Bus Inventory.
    - Verification & Safety: Pass Verification Queue (live queue counter `14`), Emergency SOS Console (pulsing red beacon).
    - Financials & Analytics: ETM & UPI Reconciliation, Passenger Flow Heatmap.
    - System Configuration: Geofences & Stage Fares, Depot Settings & APIs.
  - [x] Built Top OCC Header (`Header.tsx`) with live system time, sync health, emergency beacon indicator, and chief controller profile.

- [x] **Task 10.3: Live Fleet Radar & Critical SOS Dispatch Console (`LiveFleetRadarView.tsx`)**
  - [x] Interactive Nashik Vector GIS radar underlay: Godavari riverbed arc, arterials (Trimbak Rd, Nashik Rd, Satpur MIDC), and terminal waypoints (CBS Central Hub, Panchavati, Dwarka Circle bottleneck, Ashok Stambh, Trimbak Naka).
  - [x] Live moving bus pins with color-coded occupancy tiers: Bus 101 (Low-load green), Bus 205 (Moderate yellow), Bus 118 (Crush red), and Bus 104 (SOS Emergency Beacon with audio-visual pulse).
  - [x] Real-time Bus Dossier / Telemetry Inspector: Speed, SOC battery/fuel %, GPS latency (1.2s), headway, segmented load factor bar (seated vs standing), crew dossier (phone call action), and waypoint timeline.
  - [x] Critical Emergency SOS Incident Modal (`#sos-modal-root`) with 4 rapid intervention actions:
    - Dispatch Transit Police 112 (instant GPS forward to PCR-04).
    - Remote Cockpit Engine Interlock via CAN-bus relay.
    - Push High-Priority 90dB Alarm Chime to Conductor ETM.
    - Resolve / Mark Safe with audit trail logging.

- [x] **Task 10.4: Bus Fleet Management (`FleetAssetInventoryView.tsx`)**
  - [x] Municipal asset registry: Electric AC vs CNG standard powertrains, seating/standing capacities, GPS telemetry IMEI tracking, and SOC/fuel gauges.
  - [x] Operational status control: Active Service, Depot Standby Reserve, Maintenance.
  - [x] Modal form to register new buses into the municipal transit fleet.

- [x] **Task 10.5: Route & Dynamic Dispatch Management (`RouteDispatchOptimizerView.tsx`)**
  - [x] Route master pills: Route 12 (CBS ↔ Panchavati), Route 14 (CBS ↔ Ambad MIDC), Route 166 (Trimbakeshwar Jyotirlinga Exp).
  - [x] Stop sequence editor with interactive GPS geofence radius range sliders (15m to 100m) for every stop in the corridor.
  - [x] Stage Fare Matrix preview with graduated distance slabs.
  - [x] Shravan Surge Alert Card (+340% queue density at Bay 4).
  - [x] Surge Injection Simulator: Dispatches reserve Bus 105 CNG / 108 EV into Route 166, compressing headway from 22.0 min to 7.5 min (-65.9%) and clearing pilgrim queues.
  - [x] Corridor Headway Distribution & Anti-Bunching Radar: Visual road line spacing graphic, bunching alerts for overlapped buses, and 1-tap 90s buffer hold transmitter.

- [x] **Task 10.6: Student Pass Verification Queue (`StudentPassQueueView.tsx`)**
  - [x] Top KPI ticker: In-Queue (14), Approved Today (148), Flagged (6), AI OCR Match Rate (98.4%).
  - [x] Applicant queue list with search by PRN/Name and priority/status filtering.
  - [x] Side-by-side dual document inspection viewer:
    - Doc 1: College Bonafide Certificate with animated "Official Seal Valid" AI callout.
    - Doc 2: Student ID Card with interactive Front/Back side toggle, student photo, and PRN details.
    - Interactive zoom controls (Zoom In, Zoom Out, Reset).
  - [x] Verification Decision & Fare Configuration Toolbar: Date range pickers, subsidized monthly fee (₹350), corridor assignment.
  - [x] 1-Click Approve Pass Modal (issues digital HMAC QR PIN with SMS/WhatsApp notification).
  - [x] Rejection Modal with municipal non-compliance categorization and clerk guidance notes.

- [x] **Task 10.7: Dedicated Emergency SOS Console (`EmergencySosConsoleView.tsx`)**
  - [x] Full-screen emergency distress hub displaying active beacons, coordinates, passenger info, and quick actions.
  - [x] Real-time syncing with `/api/v1/sos/active` and simulated WebSocket live feeds.

- [x] **Task 10.8: Revenue & Transit Analytics Dashboard (`RevenueReconciliationView.tsx`)**
  - [x] 4 Fiscal Metrics Tiles: Total Day Collection (₹4,82,450, +12.4%), Total Boardings (24,120), Avg EPKM (₹46.80), Digital Penetration (73.4%).
  - [x] Three-Way Channel Reconciliation Cards: Citizen App Online UPI (₹2,18,400, 45.3%), Conductor ETM Dynamic QR (₹1,35,250, 28.0%), Cash Sales (₹1,28,800, 26.7%).
  - [x] Interactive SVG Donut chart visualization of payment channel splits.
  - [x] Corridor Load Curve & Hourly Yield Bottlenecks with morning and evening peak window markers.
  - [x] End-of-Shift Conductor ETM Audit Table with live search filter, vault turn-in status tracking, and 1-click vault reconciliation action.

---

## 🚢 Phase 11: Production Deployment, CI/CD & Chaos Testing (100% DONE)

- [x] **Task 11.1: Multi-Container Production Orchestration**
  - [x] Multi-stage production `Dockerfile` for FastAPI Backend with non-root security compliance and healthcheck.
  - [x] Multi-stage production `Dockerfile` for Admin OCC Web Portal with Nginx reverse proxy, gzip, and SPA client-side routing.
  - [x] Automated PostGIS backup script `docker/backup.sh` with gzip compression, timestamping, and 7-day retention policy.
  - [x] Edge reverse proxy configuration (`docker/nginx/nginx.conf` and `docker/nginx/conf.d/default.conf`) with WebSocket upgrading.
  - [x] Production orchestration in `docker-compose.prod.yml` coordinating Postgres/PostGIS, Redis, Backend, Portal, Reverse Proxy, and Backup Daemon.

- [x] **Task 11.2: End-to-End Corridor & ETM Integration Test**
  - [x] Automated end-to-end Python test (`backend/tests/test_e2e_corridor_lifecycle.py`):
    - Citizen books ticket on Route 12 $\rightarrow$ gets PIN `142`.
    - Conductor enters `142` on ETM $\rightarrow$ ticket binds to Bus 101 and marks `BOARDED`.
    - Verify Bus 102 rejects same PIN with `ALREADY_BOARDED` (multi-bus collision prevention).
    - Conductor issues On-Bus Dynamic UPI ticket $\rightarrow$ occupancy increments to 3.
    - Bus passes destination stop $\rightarrow$ ticket auto-completes.

- [x] **Task 11.3: Conductor ETM Offline Chaos Test**
  - [x] Conductor offline chaos test (`backend/tests/test_conductor_offline_chaos.py`):
    - Disconnect ETM network for 20 minutes (Anjaneri Hills blackout simulation).
    - Conductor issues 20 offline cash tickets and validates 15 offline digital PINs locally.
    - Network reconnects $\rightarrow$ batch syncs all 35 events $\rightarrow$ 100% data reconciliation.
    - Simulates network flap / duplicate retry $\rightarrow$ 100% idempotent deduplication via `client_event_id` (0 duplicates, 35 skipped).
    - Verifies vault cash balance and database records match perfectly.

- [x] **Task 11.4: High-Throughput Load Testing**
  - [x] Production Locust scenario (`backend/tests/load/locustfile.py`) simulating 2,000 req/s across PIN verification, GPS telemetry, route queries, and OCC polling.
  - [x] k6 load test script (`backend/tests/load/k6_transit_load.js`) with staged ramp-up and strict SLA thresholds (`p(95)<150ms`, `failure<1%`).
  - [x] Asynchronous benchmark runner (`backend/scripts/run_load_benchmark.py`): executed 1,000 requests, achieving **837.1 req/s** with **47.05ms p95 latency**, beating the 150ms SLA target by $>3\times$.

- [x] **Task 11.5: CI/CD Pipeline & Quality Gates**
  - [x] GitHub Actions workflow (`.github/workflows/ci.yml`):
    - Backend Job: Python 3.11, PostGIS 16 & Redis service containers, Flake8 style check, Alembic migration test, Pytest test suite, and load benchmark SLA verification.
    - Web Portal Job: Node 20, npm ci, TypeScript compilation check, Vite production build verification.
    - Docker Job: Multi-stage container builds for Backend and Web Portal.
    - Android Job: JDK 17, Android SDK validation, Gradle wrapper and configuration checks.
