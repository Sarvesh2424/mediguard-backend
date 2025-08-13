from geopy.distance import geodesic

# Example pharmacy locations (in a real app, use an external database or API)
PHARMACIES = [
    {"name": "Pharmacy A", "address": "123 Main St", "location": (12.9716, 77.5946)},
    {"name": "Pharmacy B", "address": "456 Market Rd", "location": (12.9352, 77.6245)},
]

def find_nearby_pharmacies(user_lat: float, user_lon: float, radius_km: float = 5):
    user_loc = (user_lat, user_lon)
    nearby = []
    for ph in PHARMACIES:
        dist = geodesic(user_loc, ph["location"]).km
        if dist <= radius_km:
            nearby.append({
                "name": ph["name"],
                "address": ph["address"],
                "distance_km": round(dist, 2)
            })
    return nearby
