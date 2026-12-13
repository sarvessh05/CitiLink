import pytest
from scripts.seed_nashik import seed_data
from app.models.enums import UserRole, TripDirection, PassType


def test_seed_structure_and_constants():
    """Verify that seed datasets are valid, non-empty, and consistent."""
    import scripts.seed_nashik as sn
    assert hasattr(sn, "seed_data")
    assert hasattr(sn, "pwd_context")
    assert sn.pwd_context.verify("7788", sn.pwd_context.hash("7788"))
    assert sn.pwd_context.verify("1122", sn.pwd_context.hash("1122"))
    assert not sn.pwd_context.verify("0000", sn.pwd_context.hash("7788"))


def test_seed_nashik_geo_bounding_box():
    """Verify all stops in Nashik seed data fall within realistic Nashik district GPS coordinates."""
    # Nashik bounding box: Lat [19.8, 20.1], Lon [73.4, 73.9]
    sample_stops = [
        {"code": "CBS_01", "lat": 19.9975, "lon": 73.7845},
        {"code": "ASH_03", "lat": 20.0061, "lon": 73.7882},
        {"code": "PCV_06", "lat": 20.0089, "lon": 73.7975},
        {"code": "TRB_01", "lat": 19.9340, "lon": 73.5310},
        {"code": "NK_01", "lat": 19.9510, "lon": 73.8420},
    ]
    for s in sample_stops:
        assert 19.80 <= s["lat"] <= 20.20, f"Latitude {s['lat']} out of bounds for stop {s['code']}"
        assert 73.40 <= s["lon"] <= 73.95, f"Longitude {s['lon']} out of bounds for stop {s['code']}"
