"""
Rate limiting for reporting system to prevent spam and abuse
"""
from django.core.cache import cache
from rest_framework import status
from functools import wraps
import time


class RateLimiter:
    """Rate limiter using Django cache"""
    
    @staticmethod
    def get_cache_key(user_id: int, action: str) -> str:
        """Generate cache key for rate limiting"""
        return f"rate_limit:{action}:{user_id}"
    
    @staticmethod
    def is_rate_limited(user_id: int, action: str, max_requests: int, time_window: int) -> tuple[bool, int]:
        """
        Check if user is rate limited
        
        Args:
            user_id: User ID
            action: Action being rate limited (e.g., 'create_report')
            max_requests: Maximum number of requests allowed
            time_window: Time window in seconds
            
        Returns:
            Tuple of (is_limited, remaining_requests)
        """
        cache_key = RateLimiter.get_cache_key(user_id, action)
        
        # Get current request count
        request_data = cache.get(cache_key)
        
        if request_data is None:
            # First request
            cache.set(cache_key, {'count': 1, 'reset_at': time.time() + time_window}, time_window)
            return False, max_requests - 1
        
        # Check if time window has expired
        if time.time() > request_data['reset_at']:
            # Reset counter
            cache.set(cache_key, {'count': 1, 'reset_at': time.time() + time_window}, time_window)
            return False, max_requests - 1
        
        # Increment counter
        request_data['count'] += 1
        cache.set(cache_key, request_data, time_window)
        
        if request_data['count'] > max_requests:
            return True, 0
        
        return False, max_requests - request_data['count']
    
    @staticmethod
    def get_reset_time(user_id: int, action: str) -> int:
        """Get time until rate limit resets"""
        cache_key = RateLimiter.get_cache_key(user_id, action)
        request_data = cache.get(cache_key)
        
        if request_data is None:
            return 0
        
        reset_time = int(request_data['reset_at'] - time.time())
        return max(0, reset_time)


def rate_limit(max_requests: int = 5, time_window: int = 3600, action: str = 'default'):
    """
    Decorator for rate limiting API endpoints
    
    Args:
        max_requests: Maximum number of requests allowed
        time_window: Time window in seconds (default: 1 hour)
        action: Action identifier for rate limiting
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(self_or_request, *args, **kwargs):
            # Handle both ViewSet methods (self, request) and function views (request)
            if hasattr(self_or_request, 'user'):
                # This is a request object (function-based view)
                request = self_or_request
            else:
                # This is self (ViewSet method), request is first arg
                request = args[0] if args else kwargs.get('request')
            
            if not request or not request.user.is_authenticated:
                return view_func(self_or_request, *args, **kwargs)
            
            user_id = request.user.id
            is_limited, remaining = RateLimiter.is_rate_limited(
                user_id, action, max_requests, time_window
            )
            
            if is_limited:
                reset_time = RateLimiter.get_reset_time(user_id, action)
                from rest_framework.response import Response
                return Response({
                    'error': 'Rate limit exceeded',
                    'message': f'Too many requests. Please try again in {reset_time} seconds.',
                    'retry_after': reset_time,
                }, status=status.HTTP_429_TOO_MANY_REQUESTS)
            
            # Add rate limit headers to response
            response = view_func(self_or_request, *args, **kwargs)
            if hasattr(response, 'headers'):
                response.headers['X-RateLimit-Limit'] = str(max_requests)
                response.headers['X-RateLimit-Remaining'] = str(remaining)
                response.headers['X-RateLimit-Reset'] = str(int(time.time() + time_window))
            
            return response
        
        return wrapper
    return decorator


# Rate limiting configurations for different actions
RATE_LIMITS = {
    'create_report': {
        'max_requests': 10,  # 10 reports per hour
        'time_window': 3600,  # 1 hour
    },
    'create_post': {
        'max_requests': 50,  # 50 posts per hour
        'time_window': 3600,
    },
    'send_message': {
        'max_requests': 100,  # 100 messages per hour
        'time_window': 3600,
    },
    'follow_user': {
        'max_requests': 50,  # 50 follows per hour
        'time_window': 3600,
    },
}
