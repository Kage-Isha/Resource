"""
Utility functions for calculating real-world distances using routing APIs
"""
import requests
from math import radians, sin, cos, sqrt, atan2
from django.conf import settings
from django.core.cache import cache


def calculate_haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calculate straight-line distance using Haversine formula
    Returns distance in kilometers
    """
    if not all([lat1, lon1, lat2, lon2]):
        return None
    
    R = 6371.0  # Earth radius in km
    
    lat1_rad = radians(lat1)
    lon1_rad = radians(lon1)
    lat2_rad = radians(lat2)
    lon2_rad = radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = sin(dlat / 2)**2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    
    return R * c


def calculate_osrm_distance(lat1, lon1, lat2, lon2):
    """
    Calculate real-world road distance using OpenStreetMap OSRM API
    Free, no API key required
    Returns distance in kilometers
    """
    if not all([lat1, lon1, lat2, lon2]):
        return None
    
    # Create cache key
    cache_key = f"osrm_distance_{lat1}_{lon1}_{lat2}_{lon2}"
    
    # Check cache first (cache for 7 days)
    cached_distance = cache.get(cache_key)
    if cached_distance is not None:
        print(f"DEBUG DISTANCE: Using cached OSRM distance: {cached_distance:.2f}km")
        return cached_distance
    
    try:
        # OSRM Demo Server (for production, consider self-hosting)
        url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}?overview=false"
        print(f"DEBUG DISTANCE: Calling OSRM API: {url}")
        
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('code') == 'Ok' and data.get('routes'):
            # Distance is in meters, convert to km
            distance_km = data['routes'][0]['distance'] / 1000
            print(f"DEBUG DISTANCE: OSRM API returned: {distance_km:.2f}km")
            
            # Cache the result
            cache.set(cache_key, distance_km, 60 * 60 * 24 * 7)  # 7 days
            
            return distance_km
        else:
            print(f"DEBUG DISTANCE: OSRM API returned invalid data: {data.get('code')}")
        
        return None
        
    except (requests.RequestException, KeyError, ValueError) as e:
        print(f"DEBUG DISTANCE: OSRM API error: {e}")
        return None


def calculate_google_maps_distance(lat1, lon1, lat2, lon2):
    """
    Calculate real-world distance using Google Maps Distance Matrix API
    Requires GOOGLE_MAPS_API_KEY in settings
    Returns distance in kilometers
    """
    if not all([lat1, lon1, lat2, lon2]):
        return None
    
    api_key = getattr(settings, 'GOOGLE_MAPS_API_KEY', None)
    if not api_key:
        return None
    
    # Create cache key
    cache_key = f"gmaps_distance_{lat1}_{lon1}_{lat2}_{lon2}"
    
    # Check cache first
    cached_distance = cache.get(cache_key)
    if cached_distance is not None:
        return cached_distance
    
    try:
        url = "https://maps.googleapis.com/maps/api/distancematrix/json"
        params = {
            'origins': f"{lat1},{lon1}",
            'destinations': f"{lat2},{lon2}",
            'key': api_key,
            'mode': 'driving'
        }
        
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        
        data = response.json()
        
        if data.get('status') == 'OK':
            distance_m = data['rows'][0]['elements'][0]['distance']['value']
            distance_km = distance_m / 1000
            
            # Cache for 7 days
            cache.set(cache_key, distance_km, 60 * 60 * 24 * 7)
            
            return distance_km
        
        return None
        
    except (requests.RequestException, KeyError, ValueError) as e:
        print(f"Google Maps API error: {e}")
        return None


def calculate_real_world_distance(lat1, lon1, lat2, lon2, use_api='osrm'):
    """
    Calculate real-world distance with fallback strategy
    
    Strategy:
    1. Try routing API (OSRM or Google Maps)
    2. If API fails, use Haversine with correction factor (1.4x)
    
    Args:
        lat1, lon1: Origin coordinates
        lat2, lon2: Destination coordinates
        use_api: 'osrm', 'google', or 'none'
    
    Returns:
        Distance in kilometers (road distance or estimated)
    """
    if not all([lat1, lon1, lat2, lon2]):
        return None
    
    # Try routing API first
    road_distance = None
    
    if use_api == 'osrm':
        road_distance = calculate_osrm_distance(lat1, lon1, lat2, lon2)
    elif use_api == 'google':
        road_distance = calculate_google_maps_distance(lat1, lon1, lat2, lon2)
    
    # If API succeeded, return road distance
    if road_distance is not None:
        return road_distance
    
    # Fallback: Use Haversine with correction factor
    straight_distance = calculate_haversine_distance(lat1, lon1, lat2, lon2)
    
    if straight_distance is not None:
        # Apply correction factor for urban areas (1.9x)
        # This accounts for roads not being straight
        # Based on Nepal/South Asian urban patterns where roads can be significantly longer
        CORRECTION_FACTOR = 1.9
        corrected_distance = straight_distance * CORRECTION_FACTOR
        print(f"DEBUG DISTANCE: Straight={straight_distance:.2f}km, Corrected={corrected_distance:.2f}km (factor={CORRECTION_FACTOR})")
        return corrected_distance
    
    return None


def get_distance_display(distance_km):
    """
    Format distance for display
    """
    if distance_km is None:
        return "N/A"
    
    if distance_km < 1:
        return f"{int(distance_km * 1000)}m"
    
    return f"{distance_km:.1f}km"
