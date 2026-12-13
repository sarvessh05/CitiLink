# CitiLink V1 — Complete Final Year Project PPT Blueprint, Mermaid Diagrams & 4-Person Script

> **Template Style Matched**: Gokhale Education Society's R. H. Sapat College of Engineering, Management Studies and Research, Nashik – 422 005 (*Final Year Project Presentation – 2026-27*) — 24-Slide Executive Academic Format  
> **Project**: **CITILINK** — *Smart Public Transit, Route-Flexible Digital Ticketing & Sensorless Live Occupancy Platform*  
> **Target Audience**: Project Review Panel / External Jury / Department Examiners  

---

## 📑 Table of Contents
1. [Global PPT Design System & Master Slide Rules](#-1-global-ppt-design-system--master-slide-rules)
2. [4-Member Role Division & Presentation Timeline](#-2-4-member-role-division--presentation-timeline)
3. [Slide-by-Slide Content, Layout, Diagrams & Script (Slides 1–24)](#-3-slide-by-slide-content-layout-diagrams--script-slides-124)
4. [Standalone Diagram Export Guide (Mermaid Live Tips)](#-4-standalone-diagram-export-guide-mermaid-live-tips)
5. [Jury Cross-Examination Q&A Division (4 Members)](#-5-jury-cross-examination-qa-division-4-members)

---

## 🎨 1. Global PPT Design System & Master Slide Rules

Use these exact visual tokens in PowerPoint / Google Slides so the entire 24-slide deck looks clean, uniform, and crisp like the reference presentation:

### Slide Dimensions & Fonts
* **Aspect Ratio**: `16:9 Widescreen` (33.867 cm × 19.05 cm)
* **Primary Heading Font**: `Plus Jakarta Sans` or `Segoe UI Semibold` / `Arial Bold`
* **Body Font**: `Inter` or `Calibri` / `Segoe UI`
* **Monospace / Code / Endpoint Font**: `Consolas` or `JetBrains Mono`

### Exact Color Palette
| Token | Hex Code | Usage |
| :--- | :--- | :--- |
| **Slide Background** | `#FFFFFF` / `#F8FAFC` | Clean bright white canvas |
| **Primary Navy** | `#0F2D4A` | Hero titles, section titles, vertical accent bars, table headers |
| **College Gold / Amber** | `#C97A00` | Header subtitle (`Final Year Project Presentation – 2026-27`) |
| **Urgency / Accent Red** | `#C62828` | Underline accent bar, Problem/SOS highlight, Table icons |
| **CitiLink Transit Blue** | `#0051D5` | Active status tags, primary data flows, Route badges |
| **Teal / Verified Green** | `#00796B` / `#10B981` | Positive flow rows, V1 DONE badges, Low-occupancy indicators |
| **Pale Blue Card Tint** | `#EEF4FF` | Research Gap banner, Field Clients zone |
| **Pale Red Card Tint** | `#FFF1F1` | Problem question banner, Normal vs CitiLink fail row, Conclusion quote card |
| **Pale Amber Card Tint** | `#FFFBEB` | Gateway / API engine blocks |
| **Card Surface & Border** | `#F8FAFC` / Border `#E2E8F0` | Rounded rectangle cards (`Corner Radius = 12pt`), soft drop shadow (`Blur 8pt, Opacity 10%, Distance 2pt`) |

### Master Slide Header & Footer (Applies to Slides 2–23)
* **Top Left**: College Emblem Logo (`G.E.S. R. H. Sapat COE`, size ~`1.8 cm × 1.8 cm`)
* **Top Center**:
  * Line 1 (Navy Bold `13pt`): `Gokhale Education Society's R. H. Sapat College of Engineering, Management Studies and Research, Nashik`
  * Line 2 (Gold Bold `11pt`): `Final Year Project Presentation – 2026-27`
* **Top Right**: `100 Years Centenary Emblem` (and optionally CitiLink's `Urban Transit C Icon.png` in the bottom-right footer corner at 70% opacity!)
* **Section Title Style**: Left vertical Navy Pill Bar (`0.15 cm × 0.8 cm`, `#0F2D4A`) + `24pt` Navy Bold Section Heading (e.g., `04. System Architecture`).

---

## 👥 2. 4-Member Role Division & Presentation Timeline

**Total Presentation Duration**: ~13 Minutes (+ 5 Min Live Demo & Q&A)  
Divide the 4 team members by domain ownership so every member speaks fluently and confidently:

| Speaker | Domain Ownership | Assigned Slides | Focus Area | Time |
| :--- | :--- | :--- | :--- | :---: |
| **Speaker 1** | **Project Lead & Problem Domain** | **Slides 1, 2, 3, 4, 5, 6** | Title, Contents, Intro & Core Concept, Research Gap, Problem ID, Objectives | ~3.0 min |
| **Speaker 2** | **System Architect & Algorithms** | **Slides 7, 8, 9, 10** | 5-Layer Architecture, 8-Step Algorithm, DFD Level 0, DFD Level 1 | ~3.0 min |
| **Speaker 3** | **Database, UML & Engineering Specs** | **Slides 11, 12, 13, 14, 15, 16** | UML Class, Use Case, State & Sequence Diagrams, Technical Specs, Tech Stack | ~3.5 min |
| **Speaker 4** | **Results, Live Prototype & Future** | **Slides 17, 18, 19, 20, 21, 22, 23, 24** | Results & Benchmarks, 3 Prototype Demo Slides, Conclusion, Future Scope, References, Thank You | ~3.5 min |

> **Pro Tip**: Replace `[Speaker 1 Name]`, `[Speaker 2 Name]`, `[Speaker 3 Name]`, and `[Speaker 4 Name]` + Roll Numbers directly on Slide 1 before presenting.

---

## 📊 3. Slide-by-Slide Content, Layout, Diagrams & Script (Slides 1–24)

---

### SLIDE 1 — Title Slide
* **Speaker**: **Speaker 1**
* **Visual Layout**: Identical to Reference Slide 1.
  * **Top Header**: College Logo (Left) + Center College Name (`GOKHALE EDUCATION SOCIETY'S` in Red `12pt`, `R. H. Sapat College of Engineering, Management Studies and Research, Nashik – 422 005` in Navy `14pt`, `Final Year Project Presentation – 2026-27 (Group X)` in Gold `13pt`) + Centenary Logo (Right).
  * **Center Hero**:
    * Small CitiLink Icon (`Urban Transit C Icon.png`) centered above or beside title
    * Title (`44pt Bold Navy`): `CITILINK`
    * Subtitle (`20pt Dark Charcoal`): `Smart Public Transit, Route-Flexible Digital Ticketing & Sensorless Live Occupancy Platform`
    * Short Red Horizontal Accent Line (`4 cm × 3 pt`, `#C62828`) centered below subtitle.
  * **Bottom Rounded Glass Pill Bar** (4 columns separated by thin vertical grey lines):
    * `[Member 1 Full Name]` / `Roll No: [XXXXXXXX]`
    * `[Member 2 Full Name]` / `Roll No: [XXXXXXXX]`
    * `[Member 3 Full Name]` / `Roll No: [XXXXXXXX]`
    * `[Member 4 Full Name]` / `Roll No: [XXXXXXXX]`
* **Diagram / Visual**: College Logos + `Urban Transit C Icon.png` (located at project root).

#### 🎙️ Script — Speaker 1 (Slide 1):
> *"Good morning respected faculty members, reviewers, and panel. Today, Group [X] presents **CitiLink** — a Smart Public Transit, Route-Flexible Digital Ticketing, and Sensorless Live Occupancy Platform tailored for urban bus networks like Nashik's CitiLink NMPML.*
>
> *My name is **[Speaker 1 Name]**, and joining me are **[Speaker 2 Name]**, **[Speaker 3 Name]**, and **[Speaker 4 Name]**. Let's begin with an overview of our presentation."*

---

### SLIDE 2 — Contents
* **Speaker**: **Speaker 1**
* **Visual Layout**: Top master header + Left vertical pill bar + `Contents`. Two vertical columns of **9 rounded pill cards each** (18 items total, matching Reference Slide 2). Use a small red Material/Lucide icon on the left of each pill card.
  * **Left Column**:
    1. `01. Introduction & Literature Survey`
    2. `1.1 Introduction & Literature Survey - Research Gap`
    3. `02. Problem Identification`
    4. `03. Objectives`
    5. `04. System Architecture`
    6. `05. Algorithm & Methodology (Data Flow)`
    7. `06. DFD Level 0`
    8. `06. DFD Level 1`
    9. `07. UML Diagram: Class Diagram`
    10. `07. UML Diagram: Use Case Diagram`
  * **Right Column**:
    11. `07. UML Diagram: State Diagram`
    12. `07. UML Diagram: Sequence Diagram`
    13. `08. Technical Specifications`
    14. `09. Tech Stack`
    15. `10. Results`
    16. `11. Prototype Demonstrations`
    17. `12. Conclusion`
    18. `13. Future Scope`
    19. `14. References`
* **Diagram / Visual**: No Mermaid diagram needed — build directly in PowerPoint as 2 columns of rounded rectangle pill cards.

#### 🎙️ Script — Speaker 1 (Slide 2):
> *"Our presentation is structured into 14 sections: I will introduce the transit domain, literature gap, problem statement, and project objectives. **[Speaker 2]** will present the system architecture, methodology, DFDs, and sequence flow. **[Speaker 3]** will cover our data models, UML diagrams, specifications, and tech stack. Finally, **[Speaker 4]** will walk through our experimental results, live prototype demonstrations across web, mobile, and backend, and conclude with future scope."*

---

### SLIDE 3 — `01. Introduction & Literature Survey`
* **Speaker**: **Speaker 1**
* **Visual Layout**: Split 2-column canvas (Left 45%, Right 55%), identical to Reference Slide 3.
  * **Left White Rounded Card (`CORE CONCEPT`)**:
    * Red small label: `CORE CONCEPT`
    * Large Navy Heading: `CITILINK`
    * Teal Subheading: `Route-flexible ticketing & sensorless crowd intelligence.`
    * Body Copy: *"A smart municipal transit platform combining route-corridor 3-digit Travel PINs, offline-first handheld conductor verification, and segment-level live occupancy tracking — delivering real-time fleet visibility without expensive bus APC sensors."*
  * **Right Visual Diagram Card** (Exact stacked hierarchy + Mermaid diagram below):
    * Top Red Rounded Bar: `CITIZEN` / `• BOOKS ROUTE TICKET (PIN: 142) •`
    * Arrow ↓
    * Middle Row (3 bordered white boxes with bus icons + bidirectional arrows ↔): `BUS 101 (Route 12)` ↔ `BUS 102 (Route 12)` ↔ `BUS 103 (Route 12)`
    * Arrow ↓
    * Teal Bar: `VERIFIED BY CONDUCTOR ETM` (`<1.5s Keypad Check`)
    * Arrow ↓
    * Amber/Orange Bar: `OUTCOME: LIVE SEGMENT OCCUPANCY & TRACKING`
    * Footer line: `— WORKS ACROSS CORRIDOR BUSES & CELLULAR DEAD ZONES —`

#### 📐 Mermaid Code (Slide 3 — Core Concept Flow):
```mermaid
flowchart TB
    A["CITIZEN COMMUTER<br/>Books Route 12 Ticket • PIN: 142"] --> B1
    A --> B2
    A --> B3
    subgraph CORRIDOR["Any Bus Active on Route 12 Corridor"]
        direction LR
        B1["BUS 101<br/>Route 12"] <--> B2["BUS 102<br/>Route 12"] <--> B3["BUS 103<br/>Route 12"]
    end
    B1 --> C["VERIFIED BY CONDUCTOR ETM<br/>Sub-Second 3-Digit Keypad Validation"]
    B2 --> C
    B3 --> C
    C --> D["OUTCOME: REAL-TIME SEGMENT OCCUPANCY & TRACKING<br/>Works Offline • Zero Extra Bus Hardware"]

    style A fill:#c62828,stroke:#991b1b,color:#ffffff,rx:10,ry:10
    style B1 fill:#ffffff,stroke:#0f2d4a,color:#0f2d4a
    style B2 fill:#ffffff,stroke:#0f2d4a,color:#0f2d4a
    style B3 fill:#ffffff,stroke:#0f2d4a,color:#0f2d4a
    style C fill:#00796b,stroke:#004d40,color:#ffffff
    style D fill:#e65100,stroke:#bf360c,color:#ffffff
```

#### 🎙️ Script — Speaker 1 (Slide 3):
> *"In high-frequency urban corridors like Route 12 in Nashik—from CBS to Panchavati—multiple buses operate continuously in succession. Today, digital transit apps lock a ticket to a single vehicle or rely on slow camera QR scans inside crowded buses.*
>
> *Our core concept with **CitiLink** is simple: decouple digital tickets from single physical buses. When a commuter books on Route 12, they receive a short 3-digit Travel PIN like **142**. Whether Bus 101, 102, or 103 arrives first, the passenger boards, speaks '142' to the conductor, and the conductor validates it in under 1.5 seconds—updating real-time seat availability across the city without installing ₹1.5-lakh passenger-counting cameras on every bus."*

---

### SLIDE 4 — `01. Introduction & Literature Survey — Research Gap`
* **Speaker**: **Speaker 1**
* **Visual Layout**: Two horizontal stacked cards, matching Reference Slide 4.
  * **Top Pale-Blue Banner (`IDENTIFIED RESEARCH GAP`)**:
    * *"Existing transit systems lock tickets to specific buses, fail during high-density camera QR scanning, depend on costly IR/camera APC hardware for occupancy tracking, and break completely in peripheral cellular dead zones."*
  * **Bottom White Comparison Card (`TRADITIONAL TRANSIT FLOW VS CITILINK CORRIDOR FLOW`)**:
    * Row 1 (Red outline pills): `Commuter` ➔ `Single-Bus QR Ticket` ➔ `15–30s Camera Scan in Crowd` ➔ `Misses Earlier Bus / Blind Occupancy`
    * Red Center Warning: `(Fails in rush hour, dim lighting & cellular blackouts)`
    * Row 2 (Green/Blue outline pills): `Commuter` ➔ `Route 12 Travel PIN (142)` ➔ `Any Bus (101 / 102 / 103)` ➔ `1.5s Conductor Keypad ETM` ➔ `Live Segment Occupancy (🟢🟡🔴)`

#### 📐 Mermaid Code (Slide 4 — Traditional vs CitiLink Comparison):
```mermaid
flowchart LR
    subgraph TRAD["Traditional Transit Flow (Fails in Rush Hour & Dead Zones)"]
        direction LR
        T1["Commuter"] --> T2["Vehicle-Locked QR"] --> T3["15-30s Camera Scan"] --> T4["Unknown Seat Load / Missed Bus"]
    end

    subgraph CITI["CitiLink Corridor Flow (Sub-Second & Sensorless)"]
        direction LR
        C1["Commuter"] --> C2["Route 12 PIN (142)"] --> C3["Any Bus (101/102/103)"] --> C4["1.5s ETM Keypad"] --> C5["Live Occupancy & Tracking"]
    end

    style TRAD fill:#fff1f1,stroke:#f5c2c7,color:#842029
    style CITI fill:#eefaf3,stroke:#badbcc,color:#0f5132
    style T1 fill:#fff5f5,stroke:#dc3545,color:#842029
    style T2 fill:#fff5f5,stroke:#dc3545,color:#842029
    style T3 fill:#fff5f5,stroke:#dc3545,color:#842029
    style T4 fill:#fff5f5,stroke:#dc3545,color:#842029
    style C1 fill:#ecfdf5,stroke:#10b981,color:#065f46
    style C2 fill:#eff6ff,stroke:#0051d5,color:#1e3a8a
    style C3 fill:#eff6ff,stroke:#0051d5,color:#1e3a8a
    style C4 fill:#eff6ff,stroke:#0051d5,color:#1e3a8a
    style C5 fill:#ecfdf5,stroke:#10b981,color:#065f46
```

*(Optional Literature Review Reference Points for Jury Questions — keep on speaker notes)*:
- Traditional GTFS-RT feeds give GPS location *without* real-time stop-to-stop seat occupancy unless costly APC sensors are installed.
- QR-based apps (e.g., Chalo / Metro apps) require camera alignment under glare/motion, creating dwell bottlenecks.
- CitiLink fills this gap via **corridor-pooled PINs**, **sensorless segment occupancy math**, and **Room-backed offline ETM sync**.

#### 🎙️ Script — Speaker 1 (Slide 4):
> *"Reviewing existing transit systems revealed a clear research and engineering gap. Conventional digital ticketing platforms follow a rigid path: the commuter locks a ticket to a single bus ID, struggles with 15 to 30-second camera QR scans in crowded moving buses, and still gets zero live seat availability.*
>
> *In contrast, CitiLink replaces camera friction with an atomic Route Travel PIN valid on any bus along the corridor, validated via a 1.5-second keypad punch on the conductor's ETM, yielding accurate live occupancy."*

---

### SLIDE 5 — `02. Problem Identification`
* **Speaker**: **Speaker 1**
* **Visual Layout**: Identical to Reference Slide 5.
  * **Top Pale-Red Question Banner**:
    * *"How can urban commuters board any bus on a high-frequency corridor with sub-second ticket validation and live seat visibility—without costly bus sensors or continuous cellular internet?"*
  * **6 White Cards in 3×2 Grid**:
    1. **`1. Single-Bus Ticket Lock`**: Traditional digital tickets lock passengers to a specific bus ID, forcing them to let earlier corridor buses pass by.
    2. **`2. Slow QR Boarding Bottlenecks`**: Scanning QR codes with a camera in crowded, dimly lit, moving buses takes 15–30 seconds per passenger.
    3. **`3. Blind Occupancy Status`**: Passengers at stops have no visibility into whether an incoming bus has free seats or is already overcrowded.
    4. **`4. Prohibitive APC Hardware Cost`**: Automated Passenger Counter (APC) IR beams and smart cameras cost ₹1.5L+ per bus plus ongoing maintenance.
    5. **`5. Cellular Dead Zones`**: Highway/ghat sections (e.g., Anjaneri–Trimbakeshwar Road) experience signal drops that stall online-only ticketing machines.
    6. **`6. Cash Shrinkage & No-Shows`**: Unlinked cash tickets distort passenger counts, while unboarded phantom tickets block seats unless recycled.

#### 🎙️ Script — Speaker 1 (Slide 5):
> *"We distilled this challenge into six concrete operational problems: First, single-vehicle ticket locks penalize commuters on high-frequency corridors. Second, optical QR scans slow boarding dwell times during rush hour. Third, commuters have no pre-boarding crowd visibility. Fourth, hardware sensors cost lakhs per vehicle. Fifth, cellular blackouts freeze online ETMs on peripheral routes. And sixth, unlinked cash sales and unboarded no-shows cause revenue shrinkage and inaccurate occupancy."*

---

### SLIDE 6 — `03. Objectives`
* **Speaker**: **Speaker 1**
* **Visual Layout**: Top summary line + **7 horizontal rounded pill rows** with small red circular icons on the left (matching Reference Slide 6).
  * **Top Statement**: *"To engineer an integrated, sensorless public transit platform supporting route-flexible digital ticketing, sub-second offline-first conductor verification, and real-time municipal OCC analytics."*
  * **7 Pill Rows**:
    1. **`01 — Route-Flexible Travel PIN`**: Allocate collision-free 3-digit (`100–999`) & Senior 2-digit (`10–99`) PINs valid across all active buses on a route corridor.
    2. **`02 — Sub-Second Conductor ETM`**: Deliver `<1.5s` big-button numeric keypad PIN verification, 2-tap cash ticketing, and on-bus Dynamic UPI QR + Soundbox alerts.
    3. **`03 — Sensorless Segment Occupancy`**: Compute live stop-to-stop occupancy tiers (🟢/🟡/🔴) from combined digital + cash boardings without APC hardware.
    4. **`04 — Offline-First ETM Resilience`**: Guarantee zero data loss in cellular dead zones via Room SQLite manifest caching and idempotent `client_event_id` sync.
    5. **`05 — Digital Student Passes & KYC`**: Provide subsidized semester passes with dual-document OCC inspection and anti-screenshot rotating security rings.
    6. **`06 — PostGIS Geofencing & HubConnect`**: Enable 35m stop auto-alighting, automated `+2` stop no-show recycling, and multimodal train/flight departure planning.
    7. **`07 — Emergency SOS & 3-Way Audit`**: Broadcast live SOS distress beacons over WebSockets to OCC and automate Citizen App, ETM UPI, and Cash vault reconciliation.

#### 🎙️ Script — Speaker 1 (Slide 6):
> *"To address these challenges, we established seven measurable objectives: corridor-flexible 3-digit and senior 2-digit PINs; sub-second keypad verification on handheld ETMs; sensorless segment-level occupancy math; offline-first Room SQLite synchronization; dual-document verified student passes with anti-forgery security; PostGIS geofence automation with HubConnect; and real-time SOS distress monitoring alongside 3-way revenue reconciliation.*
>
> *Now, I'll hand it over to **[Speaker 2 Name]** to present our System Architecture, Algorithm, and Data Flow Diagrams."*

---

### SLIDE 7 — `04. System Architecture`
* **Speaker**: **Speaker 2**
* **Visual Layout**: **5 Color-Coded Vertical Architectural Columns** from Left to Right with arrows + bottom technical bullet summary inside each zone (exact match to Reference Slide 7).

#### 📐 Mermaid Code (Slide 7 — 5-Layer System Architecture):
```mermaid
flowchart LR
    subgraph Z1["1. FIELD CLIENTS (Android Kotlin)"]
        direction TB
        FC1["Citizen App<br/>3-Digit PIN, Radar, Pass, SOS"]
        FC2["Conductor ETM POS<br/>3x4 Keypad, UPI QR, Cash"]
        FC3["Local Room SQLite<br/>Manifest Cache < 50ms"]
    end

    subgraph Z2["2. EDGE TRANSPORT & SYNC"]
        direction TB
        ET1["HTTPS REST + JWT<br/>/api/v1/*"]
        ET2["WorkManager Queue<br/>Offline Sync (client_event_id)"]
        ET3["WebSockets Pub/Sub<br/>/ws/routes & /ws/sos"]
    end

    subgraph Z3["3. CORRIDOR & TICKETING ENGINE"]
        direction TB
        CE1["FastAPI AsyncIO Core<br/>Python 3.11 + Gunicorn"]
        CE2["Atomic PIN Allocator<br/>SKIP LOCKED + Senior Pool"]
        CE3["Fare & Dynamic UPI<br/>+ Occupancy Calculator"]
    end

    subgraph Z4["4. SPATIAL GIS & DATA PLANE"]
        direction TB
        DB1["PostgreSQL 16 + PostGIS<br/>SRID 4326 Geometry"]
        DB2["Geofencing & Daemons<br/>35m Radius Alight + No-Show"]
        DB3["Redis Cache & Streams<br/>Live GPS & Telemetry"]
    end

    subgraph Z5["5. MUNICIPAL OCC WEB PORTAL"]
        direction TB
        OCC1["Live Fleet Radar<br/>React + Leaflet ESRI GIS"]
        OCC2["Surge Dispatch & KYC<br/>Pass Review + Anti-Bunch"]
        OCC3["SOS Console & Audits<br/>3-Way UPI/Cash Vault"]
    end

    FC1 --> ET1
    FC2 --> ET2
    FC3 <--> ET2
    ET1 --> CE1
    ET2 --> CE1
    CE1 <--> DB1
    CE2 <--> DB3
    DB2 --> ET3
    ET3 --> OCC1
    CE1 <--> OCC2
    DB1 <--> OCC3

    style Z1 fill:#e8f1ff,stroke:#3b82f6,color:#0f2d4a
    style Z2 fill:#e6f7f5,stroke:#0d9488,color:#0f2d4a
    style Z3 fill:#fff8e6,stroke:#d97706,color:#0f2d4a
    style Z4 fill:#f1f5f9,stroke:#475569,color:#0f2d4a
    style Z5 fill:#fff1f2,stroke:#e11d48,color:#0f2d4a
```

#### 🎙️ Script — Speaker 2 (Slide 7):
> *"Thank you **[Speaker 1]**. Let's look at the 5-layer CitiLink System Architecture:*
> 1. ***Field Clients (Left, Blue)**: We have two native Kotlin Jetpack Compose apps—the Citizen App and the Conductor ETM POS—backed by local Room SQLite for under-50ms offline lookups.*
> 2. ***Edge Transport (Teal)**: Communication runs over HTTPS REST with JWT RBAC, bidirectional WebSockets for real-time bus and SOS streaming, and Android WorkManager for offline batch sync.*
> 3. ***Corridor & Ticketing Core (Amber)**: Powered by FastAPI AsyncIO, our atomic PIN allocator uses PostgreSQL `SELECT FOR UPDATE SKIP LOCKED` to guarantee zero PIN collisions across concurrent corridor bookings.*
> 4. ***Spatial GIS & Data Plane (Slate)**: PostgreSQL 16 with PostGIS stores `SRID 4326` stop geometries and executes 35-meter radial geofence checks alongside Redis Streams.*
> 5. ***Municipal OCC Web Portal (Right, Coral)**: Our React + TypeScript control dashboard connects depot controllers to live ESRI/Leaflet GIS telemetry, student KYC review, surge injection, and 3-way revenue audits."*

---

### SLIDE 8 — `05. Algorithm & Methodology (Data Flow)`
* **Speaker**: **Speaker 2**
* **Visual Layout**: **8-Step Horizontal Chevron Ribbon** with alternating Top/Bottom descriptions and icons (exact match to Reference Slide 8).

#### 📐 Mermaid Code (Slide 8 — 8-Step Methodology Pipeline):
```mermaid
flowchart LR
    S1["01. Capacity Check<br/>Occupancy(Sk) + G <= Cap"] --> S2["02. Atomic PIN Lock<br/>SKIP LOCKED (100-999 / 10-99)"]
    S2 --> S3["03. Manifest Push<br/>Sync to Corridor ETM Room DB"]
    S3 --> S4["04. 1.5s ETM Punch<br/>Conductor Enters Spoken PIN"]
    S4 --> S5["05. Atomic Bus Bind<br/>Bind trip_run_id, Block Siblings"]
    S5 --> S6["06. Occupancy Math<br/>Sum Digital + Cash per Segment"]
    S6 --> S7["07. Offline Dedupe<br/>Sync Queue via client_event_id"]
    S7 --> S8["08. Geofence Alight<br/>35m PostGIS Auto-Complete"]

    style S1 fill:#dbeafe,stroke:#2563eb,color:#0f2d4a
    style S2 fill:#dbeafe,stroke:#2563eb,color:#0f2d4a
    style S3 fill:#e0f2fe,stroke:#0284c7,color:#0f2d4a
    style S4 fill:#fef3c7,stroke:#d97706,color:#0f2d4a
    style S5 fill:#ffedd5,stroke:#ea580c,color:#0f2d4a
    style S6 fill:#fee2e2,stroke:#dc2626,color:#0f2d4a
    style S7 fill:#fce7f3,stroke:#db2777,color:#0f2d4a
    style S8 fill:#dcfce7,stroke:#16a34a,color:#0f2d4a
```

* **8 Alternating Callout Details (to place above & below chevrons in PPT)**:
  1. `01. Capacity Lock` (Top): Validates $\text{Occupancy}(S_k) + G \le \text{Total Capacity}$ across all segments $[S_A, S_B)$.
  2. `02. Atomic PIN Allocation` (Bottom): Allocates collision-free 3-digit (`100–999`) or Senior 2-digit (`10–99`) PIN in Route Pool.
  3. `03. Route Manifest Sync` (Top): Publishes active PIN into corridor manifest cached in every corridor ETM's Room DB.
  4. `04. Keypad Verification` (Bottom): Passenger boards any bus & speaks PIN; Conductor punches 3 digits in `<1.5s`.
  5. `05. Atomic Bus Binding` (Top): Binds ticket to physical `trip_run_id`, invalidating PIN on sibling buses (`ALREADY_BOARDED`).
  6. `06. Sensorless Occupancy` (Bottom): Computes $\sum \text{Digital} + \sum \text{Cash}$ passengers and updates WebSocket tiers (`🟢🟡🔴`).
  7. `07. Offline Event Queue` (Top): Unconnected ETM logs `client_event_id` UUIDs locally; WorkManager deduplicates on reconnect.
  8. `08. PostGIS Geofence Alight` (Bottom): Crossing destination 35m radius auto-completes tickets & releases PIN/seats.

#### 🎙️ Script — Speaker 2 (Slide 8):
> *"Our methodology executes as an eight-stage deterministic pipeline: Step 1 verifies capacity across every stop segment before confirming a booking. Step 2 atomically reserves a 3-digit PIN—or 2-digit Senior PIN—from the route pool. Step 3 distributes the active corridor manifest to bus ETM Room caches. Step 4 is the 1.5-second keypad punch upon boarding. Step 5 atomically binds the ticket to that specific Trip Run so sibling buses reject duplicate reuse. Step 6 recalculates sensorless segment occupancy. Step 7 buffers any dead-zone transactions using `client_event_id` for idempotent sync. And Step 8 uses PostGIS 35-meter stop geofences to auto-complete tickets on arrival and free seats."*

---

### SLIDE 9 — `06. DFD Level 0`
* **Speaker**: **Speaker 2**
* **Visual Layout**: Central Process Circle `0.0 CitiLink Smart Transit System` surrounded by 4 External Entity Rectangles with bidirectional labeled data arrows (matching Reference Slide 9).

#### 📐 Mermaid Code (Slide 9 — DFD Level 0 Context Diagram):
```mermaid
flowchart LR
    C["Citizen / Passenger"]
    E["Conductor ETM Handheld"]
    P(("0.0<br/>CitiLink Smart<br/>Transit System"))
    G["Bus GPS / OBD-II Unit"]
    A["Municipal OCC Admin"]

    C -->|"Route Query, Booking, UPI Pay, SOS Trigger"| P
    P -->|"3-Digit PIN & QR, Live ETA, Occupancy, SOS ACK"| C

    E -->|"Shift Login, Spoken PIN, Cash Ticket, Sync Batch"| P
    P -->|"Route Manifest, Soundbox Chime, Sync Receipts"| E

    G -->|"1.2s GPS Lat/Lon, Speed & SOC%"| P
    P -->|"Geofence Boundaries & Headway Commands"| G

    A -->|"Route/Fare Config, Pass KYC Review, Surge Dispatch"| P
    P -->|"GIS Fleet Radar, 3-Way Vault Audit, Active SOS"| A

    style P fill:#f1f5f9,stroke:#0f2d4a,stroke-width:3px,color:#0f2d4a
    style C fill:#eef4ff,stroke:#3b82f6,color:#0f2d4a
    style E fill:#e6f7f5,stroke:#0d9488,color:#0f2d4a
    style G fill:#fff8e6,stroke:#d97706,color:#0f2d4a
    style A fill:#fff1f2,stroke:#e11d48,color:#0f2d4a
```

#### 🎙️ Script — Speaker 2 (Slide 9):
> *"At **DFD Level 0**, the entire CitiLink platform acts as process `0.0`, exchanging data across four external entities: Citizens send bookings, UPI confirmations, and SOS triggers and receive Travel PINs and live occupancy; Conductors submit PIN validations, cash tickets, and offline batches and receive corridor manifests and audio confirmations; Bus GPS units stream coordinates and speed every 1.2 seconds; and Municipal OCC Admins push route/fare rules, KYC approvals, and surge dispatches while receiving live GIS telemetry and 3-way revenue audits."*

---

### SLIDE 10 — `06. DFD Level 1`
* **Speaker**: **Speaker 2**
* **Visual Layout**: Left-to-Right **2-Plane Architecture** (exact match to Reference Slide 10's Pink Offline/Field Plane + Teal Cloud/OCC Plane!):
  * **Left Pink Zone (`Field & Offline Edge Plane`)**: Processes `1.0 Ticket Booking & PIN Engine`, `2.0 Conductor ETM & Offline Cache`, Store `D1: ETM Room SQLite`, Entities `Citizen`, `Conductor`.
  * **Right Teal Zone (`Core Backend & OCC Command Plane`)**: Processes `3.0 Idempotent Sync & Deduplicator`, `4.0 PostGIS Geofence & Occupancy Engine`, `5.0 Pass KYC & 3-Way Settlement`, `6.0 SOS Distress & Surge Dispatch`, Stores `D2: PostgreSQL + PostGIS`, `D3: Redis Telemetry Cache`, Entities `Bus GPS`, `OCC Admin`.

#### 📐 Mermaid Code (Slide 10 — DFD Level 1):
```mermaid
flowchart LR
    subgraph EDGE["Offline / Field Edge Plane"]
        direction LR
        ENT_CIT["Citizen App"]
        P1(("1.0<br/>Ticketing &<br/>PIN Engine"))
        D1[("D1: ETM Room<br/>SQLite DB")]
        P2(("2.0<br/>ETM Verify &<br/>Cash Issue"))
        ENT_COND["Conductor ETM"]

        ENT_CIT -->|"Book + UPI"| P1
        P1 -->|"Travel PIN"| ENT_CIT
        ENT_COND <-->|"PIN / Cash / QR"| P2
        P2 <-->|"Local Read/Queue"| D1
    end

    subgraph CORE["Cloud Core & Command Plane"]
        direction LR
        P3(("3.0<br/>Idempotent Sync<br/>& Dedupe"))
        D3[("D3: Redis<br/>PIN & Telemetry")]
        D2[("D2: PostgreSQL<br/>+ PostGIS DB")]
        P4(("4.0<br/>Geofence &<br/>Occupancy"))
        P5(("5.0<br/>Pass KYC &<br/>Vault Audit"))
        P6(("6.0<br/>SOS Mesh &<br/>OCC Dispatch"))
        ENT_GPS["Bus GPS Unit"]
        ENT_ADMIN["OCC Admin"]

        P3 -->|"Dedupe Sync"| D2
        P1 <-->|"Lock PIN"| D3
        D1 -->|"WorkManager Sync Batch"| P3
        P1 -->|"Persist Ticket"| D2
        ENT_GPS -->|"Lat/Lon Telemetry"| P4
        P4 <-->|"ST_DWithin & Counts"| D2
        P4 -->|"WS Push"| ENT_CIT
        D2 <-->|"Review / Vault Totals"| P5
        P5 <-->|"Approve Pass / Audit"| ENT_ADMIN
        ENT_CIT -->|"3s SOS Trigger"| P6
        P6 <-->|"Active Beacon & Dispatch"| ENT_ADMIN
        P6 -->|"Store Alert"| D2
    end

    style EDGE fill:#fdf2f8,stroke:#db2777,color:#0f2d4a
    style CORE fill:#ecfdf5,stroke:#0d9488,color:#0f2d4a
```

#### 🎙️ Script — Speaker 2 (Slide 10):
> *"Expanding into **DFD Level 1**, we separate data movement into two planes: on the left, the **Field & Offline Edge Plane** handles booking, local manifest caching in `D1 (Room SQLite)`, and offline cash or PIN verification via Process 2.0. On the right, the **Cloud Core & Command Plane** executes idempotent deduplication in Process 3.0, PostGIS geofencing and segment occupancy updates in Process 4.0, Student KYC & 3-way vault reconciliation in Process 5.0, and real-time SOS/surge dispatch in Process 6.0 backed by PostGIS `D2` and Redis `D3`.*
>
> *Next, **[Speaker 3 Name]** will walk us through our UML diagrams and technical specifications."*

---

### SLIDE 11 — `07. UML Diagram: Class Diagram`
* **Speaker**: **Speaker 3**
* **Visual Layout**: Vertical full-slide clean color-coded Class Diagram mirroring exact SQLAlchemy models in `backend/app/models/` (`User`, `ConductorProfile`, `Route`, `Stop`, `RouteStop`, `Bus`, `TripRun`, `Ticket`, `PinAllocation`, `BoardingEvent`, `BusGpsLog`, `TransitPass`, `EmergencySosAlert`). Notice how Reference Slide 11 places the Title on the left and lets the full Class Diagram occupy the vertical height cleanly!

#### 📐 Mermaid Code (Slide 11 — UML Class Diagram):
```mermaid
classDiagram
    class User {
        +UUID id
        +String phone_number
        +String full_name
        +UserRole role
        +Boolean is_senior_citizen
        +Boolean is_active
    }

    class ConductorProfile {
        +UUID id
        +String employee_id
        +String depot_name
        +String secure_pin_hash
    }

    class Bus {
        +UUID id
        +String registration_number
        +String fleet_number
        +Int seated_capacity
        +Int standing_capacity
        +Boolean is_electric
        +String gps_imei
        +total_capacity() int
    }

    class Route {
        +UUID id
        +String route_number
        +String name
        +TripDirection direction
        +String corridor_code
        +Float base_fare
        +Float fare_per_km
    }

    class Stop {
        +UUID id
        +String name
        +String code
        +Geometry coordinates
        +Int geofence_radius_meters
    }

    class TripRun {
        +UUID id
        +TripStatus status
        +Int current_stop_sequence
        +Int current_occupancy
        +DateTime started_at
    }

    class Ticket {
        +UUID id
        +String ticket_number
        +TicketType ticket_type
        +TicketStatus ticket_status
        +String allocated_pin
        +Boolean is_senior_pool
        +Int passenger_count
        +Float fare_amount
    }

    class PinAllocation {
        +UUID id
        +String pin
        +String pool_type
        +PinStatus status
        +Boolean is_active
        +DateTime expires_at
    }

    class BoardingEvent {
        +UUID id
        +UUID client_event_id
        +BoardingMethod validation_method
        +Int passenger_count
        +DateTime device_timestamp
    }

    class BusGpsLog {
        +BigInt id
        +Geometry location
        +Float speed_kmh
        +Float heading_deg
        +DateTime recorded_at
    }

    class TransitPass {
        +UUID id
        +String pass_number
        +PassType pass_type
        +PassStatus status
        +String institution_name
        +DateTime valid_until
    }

    class EmergencySosAlert {
        +UUID id
        +SosStatus status
        +Float latitude
        +Float longitude
        +String notes
    }

    User "1" --> "0..1" ConductorProfile : has_profile
    User "1" --> "0..*" Ticket : books
    User "1" --> "0..*" TransitPass : owns
    User "1" --> "0..*" EmergencySosAlert : triggers

    Route "1" --> "1..*" Stop : contains_stops
    Route "1" --> "0..*" TripRun : schedules
    Route "1" --> "0..*" PinAllocation : manages_pool

    Bus "1" --> "0..*" TripRun : operates
    Bus "1" --> "0..*" BusGpsLog : streams

    TripRun "1" --> "0..*" Ticket : binds_boarded
    TripRun "1" --> "0..*" BoardingEvent : logs
    Ticket "1" --> "0..1" PinAllocation : reserves
    Ticket "1" --> "0..*" BoardingEvent : audited_by
```

#### 🎙️ Script — Speaker 3 (Slide 11):
> *"Thank you **[Speaker 2]**. Here is our **UML Class Diagram**, directly mapped to our SQLAlchemy 2.0 and PostGIS models. At the top, `User` branches into `ConductorProfile`, `Ticket`, `TransitPass`, and `EmergencySosAlert`. On the transit plane, `Route` links ordered `Stop` geometries and manages corridor `PinAllocation` entries with a partial unique constraint on active PINs. Each `Bus` spawns `TripRun` instances and continuous `BusGpsLog` points. Finally, `BoardingEvent` enforces idempotent deduplication via a unique `client_event_id` UUID."*

---

### SLIDE 12 — `07. UML Diagram: Use Case Diagram`
* **Speaker**: **Speaker 3**
* **Visual Layout**: Left Title (`07. UML Diagrams: Use Case Diagram`), tall central Yellow/Cream System Boundary Box (`CitiLink Smart Transit Platform`) with oval use cases inside and 4 Actors on the left/right edges (exact match to Reference Slide 12).
  * *(Note: Mermaid does not have a native `useCase` diagram type; use a clean Mermaid `flowchart LR` styled with pill-shaped rounded nodes `(["Use Case"])` inside a `subgraph` boundary box — it exports almost identically to a formal UML Use Case diagram!)*

#### 📐 Mermaid Code (Slide 12 — UML Use Case Diagram):
```mermaid
flowchart LR
    CIT["Actor:<br/>Citizen / Commuter"]
    COND["Actor:<br/>Conductor (ETM)"]
    OCC["Actor:<br/>Municipal OCC Admin"]
    GPS["Actor:<br/>Bus GPS / UPI Gateway"]

    subgraph SYS["CitiLink Smart Transit Platform (System Boundary)"]
        direction TB
        UC1(["Search Hubs & Live Corridor Radar"])
        UC2(["View Segment Occupancy (Green/Yellow/Red)"])
        UC3(["Book Route Ticket & Senior PIN Pool"])
        UC4(["Verify UPI / Dynamic QR Payment"])
        UC5(["Apply Student Pass & View Rotating Ring"])
        UC6(["Use HubConnect Train/Flight Solver"])
        UC7(["Trigger 3s Emergency SOS Beacon"])
        UC8(["Download Route Manifest to Room DB"])
        UC9(["Validate 3-Digit PIN on 3x4 Keypad"])
        UC10(["Issue 2-Tap Cash / On-Bus UPI Ticket"])
        UC11(["Offline Sync Queue via WorkManager"])
        UC12(["Monitor Live GIS Radar & Inject Surge"])
        UC13(["Approve/Reject Student Pass KYC Docs"])
        UC14(["Dispatch Flying Squad / 112 on SOS"])
        UC15(["Reconcile 3-Way Cash & UPI Vault"])
        UC16(["Auto-Alight & Release PINs via Geofence"])
    end

    CIT --- UC1
    CIT --- UC2
    CIT --- UC3
    UC3 -. "<<include>>" .-> UC4
    CIT --- UC5
    CIT --- UC6
    CIT --- UC7

    COND --- UC8
    COND --- UC9
    COND --- UC10
    UC10 -. "<<include>>" .-> UC4
    COND --- UC11

    OCC --- UC12
    OCC --- UC13
    OCC --- UC14
    OCC --- UC15

    GPS --- UC4
    GPS --- UC16

    style SYS fill:#fefce8,stroke:#ca8a04,stroke-width:2px,color:#0f2d4a
    style CIT fill:#e8f1ff,stroke:#2563eb,color:#0f2d4a
    style COND fill:#e6f7f5,stroke:#0d9488,color:#0f2d4a
    style OCC fill:#fff1f2,stroke:#e11d48,color:#0f2d4a
    style GPS fill:#f3f4f6,stroke:#4b5563,color:#0f2d4a
```

#### 🎙️ Script — Speaker 3 (Slide 12):
> *"Our **Use Case Diagram** defines the system boundary across four primary actors. The **Citizen** discovers hubs, monitors live segment crowd levels, books route tickets with optional senior citizen routing, manages student passes, plans transfers via HubConnect, and triggers SOS alerts. The **Conductor** operates offline-first manifest caching, sub-second keypad PIN validation, 2-tap cash ticketing, and WorkManager sync. The **OCC Admin** supervises live GIS radar, student KYC verification, surge injection, SOS dispatch, and vault reconciliation, while **GPS and UPI Gateways** automate geofence alighting and payment settlement."*

---

### SLIDE 13 — `07. UML Diagram: State Diagram`
* **Speaker**: **Speaker 3**
* **Visual Layout**: Clean horizontal multi-row `stateDiagram-v2` matching Reference Slide 13 and `CITILINK_FINAL.md` (`TicketStatus` + `PinStatus` lifecycle).

#### 📐 Mermaid Code (Slide 13 — UML State Diagram: Ticket & PIN Lifecycle):
```mermaid
stateDiagram-v2
    [*] --> BOOKED : Citizen Creates Route Order
    BOOKED --> PAID : UPI Payment Settled (Reserve Corridor PIN)
    BOOKED --> EXPIRED : 10-Min Payment Timeout
    EXPIRED --> [*]

    PAID --> CANCELLED : Citizen Cancels Prior to Boarding (Release PIN)
    CANCELLED --> [*]

    PAID --> NO_SHOW : Active Buses Pass Origin + 2 Stops (Release PIN)
    NO_SHOW --> [*]

    PAID --> BOARDED : Conductor Enters PIN on Bus X (Bind trip_run_id)
    BOARDED --> COMPLETED : GPS Enters Dest Stop 35m Geofence (Free Seat & PIN)
    COMPLETED --> [*]

    [*] --> CASH_BOARDED : Conductor Taps 2-Tap Cash / On-Bus UPI
    CASH_BOARDED --> COMPLETED : GPS Enters Dest Stop 35m Geofence
```

#### 🎙️ Script — Speaker 3 (Slide 13):
> *"The **State Diagram** captures the complete lifecycle of a CitiLink ticket and its associated Travel PIN. An online order starts in `BOOKED` and transitions to `PAID` once UPI settles, reserving an active PIN in the corridor pool—or `EXPIRED` if unpaid after 10 minutes. From `PAID`, a passenger can either cancel, become a `NO_SHOW` if active corridor buses pass their origin by two stops—automatically freeing the PIN—or board any corridor bus via the conductor keypad to reach `BOARDED`, binding to that vehicle. Finally, when PostGIS detects arrival inside the destination 35-meter geofence, both digital and walk-in `CASH_BOARDED` tickets transition to `COMPLETED`, releasing seats."*

---

### SLIDE 14 — `07. UML Diagram: Sequence Diagram`
* **Speaker**: **Speaker 3**
* **Visual Layout**: Full-slide crisp Sequence Diagram with yellow Stage Banner bars (`Stage 1: Route Booking & Atomic Corridor PIN`, `Stage 2: Sub-Second Keypad Boarding & Anti-Passback`, `Stage 3: Telemetry, Geofence Completion & Live Push`) matching Reference Slide 14!

#### 📐 Mermaid Code (Slide 14 — UML Sequence Diagram):
```mermaid
sequenceDiagram
    autonumber
    participant CIT as Citizen App
    participant API as FastAPI Backend
    participant DB as PostGIS + Redis
    participant B101 as Conductor ETM (Bus 101)
    participant B102 as Conductor ETM (Bus 102)
    participant OCC as OCC Web Portal

    Note over CIT,DB: Stage 1 — Route Booking & Atomic Corridor PIN
    CIT->>API: POST /api/v1/tickets/book (Route 12, CBS -> Panchavati)
    API->>DB: Check Segment Occupancy + SELECT FOR UPDATE SKIP LOCKED
    DB-->>API: Allocate PIN "142" & Persist PAID Ticket
    API-->>CIT: Return PIN "142" + Backup QR + 90m Countdown
    API-->>B101: Sync Route 12 Manifest (Includes PIN "142")
    API-->>B102: Sync Route 12 Manifest (Includes PIN "142")

    Note over CIT,B102: Stage 2 — Sub-Second Keypad Boarding & Anti-Passback
    CIT->>B101: Boards Bus 101, speaks PIN "142"
    B101->>API: POST /api/v1/conductor/trips/board (PIN="142", Bus 101)
    API->>DB: Mark BOARDED, Bind trip_run_101, Increment Occupancy (+1)
    API-->>B101: 200 OK + BEEP_CONFIRM ("Pooja • Seat Confirmed")

    B102->>API: Attempt Duplicate PIN "142" on Bus 102
    API-->>B102: Reject ("ALREADY_BOARDED on Bus 101") + BEEP_WARNING

    Note over B101,OCC: Stage 3 — Telemetry, Geofence Completion & Live Push
    B101->>API: POST /api/v1/gps/telemetry (1.2s GPS + On-Bus UPI/Offline Sync)
    API->>DB: ST_DWithin(35m) Check -> Auto-COMPLETE Dest Tickets
    API-->>OCC: WebSocket Broadcast (Updated GIS Pin + Segment Occupancy)
    API-->>CIT: WebSocket Live Progress ("Arrived at Panchavati - Completed")
```

#### 🎙️ Script — Speaker 3 (Slide 14):
> *"Our **Sequence Diagram** demonstrates end-to-end execution across six participants. In Stage 1, the Citizen requests a Route 12 ticket; FastAPI checks segment capacity, atomically allocates PIN `142` using `SKIP LOCKED`, and syncs the manifest to all active corridor buses—here Bus 101 and Bus 102.*
>
> *In Stage 2, the passenger boards Bus 101 and speaks `142`. Conductor 101 enters `142`, binding the ticket to `trip_run_101` with a confirmation chime. When Bus 102 subsequently tests `142`, the backend enforces anti-passback and rejects it with `ALREADY_BOARDED`. Finally, in Stage 3, 1.2-second GPS telemetry triggers PostGIS 35-meter geofence auto-completion and pushes live occupancy updates over WebSockets to both the Citizen App and OCC Dashboard."*

---

### SLIDE 15 — `08. Technical Specifications`
* **Speaker**: **Speaker 3**
* **Visual Layout**: Left vertical summary spec card + 5 horizontal color-coded module status bars on the right with version badges (`V1 DONE`), exact match to Reference Slide 15.
  * **Left Spec Table (`TECHNICAL SPECIFICATIONS`)**:
    * 🛡️ **Concurrency**: PostgreSQL `SKIP LOCKED` + HMAC-SHA256
    * 🧭 **Spatial GIS**: PostGIS `SRID 4326` (35m Stop Geofences)
    * ⚡ **Performance SLA**: `837.1 req/s` & `47.05 ms` p95 Latency
  * **Right 5 Stacked Module Cards**:
    1. **Citizen Android Client (`V1 DONE`)**: Kotlin, Jetpack Compose Material 3, Multi-Hub Radar, HubConnect, Rotating Ring Pass.
    2. **Conductor Handheld ETM (`V1 DONE`)**: Jetpack Compose POS, 3×4 Keypad, Room DB (`<50ms`), WorkManager Offline Sync.
    3. **FastAPI Sync & Corridor Core (`V1 DONE`)**: Python 3.11 AsyncIO, Atomic PIN Allocator, Dynamic UPI QR, SOS Mesh.
    4. **PostGIS Storage & Redis (`V1 DONE`)**: PostgreSQL 16 + PostGIS 3.4, SQLite spatial fallback, Idempotent `client_event_id`.
    5. **Municipal OCC Portal (`V1 DONE`)**: React 18, TypeScript, Leaflet + ESRI GIS, Surge Injector, 3-Way Vault Audit.

#### 🎙️ Script — Speaker 3 (Slide 15):
> *"Turning to **Technical Specifications**: all five subsystems have reached `V1 DONE` verification. Our backend guarantees collision-free PIN allocation under PostgreSQL row locks, spatial accuracy with 35-meter PostGIS geofences, sub-50-millisecond offline conductor lookups via Room SQLite, and verified API response times of 47 milliseconds at the 95th percentile—less than one-third of our 150-millisecond target."*

---

### SLIDE 16 — `09. Tech Stack`
* **Speaker**: **Speaker 3**
* **Visual Layout**: **3 Tall Color-Coded Vertical Columns** (Blue Left, Amber Center, Coral Right), identical to Reference Slide 16.
  * **Column 1 — Front-End & Mobile Stack** *(Blue Tint)*:
    * **Citizen Mobile App**: Kotlin, Jetpack Compose, Material 3, Retrofit 2, OkHttp, Navigation Compose.
    * **Conductor ETM App**: Kotlin, Jetpack Compose POS, Room SQLite DB, WorkManager, Audio Soundbox.
    * **OCC Admin Dashboard**: React 18.3, TypeScript 5.4, Vite 5.2, Tailwind CSS 3.4, Leaflet 1.9.4 + ESRI/OSM Tiles.
  * **Column 2 — Back-End & Data Plane** *(Amber Tint)*:
    * **Core Transit API**: Python 3.11, FastAPI 0.110+, Pydantic v2, SQLAlchemy 2.0 Async, Alembic, Gunicorn + Uvicorn.
    * **Database & Spatial GIS**: PostgreSQL 16 + PostGIS 3.4 (SQLite + aiosqlite local mode), GeoAlchemy2, Shapely, Redis 7 Streams.
    * **Security & DevOps**: JWT (HS256), Passlib/Bcrypt, Multi-Stage Docker, Nginx Edge Proxy, GitHub Actions CI.
  * **Column 3 — Hardware & Runtime Specs** *(Coral Tint)*:
    * **Citizen Smartphone**: Android 8.0–15 (API 26–37), GNSS/GPS, 2 GB+ RAM.
    * **Conductor Handheld POS**: Android POS (Sunmi/Pax compatible), 5"+ Touch Keypad, Built-in Speaker/Camera.
    * **Server / OCC Node**: x86_64 CPU, 8 GB+ RAM, Docker Compose Runtime, Standard Web Browser.

#### 🎙️ Script — Speaker 3 (Slide 16):
> *"Here is our **Technology Stack** organized across three tiers. On the front-end, both mobile applications are built natively in Kotlin and Jetpack Compose, while our OCC Web Dashboard uses React 18, TypeScript, Tailwind CSS, and Leaflet with ESRI maps. On the back-end, FastAPI with AsyncIO and SQLAlchemy 2.0 pairs with PostgreSQL 16, PostGIS, and Redis 7, packaged in multi-stage Docker containers behind Nginx. All components run cleanly on standard Android API 26+ smartphones and commodity Linux servers.*
>
> *Now, I'll pass to **[Speaker 4 Name]** to present our test results, prototype demonstrations, and conclusions."*

---

### SLIDE 17 — `10. Results`
* **Speaker**: **Speaker 4**
* **Visual Layout**: Full-width Navy-Header Table (7 verified components & functions) + Bottom Grey Callout Banner (`Key Discussion Principle` + `SYSTEM WORKFLOW` pill chain), exact match to Reference Slide 17!
  * **Table Rows (`Component` | `Verified Function & Measured Result`)**:
    1. `Route PIN Engine` | Allocates 3-digit (`100–999`) & Senior 2-digit (`10–99`) PINs atomically; 0 collisions via `SKIP LOCKED`.
    2. `Conductor ETM App` | `<50ms` local Room lookup, `<1.5s` keypad boarding, 2-tap cash tickets, Dynamic UPI QR & Soundbox.
    3. `Offline Sync Chaos Test` | Simulated 20-min blackout: 20 cash + 15 PIN validations (35 events) synced with **100% deduplication**.
    4. `E2E Corridor Lifecycle` | Verified Citizen Booking ➔ Bus 101 Board ➔ Bus 102 `ALREADY_BOARDED` Reject ➔ On-Bus UPI ➔ Complete.
    5. `Sensorless Occupancy` | Accurate stop-segment headcount (🟢/🟡/🔴) & auto-alighting via 35m PostGIS geofences (`0` APC sensors).
    6. `Student Pass & SOS Mesh` | Dual-document KYC approval, rotating ring pass, and `<2s` WebSocket SOS broadcast + Flying Squad alert.
    7. `Regression & Load SLA` | **73 / 73 Pytest Cases Passed (100%)** • **837.1 req/s** throughput • **47.05 ms p95 latency** (`<150ms` SLA).
  * **Bottom Highlight Banner**:
    * `Key Discussion Principle`: *"Sensorless mathematics saves ₹1.5 Lakhs per bus in hardware — while offline-first Room caching guarantees cellular blackouts never halt boarding."*
    * `SYSTEM WORKFLOW`: `Citizen Books (PIN)` ➔ `Route Manifest` ➔ `1.5s Keypad Punch` ➔ `Bus Bound` ➔ `Live Occupancy` ➔ `Offline Dedupe Sync` ➔ `Geofence Complete`.

#### 🎙️ Script — Speaker 4 (Slide 17):
> *"Thank you **[Speaker 3]**. Let's review our verified engineering **Results**. Across 11 automated test suites, all **73 backend unit, integration, and chaos tests passed with 100% success**. Our end-to-end corridor test verified single-bus binding and anti-passback rejection on sibling buses. Our chaos resilience test simulated a 20-minute cellular blackout across 35 offline tickets and PIN boardings, proving zero duplicates on reconnect via `client_event_id`. And our asynchronous load benchmark sustained **837 requests per second with a p95 latency of 47.05 milliseconds**, beating our 150-millisecond SLA by over 3x."*

---

### SLIDE 18 — `11. Prototype Demonstration (Part 1: Municipal OCC Web Portal)`
* **Speaker**: **Speaker 4**
* **Visual Layout**: 2×2 Screenshot Grid OR 1 Large Main Screenshot (`Live Fleet Radar`) + 2 Side Callouts (`Route Dispatch Optimizer` & `Student Pass KYC Queue` / `3-Way Revenue Audit`).
* **EXACT How-To-Capture Instructions (Zero Fake Data!)**:
  1. Start Backend: `cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000`
  2. Start Portal: `cd web/admin-portal; npm run dev`
  3. Open **`http://localhost:5173`** and capture **4 crisp screenshots** (use `Win + Shift + S`):
     * **Screenshot 18A**: `/radar` — **Live Fleet Radar** showing real ESRI Dark Canvas map of Nashik (`19.9975, 73.7882`), Route 12 polyline & stops, real DB metrics, and clean watermark-free tiles.
     * **Screenshot 18B**: `/dispatch` — **Route Dispatch & Surge Optimizer** showing Route 166 Trimbakeshwar surge alert + Headway reduction (`22.0 min -> 7.5 min`).
     * **Screenshot 18C**: `/passes` — **Student Pass Verification Queue** showing Dual-Doc inspection (College Bonafide + Student ID Front/Back) & 1-click Approve.
     * **Screenshot 18D**: `/revenue` — **3-Way ETM & UPI Revenue Reconciliation** showing Citizen App UPI, Conductor ETM QR, and Cash Depot Vault audit.

#### 🎙️ Script — Speaker 4 (Slide 18):
> *"Moving to our **Prototype Demonstration**, here is the live **Municipal OCC Web Portal** built with React and TypeScript. On the **Live Fleet Radar**, dispatchers monitor Nashik corridors on an interactive ESRI Dark GIS map wired directly to our FastAPI database, alongside **Surge Injection Controls**, the **Dual-Document Student Pass KYC Queue**, and **3-Way Revenue Reconciliation** across App UPI, ETM QR, and cash vaults."*

---

### SLIDE 19 — `11. Prototype Demonstration (Part 2: Citizen App & Conductor ETM Handheld)`
* **Speaker**: **Speaker 4**
* **Visual Layout**: **4 Clean Side-by-Side Phone Frames** with bold captions below each screen (matching Reference Slide 19's phone trio layout!):
  * **Screenshot 19A (Citizen Home & Radar)**: Open `apps/citizen-android` in Android Studio Emulator $\rightarrow$ Capture **Multi-Hub Home Screen** & **Route 12 Radar** showing live seat tiers (🟢🟡🔴).
  * **Screenshot 19B (Citizen Active Travel PIN)**: Book a Route 12 ticket $\rightarrow$ Capture **Active PIN Screen** showing big `142` (or Senior 2-digit `42`) + `⚡ SIMULATE STEP` stop progress tracker.
  * **Screenshot 19C (Citizen Student Pass / HubConnect)**: Capture **Student Pass Screen** showing the **Rotating Rainbow Security Ring** (screenshot tamper deterrent) + QR toggle.
  * **Screenshot 19D (Conductor ETM Keypad POS)**: Open `apps/conductor-etm` in Android Studio Emulator $\rightarrow$ Capture **Conductor ETM Main Screen** showing the large **3×4 Numeric Keypad**, Route/Occupancy header, 2-Tap Cash Sheet, and Dynamic UPI QR mode.

#### 🎙️ Script — Speaker 4 (Slide 19):
> *"On the mobile edge, we built **two dedicated native Android applications**. From left to right: the **Citizen App** provides Multi-Hub discovery and Route 12 live crowd radar; booking generates the hero **3-Digit Travel PIN Card** valid on any bus along the corridor; the **Student Pass** features a GPU-animated rotating security ring to prevent static screenshot fraud; and finally, our **Conductor ETM POS App** provides a high-contrast 3×4 keypad, offline Room lookup, Dynamic UPI QR, and 2-tap cash ticketing."*

---

### SLIDE 20 — `11. Prototype Demonstration (Part 3: Backend API, Load Benchmark & DevOps)`
* **Speaker**: **Speaker 4**
* **Visual Layout**: Left Column (2 Terminal/JSON Black Cards) + Right Column (Swagger OpenAPI UI Screenshot), exact match to Reference Slide 20!
  * **Screenshot 20A (Top Left Terminal Card — Load SLA & Pytest Proof)**: Run:
    ```powershell
    cd backend
    .\.venv\Scripts\python.exe scripts/run_load_benchmark.py
    .\.venv\Scripts\pytest tests/test_e2e_corridor_lifecycle.py tests/test_conductor_offline_chaos.py -v
    ```
    Take a clean terminal screenshot showing `Throughput: 837.1 req/s`, `p95 Latency: 47.05 ms (SLA Target: < 150 ms)`, and `PASSED`.
  * **Screenshot 20B (Bottom Left JSON Card — Live Health Endpoint)**: Open `http://localhost:8000/api/v1/health` in browser or `curl` and capture JSON output (`"status": "healthy"`).
  * **Screenshot 20C (Right Column — FastAPI Swagger OpenAPI Docs)**: Open `http://localhost:8000/api/v1/docs` and capture the full endpoint catalog (`/auth`, `/tickets`, `/conductor`, `/gps`, `/passes`, `/sos`, `/admin`).

#### 🎙️ Script — Speaker 4 (Slide 20):
> *"Finally, on the backend and DevOps plane, here is our FastAPI Swagger OpenAPI surface exposing over 35 documented REST and WebSocket endpoints, our `/api/v1/health` database connectivity check, and our verified benchmark terminal output confirming **47.05 millisecond p95 latency** alongside passing end-to-end and offline chaos tests."*

---

### SLIDE 21 — `12. Conclusion`
* **Speaker**: **Speaker 4**
* **Visual Layout**: Top 2-line intro + `KEY CONTRIBUTION — DESIGNED AROUND:` + **6 Rounded Contribution Pills (3×2 grid)** + **Bottom Pale-Red Quote & Final Statement Card** (exact match to Reference Slide 21!).
  * **Top Lead**: *"Urban bus networks suffer from vehicle-locked ticketing, slow QR boarding, and blind crowd levels. CitiLink resolves these bottlenecks with a sensorless, offline-first corridor architecture."*
  * **6 Contribution Pills**:
    * `Route-Flexible 3-Digit PINs` | `Sub-Second ETM Keypad` | `Sensorless Segment Occupancy`
    * `Offline-First Room Sync` | `PostGIS 35m Geofencing` | `3-Way Revenue & SOS OCC`
  * **Bottom Pale-Red Callout Card**:
    * Quote (Bold Red): **“When buses run in corridors, tickets shouldn't lock to one vehicle — and when cellular drops, transit must never stop.”**
    * Final Statement (Dark Navy): *"CitiLink demonstrates how software-defined PIN pooling, edge Room synchronization, and PostGIS spatial automation deliver enterprise-grade fleet intelligence without costly onboard APC hardware."*

#### 🎙️ Script — Speaker 4 (Slide 21):
> *"To conclude, CitiLink transforms how commuters, conductors, and municipal transit authorities interact. Across our six core contributions—route-flexible PINs, sub-second ETM boarding, sensorless occupancy math, offline-first synchronization, PostGIS geofencing, and 3-way revenue & SOS oversight—our guiding principle stands clear: **when buses run in corridors, tickets shouldn't lock to one vehicle, and when cellular drops, transit must never stop.**"*

---

### SLIDE 22 — `13. Future Scope`
* **Speaker**: **Speaker 4**
* **Visual Layout**: **5-Stage Alternating Polygon Milestone Timeline** (Triangle 1 ➔ Square 2 ➔ Pentagon 3 ➔ Hexagon 4 ➔ Heptagon 5, matching Reference Slide 22!).
  1. **Polygon 1 (`V1 Foundation — Complete`)**: Route PIN engine, Citizen & ETM Android apps, PostGIS backend, OCC Web Portal, 73 tests & Docker Prod ready.
  2. **Polygon 2 (`Live NPCI UPI & Hardware`)**: Live bank Razorpay/NPCI settlement webhooks & integration with existing bus OBU GPS modems + thermal printers.
  3. **Polygon 3 (`NCMC NFC & ONDC Mobility`)**: Tap-to-pay National Common Mobility Card (NCMC) & open-network intercity discoverability via ONDC.
  4. **Polygon 4 (`AI Surge & Headway ML`)**: Predictive demand modeling for festivals like Shravan/Kumbh Mela and automated bus-bunching mitigation.
  5. **Polygon 5 (`Multi-City Transit Grid`)**: Turnkey SaaS deployment across Nashik NMPML and tier-2 municipal transport corporations across India.

#### 📐 Mermaid Code (Slide 22 — Future Scope Roadmap):
```mermaid
flowchart LR
    M1["1. V1 Foundation<br/>(COMPLETE)<br/>PIN Engine, Apps, OCC,<br/>Docker & 73 Tests"] --> M2["2. Live Payments & OBU<br/>Direct NPCI Webhooks &<br/>Thermal ETM Printers"]
    M2 --> M3["3. NCMC & ONDC<br/>NFC Smart Card Tap &<br/>Open Mobility Network"]
    M3 --> M4["4. AI Surge Prediction<br/>ML Peak Headway &<br/>Kumbh/Shravan Forecast"]
    M4 --> M5["5. Multi-City Scale<br/>SaaS Grid for Tier-2<br/>Municipal Fleets"]

    style M1 fill:#eef4ff,stroke:#3b82f6,color:#0f2d4a
    style M2 fill:#e0f2fe,stroke:#0284c7,color:#0f2d4a
    style M3 fill:#fef3c7,stroke:#d97706,color:#0f2d4a
    style M4 fill:#fee2e2,stroke:#dc2626,color:#0f2d4a
    style M5 fill:#ffe4e6,stroke:#e11d48,color:#0f2d4a
```

#### 🎙️ Script — Speaker 4 (Slide 22):
> *"Looking ahead at our **Future Scope**, building upon our complete V1 foundation, Phase 2 integrates live NPCI settlement webhooks and onboard OBU hardware; Phase 3 adds NCMC NFC tap-to-pay and ONDC open-network support; Phase 4 introduces ML demand forecasting for peak events like Shravan and Nashik Kumbh Mela; and Phase 5 scales the architecture into a multi-tenant grid for municipal fleets nationwide."*

---

### SLIDE 23 — `14. References`
* **Speaker**: **Speaker 4**
* **Visual Layout**: **6 Horizontal Full-Width Pill Cards** with red document icon on the left (matching Reference Slide 23):
  1. `Tiwari, G., & Jain, D. — "Intelligent Public Transport Systems & Bus Rapid Transit Operations," Transportation Research Record (TRB).`
  2. `FastAPI Documentation — High-Performance Asynchronous Python Web Framework (tiangolo/fastapi) & SQLAlchemy 2.0 Async ORM.`
  3. `PostgreSQL 16 & PostGIS 3.4 Spatial Reference — Geography Types, GiST Indexing & Radial Geofencing (ST_DWithin).`
  4. `Android Developers Documentation — Jetpack Compose Material 3, Room SQLite Persistence, WorkManager & CameraX.`
  5. `Kleppmann, M. — "Designing Data-Intensive Applications" (Idempotent Event Logs, Row-Level Locking SKIP LOCKED & Distributed Sync).`
  6. `Nashik Mahanagar Parivahan Mahamandal Ltd. (NMPML / CitiLink) — Route Corridors, Stage Fare Tariff Structure & Hub Topology.`

#### 🎙️ Script — Speaker 4 (Slide 23):
> *"Our system design draws upon established research and official technical specifications across FastAPI, PostGIS spatial engineering, Android offline persistence patterns, distributed idempotent sync design, and Nashik NMPML corridor tariffs."*

---

### SLIDE 24 — `THANK YOU`
* **Speaker**: **Speaker 4** (Joined by all 4 members for Q&A)
* **Visual Layout**: Clean white canvas + Top College Header + Centered Large Navy `THANK YOU` + Red `CITILINK` + Subtitle `Smart Public Transit • Route-Flexible Ticketing • Sensorless Live Occupancy` (exact match to Reference Slide 24!).

#### 🎙️ Script — Speaker 4 (Slide 24):
> *"Thank you for your time and attention. Our complete CitiLink system—Citizen App, Conductor ETM, FastAPI + PostGIS backend, and Municipal OCC Portal—is ready for your inspection. We are now happy to answer any questions."*

---

## 🛠️ 4. Standalone Diagram Export Guide (`mermaid.live`)

To achieve the razor-sharp vector look seen in the reference deck:
1. Open **[https://mermaid.live](https://mermaid.live)** in your browser.
2. Paste any Mermaid code block from this document (Slides 3, 4, 7, 8, 9, 10, 11, 12, 13, 14, 22).
3. Under **Actions**, click **PNG** (set scale to `3x` or transparent background) OR download **SVG** (`PowerPoint 2019+/365` imports SVGs natively without ever pixelating!).
4. Drop the exported SVG/PNG straight into its slide's white card container.

> **PowerPoint Pro Tip for Slide 7 (Architecture) & Slide 8 (Methodology)**: If you want them to look *extra* polished like a graphic designer made them, use native PowerPoint shapes (`Pentagon/Chevron` arrows for Slide 8, 5 rounded pastel boxes for Slide 7) with crisp icons from `Flaticon` or `Material Symbols`, using the Mermaid diagrams here as your exact blueprint! For **DFDs (Slides 9–10)** and **UML Diagrams (Slides 11–14)**, directly inserting the exported Mermaid SVGs is clean, standard, and exact.

---

## ⚔️ 5. Jury Cross-Examination Q&A Division (4 Members)

If the panel asks questions, route them immediately by domain owner so the whole team shines:

* **If asked about Problem, Transit Domain or HubConnect ➔ Speaker 1 answers:**
  * *"Why 3-digit PINs instead of QR?"* — Optical QR fails in dim, crowded moving buses (15–30s dwell time). Spoken 3-digit PIN + 3×4 keypad validates in `<1.5s` (80% faster), with QR still retained as backup.
  * *"Why Senior 2-digit PINs?"* — Elderly commuters struggle to read small screens or remember long booking IDs; our dedicated `10–99` pool lets seniors memorize two digits effortlessly.
* **If asked about Architecture, PIN Concurrency or Offline Sync ➔ Speaker 2 answers:**
  * *"How do you prevent two people getting the same PIN on a route?"* — PostgreSQL row-level locking (`SELECT FOR UPDATE SKIP LOCKED`) + partial unique index `uq_active_route_pin` where `is_active = TRUE`.
  * *"What happens in cellular dead zones?"* — ETM caches active corridor manifests in Room SQLite (`<50ms` lookup), logs offline tickets with unique UUID `client_event_id`, and WorkManager idempotently deduplicates on reconnect (proven 100% deduplication over 35 offline events).
* **If asked about Database Models, Geofencing or Occupancy Math ➔ Speaker 3 answers:**
  * *"How do you know seat count without IR cameras?"* — Sensorless segment math: $\text{Occupancy}(S_k \rightarrow S_{k+1}) = \sum \text{Boarded Digital Pax} + \sum \text{Active Cash Pax}$ where $S_{\text{origin}} \le k < S_{\text{dest}}$. PostGIS `35m` radial geofencing auto-completes tickets at destination stops, saving ~₹1.5L/bus.
  * *"What about No-Show passengers?"* — Our background No-Show daemon detects when all active corridor buses pass the boarding stop by `+2` stops, marking the ticket `NO_SHOW` and recycling the PIN back into the corridor pool.
* **If asked about Testing, Web Dashboard, Performance or Security ➔ Speaker 4 answers:**
  * *"How did you verify scale & reliability?"* — All 73 automated tests pass (including full corridor anti-passback & 20-min blackout chaos test), load benchmark hits **837.1 req/s** at **47.05 ms p95 latency** (SLA `<150 ms`), and multi-stage Docker + GitHub Actions CI automates every build.
  * *"How do you stop fake Student Pass screenshots?"* — Dynamic GPU-animated rotating rainbow security ring on `StudentPassScreen.kt` + live countdown clock + cryptographic pass status verification.
