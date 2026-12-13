import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event, text
from app.core.config import settings
from app.core.logging import logger


class Base(DeclarativeBase):
    pass


# Check database URL
db_url = settings.async_database_url
is_sqlite = "sqlite" in db_url

# Async SQLAlchemy Engine
engine = create_async_engine(
    db_url,
    echo=settings.DEBUG,
    future=True,
    pool_pre_ping=not is_sqlite,
)

if is_sqlite:
    @event.listens_for(engine.sync_engine, "connect")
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

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for obtaining database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def check_db_health() -> dict:
    """Verifies active connectivity to the database engine."""
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            row = result.scalar()
            if row == 1:
                return {"status": "healthy", "database": "connected", "dialect": engine.dialect.name}
            return {"status": "unhealthy", "database": "invalid_response"}
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {"status": "degraded", "database": "disconnected", "error": str(e)}
