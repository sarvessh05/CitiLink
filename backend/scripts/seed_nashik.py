"""Nashik Transit Network Seeder Script (scripts/seed_nashik.py)

Populates the CitiLink database with real-world Nashik transit corridors:
1. Route 12: CBS ➔ Ashok Stambh ➔ Ravivar Karanja ➔ Panchavati ➔ Nimani
2. Route 166: CBS ➔ Gangapur ➔ Satpur ➔ Anjaneri ➔ Trimbakeshwar Jyotirlinga (Spiritual Hotpick)
3. Route 201: CBS ➔ Mumbai Naka ➔ Dwarka Circle ➔ Nashik Road Railway Station (HubConnect Corridor)
4. 6 Electric and Diesel Buses
5. Admin, Conductors, Standard Citizen, and Senior Citizen (60+ KYC) Profiles
6. Active TripRuns, Student Monthly Passes, and Saved Favorite Routes
"""

import asyncio
import os
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from geoalchemy2.elements import WKTElement
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parents[1]
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.core.database import AsyncSessionLocal, engine
from app.models.enums import (
    PassStatus,
    PassType,
    PassengerType,
    PaymentStatus,
    PinStatus,
    TicketStatus,
    TicketType,
    TripDirection,
    TripStatus,
    UserRole,
)
from app.models.pass_and_sos import FavoriteRoute, TransitPass
from app.models.ticketing import PinAllocation, Ticket
from app.models.transit import Bus, Route, RouteStop, Stop, TripRun
from app.models.user import ConductorProfile, User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed_data(session: AsyncSession) -> dict:
    print("🌱 Starting CitiLink Nashik transit network seeding...")

    # 1. SEED STOPS
    stops_data = [
        # Route 12 Corridor Stops
        {"code": "CBS_01", "name": "New CBS Takkar Bazaar", "name_local": "नवीन सीबीएस", "lat": 19.9975, "lon": 73.7845, "terminal": "CBS West Terminal", "stand": "Stand 3 (City Bus)"},
        {"code": "CND_02", "name": "Canada Corner", "name_local": "कॅनडा कॉर्नर", "lat": 20.0012, "lon": 73.7810, "terminal": "Sharanpur Road", "stand": "Platform 1"},
        {"code": "ASH_03", "name": "Ashok Stambh", "name_local": "अशोक स्तंभ", "lat": 20.0061, "lon": 73.7882, "terminal": "Downtown North", "stand": "Platform A"},
        {"code": "RVK_04", "name": "Ravivar Karanja (RK)", "name_local": "रविवार कारंजा", "lat": 20.0048, "lon": 73.7915, "terminal": "Old Market Central", "stand": "Stand 1"},
        {"code": "MLG_05", "name": "Malegaon Stand", "name_local": "मालेगाव स्टँड", "lat": 20.0070, "lon": 73.7942, "terminal": "Panchavati Entrance", "stand": "Stand 2"},
        {"code": "PCV_06", "name": "Panchavati Karanja", "name_local": "पंचवटी कारंजा", "lat": 20.0089, "lon": 73.7975, "terminal": "Godavari Ghat Zone", "stand": "Stand 1 (Temple Stand)"},
        {"code": "KLR_07", "name": "Sita Gufa / Kalaram Mandir", "name_local": "काळाराम मंदिर / सीता गुंफा", "lat": 20.0102, "lon": 73.8010, "terminal": "Heritage Zone", "stand": "Platform 2"},
        {"code": "NMN_08", "name": "Nimani Bus Station", "name_local": "निमाणी बस स्थानक", "lat": 20.0125, "lon": 73.8035, "terminal": "Panchavati Terminal", "stand": "Platform B"},
        
        # Route 166 (Trimbakeshwar Spiritual Corridor) Extra Stops
        {"code": "GNG_01", "name": "Gangapur Naka", "name_local": "गंगापूर नाका", "lat": 20.0150, "lon": 73.7650, "terminal": "Gangapur Route", "stand": "West Stand"},
        {"code": "STP_01", "name": "Satpur MIDC Gate", "name_local": "सातपूर एमआयडीसी", "lat": 19.9880, "lon": 73.7310, "terminal": "Industrial Hub", "stand": "Main Gate Stand"},
        {"code": "ANJ_01", "name": "Anjaneri Hill (Hanuman Birthplace)", "name_local": "अंजनेरी टेकडी", "lat": 19.9320, "lon": 73.5850, "terminal": "Pilgrim Rest", "stand": "Hill Base Platform"},
        {"code": "TRB_01", "name": "Trimbakeshwar Jyotirlinga Bus Stand", "name_local": "त्र्यंबकेश्वर ज्योतिर्लिंग", "lat": 19.9340, "lon": 73.5310, "terminal": "Trimbak Central Terminal", "stand": "Stand 1 (Mandir Gate)"},

        # Route 201 (Nashik Road Railway HubConnect Corridor) Extra Stops
        {"code": "MBN_01", "name": "Mumbai Naka Circle", "name_local": "मुंबई नाका", "lat": 19.9840, "lon": 73.7820, "terminal": "Highway Junction", "stand": "Stand A"},
        {"code": "DWK_01", "name": "Dwarka Circle", "name_local": "द्वारका सर्कल", "lat": 19.9810, "lon": 73.8015, "terminal": "Dwarka Intercity Point", "stand": "Platform 2"},
        {"code": "BYT_01", "name": "Bytco Point", "name_local": "बिटको पॉईंट", "lat": 19.9560, "lon": 73.8340, "terminal": "Nashik Road Market", "stand": "Stand 1"},
        {"code": "NK_01", "name": "Nashik Road Railway Station Terminal", "name_local": "नाशिक रोड रेल्वे स्टेशन", "lat": 19.9510, "lon": 73.8420, "terminal": "Railway Station West Gate", "stand": "Stand 1 (Platform 1 Exit)"},
    ]

    stops_map = {}
    for item in stops_data:
        stop = Stop(
            code=item["code"],
            name=item["name"],
            name_local=item["name_local"],
            coordinates=WKTElement(f"POINT({item['lon']} {item['lat']})", srid=4326),
            terminal_name=item["terminal"],
            stand_label=item["stand"],
            geofence_radius_meters=35,
            is_active=True,
        )
        session.add(stop)
        stops_map[item["code"]] = stop

    await session.flush()
    print(f"  ✓ Seeded {len(stops_map)} transit stops across Nashik.")

    # 2. SEED ROUTES
    route_12 = Route(
        route_number="Route 12",
        name="CBS ➔ Panchavati / Nimani Express",
        direction=TripDirection.UP,
        corridor_code="CORRIDOR_12",
        base_fare=10.00,
        fare_per_km=2.50,
        is_active=True,
    )
    route_166 = Route(
        route_number="Route 166",
        name="CBS ➔ Trimbakeshwar Jyotirlinga Darshan Express",
        direction=TripDirection.UP,
        corridor_code="CORRIDOR_166",
        base_fare=15.00,
        fare_per_km=3.00,
        is_active=True,
    )
    route_201 = Route(
        route_number="Route 201",
        name="CBS ➔ Dwarka Circle ➔ Nashik Road Railway Station",
        direction=TripDirection.UP,
        corridor_code="CORRIDOR_201",
        base_fare=10.00,
        fare_per_km=2.50,
        is_active=True,
    )
    session.add_all([route_12, route_166, route_201])
    await session.flush()
    print("  ✓ Seeded 3 core corridors (Route 12, Route 166 Spiritual, Route 201 Station).")

    # 3. SEED ROUTE STOPS
    # Route 12: CBS ➔ Nimani (8 stops)
    r12_stops_seq = [
        ("CBS_01", 0.0, 10.0),
        ("CND_02", 0.8, 10.0),
        ("ASH_03", 1.8, 15.0),
        ("RVK_04", 2.6, 15.0),
        ("MLG_05", 3.2, 15.0),
        ("PCV_06", 4.1, 20.0),
        ("KLR_07", 4.8, 20.0),
        ("NMN_08", 5.6, 20.0),
    ]
    for idx, (code, dist, fare) in enumerate(r12_stops_seq, start=1):
        session.add(
            RouteStop(
                route_id=route_12.id,
                stop_id=stops_map[code].id,
                sequence_order=idx,
                distance_from_origin_km=dist,
                stage_fare_inr=fare,
            )
        )

    # Route 166: CBS ➔ Trimbakeshwar (5 stops)
    r166_stops_seq = [
        ("CBS_01", 0.0, 15.0),
        ("GNG_01", 3.2, 20.0),
        ("STP_01", 7.5, 30.0),
        ("ANJ_01", 21.0, 45.0),
        ("TRB_01", 28.5, 55.0),
    ]
    for idx, (code, dist, fare) in enumerate(r166_stops_seq, start=1):
        session.add(
            RouteStop(
                route_id=route_166.id,
                stop_id=stops_map[code].id,
                sequence_order=idx,
                distance_from_origin_km=dist,
                stage_fare_inr=fare,
            )
        )

    # Route 201: CBS ➔ Nashik Road Railway Station (5 stops)
    r201_stops_seq = [
        ("CBS_01", 0.0, 10.0),
        ("MBN_01", 1.8, 10.0),
        ("DWK_01", 3.5, 15.0),
        ("BYT_01", 8.2, 20.0),
        ("NK_01", 10.5, 25.0),
    ]
    for idx, (code, dist, fare) in enumerate(r201_stops_seq, start=1):
        session.add(
            RouteStop(
                route_id=route_201.id,
                stop_id=stops_map[code].id,
                sequence_order=idx,
                distance_from_origin_km=dist,
                stage_fare_inr=fare,
            )
        )

    await session.flush()
    print("  ✓ Seeded sequential RouteStops and stage fare matrices.")

    # 4. SEED BUS FLEET (6 Vehicles)
    buses_data = [
        {"reg": "MH-15-GV-0101", "fleet": "Bus #101", "seated": 40, "standing": 20, "electric": True, "imei": "IMEI_NASHIK_101"},
        {"reg": "MH-15-GV-0102", "fleet": "Bus #102", "seated": 42, "standing": 20, "electric": False, "imei": "IMEI_NASHIK_102"},
        {"reg": "MH-15-GV-0103", "fleet": "Bus #103", "seated": 40, "standing": 20, "electric": True, "imei": "IMEI_NASHIK_103"},
        {"reg": "MH-15-GV-0104", "fleet": "Bus #104", "seated": 45, "standing": 25, "electric": False, "imei": "IMEI_NASHIK_104"},
        {"reg": "MH-15-GV-0105", "fleet": "Bus #105", "seated": 40, "standing": 20, "electric": True, "imei": "IMEI_NASHIK_105"},
        {"reg": "MH-15-GV-0106", "fleet": "Bus #106 (Trimbak Spl)", "seated": 50, "standing": 20, "electric": False, "imei": "IMEI_NASHIK_106"},
    ]
    buses_map = {}
    for b in buses_data:
        bus = Bus(
            registration_number=b["reg"],
            fleet_number=b["fleet"],
            seated_capacity=b["seated"],
            standing_capacity=b["standing"],
            is_electric=b["electric"],
            gps_imei=b["imei"],
            is_active=True,
        )
        session.add(bus)
        buses_map[b["fleet"]] = bus

    await session.flush()
    print(f"  ✓ Seeded {len(buses_map)} buses in the municipal fleet.")

    # 5. SEED USERS & PROFILES
    admin_user = User(
        phone_number="+919876543000",
        full_name="Depot General Controller",
        role=UserRole.ADMIN,
        password_hash=pwd_context.hash("Admin@123"),
        is_senior_citizen=False,
        senior_kyc_verified=False,
    )

    conductor_user_1 = User(
        phone_number="+919876543201",
        full_name="Rahul Gavit",
        role=UserRole.CONDUCTOR,
        is_senior_citizen=False,
        senior_kyc_verified=False,
    )
    conductor_user_2 = User(
        phone_number="+919876543202",
        full_name="Sachin More",
        role=UserRole.CONDUCTOR,
        is_senior_citizen=False,
        senior_kyc_verified=False,
    )

    citizen_priya = User(
        phone_number="+919822011223",
        full_name="Priya Shinde",
        role=UserRole.CITIZEN,
        is_senior_citizen=False,
        senior_kyc_verified=False,
    )
    citizen_eknath = User(
        phone_number="+919822099887",
        full_name="Eknathrao Deshmukh",
        role=UserRole.CITIZEN,
        is_senior_citizen=True,
        senior_kyc_verified=True,
    )
    session.add_all([admin_user, conductor_user_1, conductor_user_2, citizen_priya, citizen_eknath])
    await session.flush()

    cond_profile_1 = ConductorProfile(
        user_id=conductor_user_1.id,
        employee_id="EMP-1204",
        depot_name="Takkar Bazaar Central Depot",
        secure_pin_hash=pwd_context.hash("7788"),
        is_active=True,
    )
    cond_profile_2 = ConductorProfile(
        user_id=conductor_user_2.id,
        employee_id="EMP-1205",
        depot_name="Nashik Road Station Depot",
        secure_pin_hash=pwd_context.hash("1122"),
        is_active=True,
    )
    session.add_all([cond_profile_1, cond_profile_2])
    await session.flush()
    print("  ✓ Seeded Admin, Conductors (EMP-1204, EMP-1205), Standard & Senior Citizens.")

    # 6. SEED ACTIVE TRIP RUNS (Route 12 & Route 166)
    trip_101 = TripRun(
        route_id=route_12.id,
        bus_id=buses_map["Bus #101"].id,
        conductor_id=cond_profile_1.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=2,  # Canada Corner
        current_occupancy=24,
        started_at=datetime.utcnow() - timedelta(minutes=14),
    )
    trip_102 = TripRun(
        route_id=route_12.id,
        bus_id=buses_map["Bus #102"].id,
        conductor_id=cond_profile_2.id,
        direction=TripDirection.UP,
        status=TripStatus.RUNNING,
        current_stop_sequence=1,  # CBS West
        current_occupancy=14,
        started_at=datetime.utcnow() - timedelta(minutes=3),
    )
    session.add_all([trip_101, trip_102])
    await session.flush()
    print("  ✓ Seeded active live TripRuns for Bus #101 and Bus #102 on Route 12.")

    # 7. SEED ACTIVE TRAVEL PINS
    ticket_142 = Ticket(
        ticket_number="TCK-20261031-142A",
        user_id=citizen_priya.id,
        route_id=route_12.id,
        from_stop_id=stops_map["CBS_01"].id,
        to_stop_id=stops_map["PCV_06"].id,
        from_stop_sequence=1,
        to_stop_sequence=6,
        passenger_count=1,
        passenger_type=PassengerType.STANDARD,
        ticket_type=TicketType.DIGITAL,
        fare_amount=20.00,
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.PAID,
        allocated_pin="142",
        is_senior_pool=False,
        valid_until=datetime.utcnow() + timedelta(minutes=75),
    )
    session.add(ticket_142)
    await session.flush()

    pin_alloc_142 = PinAllocation(
        route_id=route_12.id,
        ticket_id=ticket_142.id,
        pin="142",
        pool_type=PassengerType.STANDARD,
        status=PinStatus.ACTIVE,
        expires_at=datetime.utcnow() + timedelta(minutes=75),
    )
    session.add(pin_alloc_142)

    # Senior Citizen PIN (2-Digit Pool)
    ticket_42 = Ticket(
        ticket_number="TCK-20261031-042S",
        user_id=citizen_eknath.id,
        route_id=route_12.id,
        from_stop_id=stops_map["CBS_01"].id,
        to_stop_id=stops_map["PCV_06"].id,
        from_stop_sequence=1,
        to_stop_sequence=6,
        passenger_count=1,
        passenger_type=PassengerType.SENIOR,
        ticket_type=TicketType.DIGITAL,
        fare_amount=10.00,  # 50% Senior Concession
        payment_status=PaymentStatus.PAID,
        ticket_status=TicketStatus.PAID,
        allocated_pin="42",
        is_senior_pool=True,
        valid_until=datetime.utcnow() + timedelta(minutes=85),
    )
    session.add(ticket_42)
    await session.flush()

    pin_alloc_42 = PinAllocation(
        route_id=route_12.id,
        ticket_id=ticket_42.id,
        pin="42",
        pool_type=PassengerType.SENIOR,
        status=PinStatus.ACTIVE,
        expires_at=datetime.utcnow() + timedelta(minutes=85),
    )
    session.add(pin_alloc_42)
    print("  ✓ Seeded active Route 12 corridor Travel PINs: Standard '142' and Senior '42'.")

    # 8. SEED STUDENT PASS & FAVORITE ROUTE
    student_pass = TransitPass(
        user_id=citizen_priya.id,
        pass_number="PASS-2026-KTHM-0142",
        pass_type=PassType.STUDENT_CONCESSION,
        institution_name="K.T.H.M. College, Gangapur Road, Nashik",
        status=PassStatus.ACTIVE,
        valid_from=datetime.utcnow() - timedelta(days=5),
        valid_until=datetime.utcnow() + timedelta(days=25),
        price_paid=300.00,
        student_id_url="media/passes/priya_kthm_id.jpg",
        bonafide_url="media/passes/priya_bonafide_2026.pdf",
    )
    fav_route = FavoriteRoute(
        user_id=citizen_priya.id,
        name="Home ➔ K.T.H.M. College",
        route_id=route_12.id,
        from_stop_id=stops_map["CBS_01"].id,
        to_stop_id=stops_map["ASH_03"].id,
    )
    session.add_all([student_pass, fav_route])
    await session.commit()
    print("  ✓ Seeded Priya's verified Student Monthly Pass and Favorite Everyday Route.")

    print("\n✨ All Nashik Transit data seeded successfully!")
    return {
        "stops_count": len(stops_map),
        "routes_count": 3,
        "buses_count": len(buses_map),
        "standard_pin": "142",
        "senior_pin": "42",
    }


async def main():
    async with AsyncSessionLocal() as session:
        await seed_data(session)


if __name__ == "__main__":
    asyncio.run(main())
