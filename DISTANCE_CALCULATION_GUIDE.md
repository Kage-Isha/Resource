# Distance Calculation - Real-World Road Distance

## Problem
The previous implementation used the **Haversine formula**, which calculates straight-line ("as the crow flies") distance. This doesn't match real-world road distances, which are typically 1.3x to 2.5x longer due to:
- Roads not being straight
- Terrain and obstacles
- Urban layout patterns

## Solution
Implemented a **multi-tier distance calculation system** with automatic fallback:

### 1. **Primary: OSRM Routing API** (Free)
- Uses OpenStreetMap data
- Calculates actual driving distance
- Free demo server: `router.project-osrm.org`
- Results are cached for 7 days

### 2. **Secondary: Google Maps API** (Optional)
- More accurate for some regions
- Requires `GOOGLE_MAPS_API_KEY` in settings
- Use if you have API credits

### 3. **Fallback: Corrected Haversine** (Always available)
- Applies 1.4x correction factor to straight-line distance
- Used when APIs are unavailable
- Better estimate than raw Haversine

## How It Works

```python
# The Material model now uses real-world distance by default
material.get_distance_from(user_lat, user_lon)  # Returns road distance in km

# Or explicitly choose:
material.get_distance_from(user_lat, user_lon, use_real_world=True)   # Road distance
material.get_distance_from(user_lat, user_lon, use_real_world=False)  # Straight line
```

## Configuration

### Using OSRM (Default - No setup needed)
- Free and works out of the box
- Uses public demo server
- Good for development and small-scale production

### Using Google Maps (Optional)
Add to `settings.py`:
```python
GOOGLE_MAPS_API_KEY = 'your-api-key-here'
```

Then update `distance_utils.py` calls to use `use_api='google'`

### Self-hosting OSRM (Recommended for production)
1. Install Docker
2. Download map data for your region
3. Run OSRM server locally:
```bash
docker run -t -i -p 5000:5000 osrm/osrm-backend osrm-routed --algorithm mld /data/map.osrm
```
4. Update URL in `distance_utils.py` to `http://localhost:5000`

## Caching
- All API results are cached for 7 days
- Reduces API calls and improves performance
- Cache key format: `osrm_distance_{lat1}_{lon1}_{lat2}_{lon2}`

## Performance
- **API call**: ~200-500ms (first time)
- **Cached result**: <1ms
- **Fallback**: <1ms

## Testing
```python
from core.distance_utils import calculate_real_world_distance

# Example: Kathmandu to Patan
lat1, lon1 = 27.7172, 85.3240  # Kathmandu
lat2, lon2 = 27.6788, 85.3206  # Patan

# Get road distance
distance = calculate_real_world_distance(lat1, lon1, lat2, lon2)
print(f"Road distance: {distance:.2f}km")
```

## Notes
- OSRM public server has usage limits (use self-hosted for production)
- Results are approximate and may vary
- Works offline with fallback correction factor
- No external dependencies required (requests library already in project)
