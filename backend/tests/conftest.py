import pytest
import sys
from pathlib import Path
from typing import AsyncGenerator
import httpx
from httpx import ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Ensure backend root is on sys.path
backend_root = Path(__file__).resolve().parent.parent
if str(backend_root) not in sys.path:
    sys.path.insert(0, str(backend_root))

from sqlalchemy import event
from app.main import app
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User, ConductorProfile
from app.models.pass_and_sos import TransitPass, FavoriteRoute, EmergencySosAlert
from app.models.transit import Stop, Route, RouteStop, Bus, TripRun
from app.models.ticketing import Ticket, PinAllocation, BoardingEvent, BusGpsLog
from app.services.cache_service import cache_service

TEST_TABLES = [
    User.__table__,
    ConductorProfile.__table__,
    Stop.__table__,
    Route.__table__,
    RouteStop.__table__,
    Bus.__table__,
    TripRun.__table__,
    TransitPass.__table__,
    FavoriteRoute.__table__,
    EmergencySosAlert.__table__,
    Ticket.__table__,
    PinAllocation.__table__,
    BoardingEvent.__table__,
    BusGpsLog.__table__,
]

test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    echo=False,
    future=True,
)

@event.listens_for(test_engine.sync_engine, "connect")
def register_sqlite_spatial_dummies(dbapi_connection, connection_record):
    def dummy_func(*args):
        return 1
    dbapi_connection.create_function("RecoverGeometryColumn", -1, dummy_func)
    dbapi_connection.create_function("InitSpatialMetaData", -1, dummy_func)
    dbapi_connection.create_function("DiscardGeometryColumn", -1, dummy_func)
    dbapi_connection.create_function("CreateSpatialIndex", -1, dummy_func)
    dbapi_connection.create_function("DisableSpatialIndex", -1, dummy_func)
    dbapi_connection.create_function("CheckSpatialIndex", -1, dummy_func)

    dummy_geom_bytes = b'\x01\x01\x00\x00 \xe6\x10\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'

    def ewkb_converter(*args):
        if not args or args[0] is None:
            return None
        val = args[0]
        try:
            s = val.decode("utf-8") if isinstance(val, bytes) else str(val)
            raw = s.split(";")[-1] if ";" in s else s
            import shapely.wkt
            import shapely.wkb
            pt = shapely.wkt.loads(raw)
            return shapely.wkb.dumps(pt, srid=4326)
        except Exception:
            return dummy_geom_bytes

    dbapi_connection.create_function("GeomFromEWKT", -1, lambda *args: args[0] if args else None)
    dbapi_connection.create_function("GeomFromText", -1, lambda *args: args[0] if args else None)
    dbapi_connection.create_function("AsEWKT", -1, lambda *args: args[0] if args else None)
    dbapi_connection.create_function("AsEWKB", -1, ewkb_converter)
    dbapi_connection.create_function("AsBinary", -1, ewkb_converter)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
async def init_test_db():
    """Initializes in-memory tables before each test and resets cache state."""
    cache_service.clear_memory_cache()
    async with test_engine.begin() as conn:
        await conn.run_sync(User.metadata.drop_all, tables=TEST_TABLES)
        await conn.run_sync(User.metadata.create_all, tables=TEST_TABLES)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(User.metadata.drop_all, tables=TEST_TABLES)


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        yield session


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Async test client fixture with overridden database session."""
    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def sync_test_client():
    """Synchronous TestClient fixture supporting WebSocket testing with overridden in-memory DB."""
    from starlette.testclient import TestClient

    async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()
