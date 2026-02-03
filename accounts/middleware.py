from django.shortcuts import redirect
from django.urls import reverse
from django.http import HttpResponseRedirect
from django.utils.deprecation import MiddlewareMixin

class PreventCachedAuthMiddleware:
    """Middleware to prevent cached authenticated pages from being accessed."""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # List of protected paths that should redirect to home when accessed without authentication
        protected_paths = ['/explore/', '/profile/', '/materials/', '/news/', '/feed/', '/chat/', '/donations/browse/', '/donations/my-donations/', '/donations/my-requests/', '/donations/create/']
        
        # Check if user is not authenticated
        if not request.user.is_authenticated:
            # Check login page with next parameter pointing to protected paths
            if request.path == '/accounts/login/' or request.path == '/login/':
                next_param = request.GET.get('next', '')
                if next_param:
                    # If next parameter points to any protected path, redirect to home
                    for path in protected_paths:
                        if next_param.startswith(path):
                            response = HttpResponseRedirect('/')
                            response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private, post-check=0, pre-check=0'
                            response['Pragma'] = 'no-cache'
                            response['Expires'] = '0'
                            return response
            
            # Check if trying to access protected paths directly
            for path in protected_paths:
                if request.path.startswith(path):
                    response = HttpResponseRedirect('/')
                    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private, post-check=0, pre-check=0'
                    response['Pragma'] = 'no-cache'
                    response['Expires'] = '0'
                    return response
        
        response = self.get_response(request)
        
        # Add no-cache headers to all pages (both authenticated and unauthenticated)
        response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private, post-check=0, pre-check=0'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        
        return response


class NoCacheMiddleware(MiddlewareMixin):
    """
    Middleware to prevent browser caching of pages.
    This ensures users cannot use back/forward buttons to access pages
    after logout or to bypass authentication.
    """
    
    def process_response(self, request, response):
        """
        Add cache-control headers to prevent browser caching.
        """
        # Prevent caching
        response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        
        return response
