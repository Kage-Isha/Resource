from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth.models import AnonymousUser
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework.authtoken.models import Token
from urllib.parse import parse_qs
import logging

User = get_user_model()
logger = logging.getLogger(__name__)


@database_sync_to_async
def get_user_from_token(token_string):
    """Get user from JWT or DRF auth token"""
    if not token_string:
        logger.warning("No token provided for WebSocket authentication")
        return AnonymousUser()
    
    try:
        # Try JWT token first
        access_token = AccessToken(token_string)
        user_id = access_token['user_id']
        user = User.objects.get(id=user_id)
        logger.info(f"User {user.username} authenticated via JWT")
        return user
    except (InvalidToken, TokenError):
        # Try DRF auth token
        try:
            token = Token.objects.select_related('user').get(key=token_string)
            logger.info(f"User {token.user.username} authenticated via DRF token")
            return token.user
        except Token.DoesNotExist:
            logger.warning("Authentication failed: Invalid token")
            return AnonymousUser()
    except User.DoesNotExist:
        logger.warning("Authentication failed: User not found")
        return AnonymousUser()


class JWTAuthMiddleware(BaseMiddleware):
    """Custom middleware for JWT and DRF token authentication in WebSocket connections"""
    
    async def __call__(self, scope, receive, send):
        # Only try to authenticate if user is not already authenticated (e.g. by SessionMiddleware)
        if not scope.get('user') or not scope['user'].is_authenticated:
            # Get token from query string
            query_string = scope.get('query_string', b'').decode()
            query_params = parse_qs(query_string)
            token = query_params.get('token', [None])[0]
            
            if token:
                scope['user'] = await get_user_from_token(token)
            else:
                # If no token and no session, user is anonymous
                if not scope.get('user'):
                    scope['user'] = AnonymousUser()
                logger.debug("No token in query string and no session found")
        
        return await super().__call__(scope, receive, send)


def JWTAuthMiddlewareStack(inner):
    """Helper function to create middleware stack"""
    return JWTAuthMiddleware(inner)
