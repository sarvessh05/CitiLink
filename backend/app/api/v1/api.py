from fastapi import APIRouter
from app.api.v1.endpoints import (
    admin_passes,
    admin_portal,
    auth,
    conductor_etm,
    corridor,
    gps,
    health,
    passes,
    routes,
    sos,
    tickets,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["User Profiles & KYC"])
api_router.include_router(corridor.router, prefix="/corridor", tags=["Corridor PIN Subsystem"])
api_router.include_router(tickets.router, prefix="/tickets", tags=["Digital Ticketing & Booking"])
api_router.include_router(conductor_etm.router, prefix="/conductor", tags=["Conductor ETM"])
api_router.include_router(passes.router, prefix="/passes", tags=["Transit Passes & Student Concessions"])
api_router.include_router(admin_passes.router, prefix="/admin/passes", tags=["Admin Transit Pass Review"])
api_router.include_router(admin_portal.router, prefix="/admin", tags=["Admin Portal & Fleet Management"])
api_router.include_router(gps.router, prefix="/gps", tags=["Real-Time GPS Telemetry & Geofencing"])
api_router.include_router(routes.router, prefix="/routes", tags=["Routes & Live Corridor Streaming"])
api_router.include_router(sos.router, prefix="/sos", tags=["Emergency SOS Distress Dispatch"])
