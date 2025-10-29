"""
Quick test script to verify distance calculations
Run with: python test_distance.py
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from core.distance_utils import calculate_real_world_distance, calculate_haversine_distance

# Test coordinates (example: 3km straight line)
lat1, lon1 = 27.7172, 85.3240  # Point A
lat2, lon2 = 27.6888, 85.3206  # Point B (approximately 3km away)

print("=" * 60)
print("DISTANCE CALCULATION TEST")
print("=" * 60)

# Test 1: Haversine (straight line)
straight = calculate_haversine_distance(lat1, lon1, lat2, lon2)
print(f"\n1. Haversine (straight line): {straight:.2f}km")

# Test 2: Real world with OSRM API
real_world = calculate_real_world_distance(lat1, lon1, lat2, lon2, use_api='osrm')
print(f"2. Real-world distance: {real_world:.2f}km")

# Test 3: Correction factor applied
if real_world and straight:
    actual_factor = real_world / straight
    print(f"3. Actual correction factor: {actual_factor:.2f}x")

print("\n" + "=" * 60)
print("If 'Real-world distance' shows ~5.7km, the fix is working!")
print("If it shows ~3km, the correction factor isn't being applied.")
print("=" * 60)
