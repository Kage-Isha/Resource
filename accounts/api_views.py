from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from .serializers import UserSerializer, UserRegistrationSerializer, UserProfileSerializer
from .password_reset import send_password_reset_email, verify_password_reset_code, reset_password

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """Register a new user"""
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': UserSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """Login user and return JWT tokens"""
    email = request.data.get('email', '').strip().lower()
    password = request.data.get('password')
    
    if not email or not password:
        return Response({
            'error': 'Please provide both email and password'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Use authenticate to leverage the custom authentication backend
    from django.contrib.auth import authenticate
    user = authenticate(request, email=email, password=password)
    
    if user is None:
        return Response({
            'error': 'Invalid credentials'
        }, status=status.HTTP_401_UNAUTHORIZED)
    
    # Generate JWT tokens
    refresh = RefreshToken.for_user(user)
    
    # Also generate DRF Token for admin panel compatibility
    from rest_framework.authtoken.models import Token
    token, created = Token.objects.get_or_create(user=user)
    
    return Response({
        'user': UserSerializer(user).data,
        'tokens': {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        },
        'token': token.key  # DRF Token for admin panel
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user(request):
    """Get current authenticated user"""
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_profile(request):
    """Update user profile"""
    serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_location(request):
    """Update user location"""
    user = request.user
    latitude = request.data.get('latitude')
    longitude = request.data.get('longitude')
    
    if latitude is not None and longitude is not None:
        user.latitude = latitude
        user.longitude = longitude
        user.save()
        
        return Response({
            'message': 'Location updated successfully',
            'latitude': user.latitude,
            'longitude': user.longitude
        })
    
    return Response({
        'error': 'Please provide both latitude and longitude'
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_user_profile(request, username):
    """Get user profile by username"""
    try:
        user = User.objects.get(username=username)
        serializer = UserSerializer(user)
        return Response(serializer.data)
    except User.DoesNotExist:
        return Response({
            'error': 'User not found'
        }, status=status.HTTP_404_NOT_FOUND)


# ============================================================================
# PASSWORD RESET API ENDPOINTS
# ============================================================================

@api_view(['POST'])
@permission_classes([AllowAny])
def api_password_reset_send(request):
    """Send password reset code to user email"""
    email = request.data.get('email', '').lower()
    
    if not email:
        return Response({
            'success': False,
            'message': 'Please provide an email address.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(email=email)
        # Send password reset code
        success = send_password_reset_email(user, email, request)
        
        if success:
            return Response({
                'success': True,
                'message': 'Password reset code sent to your email.',
                'user_id': user.id
            })
        else:
            return Response({
                'success': False,
                'message': 'Failed to send password reset code. Please try again.'
            }, status=status.HTTP_200_OK)
    
    except User.DoesNotExist:
        # For security, don't reveal if email exists
        return Response({
            'success': True,
            'message': 'If an account exists with that email, you will receive a password reset code.',
            'user_id': None
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'message': f'An error occurred: {str(e)}'
        }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def api_password_reset_verify(request):
    """Verify password reset code"""
    code = request.data.get('code', '')
    user_id = request.data.get('user_id')
    
    if not code or not user_id:
        return Response({
            'success': False,
            'message': 'Please provide both code and user ID.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(id=user_id)
        success, message = verify_password_reset_code(user, code)
        
        if success:
            return Response({
                'success': True,
                'message': message
            })
        else:
            return Response({
                'success': False,
                'message': message
            }, status=status.HTTP_200_OK)
    
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'User not found.'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'message': f'An error occurred: {str(e)}'
        }, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([AllowAny])
def api_password_reset_confirm(request):
    """Reset password after code verification"""
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError
    
    password = request.data.get('password')
    user_id = request.data.get('user_id')
    
    if not password or not user_id:
        return Response({
            'success': False,
            'message': 'Please provide both password and user ID.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(id=user_id)
        # Use Django's password validators
        validate_password(password, user=user)
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'User not found.'
        }, status=status.HTTP_200_OK)
    except ValidationError as e:
        return Response({
            'success': False,
            'message': ' '.join(e.messages)
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        user = User.objects.get(id=user_id)
        success, message = reset_password(user, password)
        
        if success:
            return Response({
                'success': True,
                'message': message
            })
        else:
            return Response({
                'success': False,
                'message': message
            }, status=status.HTTP_200_OK)
    
    except User.DoesNotExist:
        return Response({
            'success': False,
            'message': 'User not found.'
        }, status=status.HTTP_200_OK)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'message': f'An error occurred: {str(e)}'
        }, status=status.HTTP_200_OK)
