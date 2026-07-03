import hashlib

# Predefined coordinates for common demo locations
CITY_COORDINATES = {
    "ahmedabad": {"lat": 23.0225, "lon": 72.5714},
    "miami": {"lat": 25.7617, "lon": -80.1918},
    "new york": {"lat": 40.7128, "lon": -74.0060},
    "san warning": {"lat": 37.7749, "lon": -122.4194},
    "san francisco": {"lat": 37.7749, "lon": -122.4194},
    "tokyo": {"lat": 35.6762, "lon": 139.6503},
    "london": {"lat": 51.5074, "lon": -0.1278},
    "delhi": {"lat": 28.6139, "lon": 77.2090},
    "mumbai": {"lat": 19.0760, "lon": 72.8777},
    "gandhinagar": {"lat": 23.2156, "lon": 72.6369},
    "baroda": {"lat": 22.3072, "lon": 73.1812},
    "vadodara": {"lat": 22.3072, "lon": 73.1812},
    "surat": {"lat": 21.1702, "lon": 72.8311},
    "rajkot": {"lat": 22.3039, "lon": 70.8022},
}

def get_coordinates(location: str) -> dict:
    """Returns approximate lat/lon for a location name."""
    if not location or not isinstance(location, str):
        return {"lat": 23.0225, "lon": 72.5714}
        
    loc_clean = location.strip().lower()
    
    # Try direct lookup
    for city, coords in CITY_COORDINATES.items():
        if city in loc_clean:
            return coords
            
    # Deterministic fallback using hash of location name
    h = int(hashlib.md5(loc_clean.encode('utf-8')).hexdigest(), 16)
    # Generate coordinates centered around a reasonable area
    lat = 23.0225 + ((h % 200) - 100) / 1000.0  # up to 0.1 degree offset
    lon = 72.5714 + (((h >> 8) % 200) - 100) / 1000.0
    return {"lat": lat, "lon": lon}
