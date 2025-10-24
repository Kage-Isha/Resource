from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

def site_settings(request):
    """Add site-wide settings to the template context."""
    return {
        'SITE_NAME': 'BIM Resource Share',
        'SITE_URL': settings.SITE_URL if hasattr(settings, 'SITE_URL') else 'http://localhost:8000',
        'CURRENT_YEAR': timezone.now().year,
        'GOOGLE_MAPS_API_KEY': settings.GOOGLE_MAPS_API_KEY if hasattr(settings, 'GOOGLE_MAPS_API_KEY') else '',
        'DEBUG': settings.DEBUG,
    }
