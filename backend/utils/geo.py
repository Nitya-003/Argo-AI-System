"""Geospatial distance and drift ETA calculations."""

import math


EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two coordinates in kilometers."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_KM * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def estimate_eta_hours(distance_km: float, drift_speed_knots: float = 0.5) -> float:
    """Estimate travel time in hours given distance (km) and drift speed (knots)."""
    if drift_speed_knots <= 0:
        return 0.0
    speed_kmh = drift_speed_knots * 1.852
    return round(distance_km / speed_kmh, 2)
