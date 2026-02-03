from rest_framework import viewsets, status, generics
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.db.models import Q, Count, Prefetch
from django.http import FileResponse, Http404
from django.utils import timezone
from .material_models import StudyMaterial, MaterialRequest, MaterialDownload
from .material_serializers import (
    StudyMaterialSerializer, MaterialRequestSerializer,
    MaterialDownloadSerializer, MaterialCreateSerializer
)

User = get_user_model()


# ============= Study Material Views =============

class StudyMaterialViewSet(viewsets.ModelViewSet):
    """ViewSet for Study Material CRUD operations"""
    queryset = StudyMaterial.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return MaterialCreateSerializer
        return StudyMaterialSerializer
    
    def get_queryset(self):
        queryset = StudyMaterial.objects.filter(is_active=True).select_related('donor')
        user = self.request.user
        
        # Get user's location and current semester
        user_lat = getattr(user, 'latitude', None)
        user_lon = getattr(user, 'longitude', None)
        user_semester = getattr(user, 'current_semester', None)
        
        # Filter by semester
        semester = self.request.query_params.get('semester')
        if semester:
            queryset = queryset.filter(semester=semester)
        elif user_semester:
            # Default to user's current semester
            queryset = queryset.filter(semester=user_semester)
        
        # Filter by course
        course = self.request.query_params.get('course')
        if course:
            queryset = queryset.filter(course__icontains=course)
        
        # Filter by material type
        material_type = self.request.query_params.get('type')
        if material_type:
            queryset = queryset.filter(material_type=material_type)
        
        # Filter by availability - exclude materials with approved requests
        available_only = self.request.query_params.get('available', 'true')
        if available_only.lower() == 'true':
            queryset = queryset.filter(is_available=True, has_approved_request=False)
        
        # For books, filter by 5km radius
        if material_type == 'book' and user_lat and user_lon:
            # Filter materials within 2.5km
            materials_within_radius = []
            for material in queryset.filter(material_type='book'):
                if material.is_within_radius(user_lat, user_lon, radius_km=2.5):
                    materials_within_radius.append(material.id)
            
            queryset = queryset.filter(
                Q(id__in=materials_within_radius) | Q(material_type='pdf')
            )
        
        # Exclude user's own donations if specified
        exclude_own = self.request.query_params.get('exclude_own', 'true')
        if exclude_own.lower() == 'true':
            queryset = queryset.exclude(donor=user)
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        """Create material with donor's location"""
        user = self.request.user
        
        # Check if user has location set (mandatory for donations)
        user_lat = getattr(user, 'latitude', None)
        user_lon = getattr(user, 'longitude', None)
        
        # Check UserLocation model if not in CustomUser
        if not user_lat or not user_lon:
            if hasattr(user, 'user_location'):
                try:
                    user_loc = user.user_location
                    user_lat = user_loc.latitude
                    user_lon = user_loc.longitude
                except Exception:
                    pass
        
        # Validate location is set
        if not user_lat or not user_lon:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({
                'location': 'Please set your location in your profile before donating materials. Location is required for all donations.'
            })
        
        # Get location from user profile
        location_data = {}
        if user_lat:
            location_data['latitude'] = user_lat
        if user_lon:
            location_data['longitude'] = user_lon
        if hasattr(user, 'address') and user.address:
            location_data['location_address'] = user.address
        elif hasattr(user, 'user_location'):
            try:
                location_data['location_address'] = user.user_location.address
            except Exception:
                pass
        
        serializer.save(donor=user, **location_data)
    
    @action(detail=True, methods=['get'])
    def distance(self, request, pk=None):
        """Get distance from user's location to material"""
        material = self.get_object()
        user = request.user
        
        user_lat = getattr(user, 'latitude', None)
        user_lon = getattr(user, 'longitude', None)
        
        if not user_lat or not user_lon:
            return Response(
                {'error': 'User location not set'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        distance = material.get_distance_from(user_lat, user_lon)
        
        return Response({
            'distance_km': round(distance, 2) if distance else None,
            'within_2_5km': material.is_within_radius(user_lat, user_lon, 2.5)
        })
    
    @action(detail=False, methods=['get'])
    def my_donations(self, request):
        """Get current user's donations"""
        materials = StudyMaterial.objects.filter(
            donor=request.user,
            is_active=True
        ).order_by('-created_at')
        
        serializer = self.get_serializer(materials, many=True)
        return Response({
            'count': materials.count(),
            'materials': serializer.data
        })
    
    @action(detail=True, methods=['patch'])
    def toggle_availability(self, request, pk=None):
        """Toggle material availability"""
        material = self.get_object()
        
        # Only donor can toggle
        if material.donor != request.user:
            return Response(
                {'error': 'Only the donor can toggle availability'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        material.is_available = not material.is_available
        material.save()
        
        return Response({
            'is_available': material.is_available,
            'message': f"Material {'available' if material.is_available else 'unavailable'}"
        })
    
    @action(detail=True, methods=['delete'])
    def delete_donation(self, request, pk=None):
        """Delete donation (donor only)"""
        material = self.get_object()
        
        # Only donor can delete
        if material.donor != request.user:
            return Response(
                {'error': 'Only the donor can delete this donation'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Mark as inactive instead of deleting
        material.is_active = False
        material.save()
        
        # Reject all pending/on_hold requests
        MaterialRequest.objects.filter(
            material=material,
            status__in=['pending', 'on_hold']
        ).update(
            status='rejected',
            responded_at=timezone.now()
        )
        
        return Response({
            'success': True,
            'message': 'Donation deleted successfully'
        })


# ============= Material Request Views =============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def request_material(request, material_id):
    """Request a material"""
    try:
        material = StudyMaterial.objects.get(id=material_id, is_active=True)
        
        # Get user's location
        user_lat = getattr(request.user, 'latitude', None)
        user_lon = getattr(request.user, 'longitude', None)
        
        # Check UserLocation model if not in CustomUser
        if not user_lat or not user_lon:
            if hasattr(request.user, 'user_location'):
                try:
                    user_loc = request.user.user_location
                    user_lat = user_loc.latitude
                    user_lon = user_loc.longitude
                except Exception:
                    pass
        
        # For physical books, location is MANDATORY - redirect user to update location
        if material.material_type == 'book' and (not user_lat or not user_lon):
            return Response({
                'error': 'Location is required to request physical books. Please set your location first.',
                'error_code': 'LOCATION_REQUIRED',
                'redirect_url': '/accounts/profile/location/',
                'material_type': 'book'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if material has approved request (hidden from other users)
        if material.has_approved_request:
            return Response(
                {'error': 'This material is currently not available for new requests'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if material is available
        if not material.is_available:
            return Response(
                {'error': 'This material is no longer available'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Can't request own material
        if material.donor == request.user:
            return Response(
                {'error': 'You cannot request your own material'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if already requested
        existing_request = MaterialRequest.objects.filter(
            material=material, 
            requester=request.user
        ).exclude(status__in=['rejected', 'cancelled']).first()
        
        if existing_request:
            return Response(
                {'error': f'You have already requested this material (Status: {existing_request.status})'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Note: Removed strict semester matching validation
        # Students may legitimately need materials from other semesters (retakes, advance study)
        # The semester info is still shown in the UI for informational purposes
        
        # For books, check if within 2.5km (location already validated above)
        if material.material_type == 'book':
            if not material.is_within_radius(user_lat, user_lon, 2.5):
                return Response(
                    {'error': 'This book is not within 2.5km of your location'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Create request
        message = request.data.get('message', '')
        material_request = MaterialRequest.objects.create(
            material=material,
            requester=request.user,
            message=message
        )
        
        serializer = MaterialRequestSerializer(material_request, context={'request': request})
        
        return Response({
            'success': True,
            'request': serializer.data,
            'message': 'Request sent successfully'
        }, status=status.HTTP_201_CREATED)
        
    except StudyMaterial.DoesNotExist:
        return Response(
            {'error': 'Material not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_material_requests(request, material_id):
    """Get all requests for a material (donor only)"""
    try:
        material = StudyMaterial.objects.get(id=material_id)
        
        # Only donor can see requests
        if material.donor != request.user:
            return Response(
                {'error': 'Only the donor can view requests'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get requests ordered by time (first come, first served)
        requests = MaterialRequest.objects.filter(
            material=material
        ).select_related('requester').order_by('requested_at')
        
        # Separate by status
        pending = requests.filter(status='pending')
        on_hold = requests.filter(status='on_hold')
        approved = requests.filter(status='approved')
        rejected = requests.filter(status='rejected')
        completed = requests.filter(status='completed')
        
        return Response({
            'total': requests.count(),
            'pending': MaterialRequestSerializer(pending, many=True, context={'request': request}).data,
            'on_hold': MaterialRequestSerializer(on_hold, many=True, context={'request': request}).data,
            'approved': MaterialRequestSerializer(approved, many=True, context={'request': request}).data,
            'rejected': MaterialRequestSerializer(rejected, many=True, context={'request': request}).data,
            'completed': MaterialRequestSerializer(completed, many=True, context={'request': request}).data,
            'all_requests': MaterialRequestSerializer(requests, many=True, context={'request': request}).data
        })
        
    except StudyMaterial.DoesNotExist:
        return Response(
            {'error': 'Material not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def approve_request(request, request_id):
    """Approve a material request"""
    try:
        material_request = MaterialRequest.objects.get(id=request_id)
        
        # Only donor can approve
        if material_request.material.donor != request.user:
            return Response(
                {'error': 'Only the donor can approve requests'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Can only approve pending requests
        if material_request.status != 'pending':
            return Response(
                {'error': 'This request has already been processed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check if there's already an approved request
        if material_request.material.has_approved_request:
            return Response(
                {'error': 'There is already an approved request for this material. Please reject it first.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Approve the request
        success = material_request.approve()
        
        if success:
            serializer = MaterialRequestSerializer(material_request, context={'request': request})
            return Response({
                'success': True,
                'request': serializer.data,
                'conversation_id': material_request.conversation.id if material_request.conversation else None,
                'message': 'Request approved. Chat conversation created. Other requests are on hold.'
            })
        else:
            return Response(
                {'error': 'Failed to approve request'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    except MaterialRequest.DoesNotExist:
        return Response(
            {'error': 'Request not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        print(f"Error in approve_request: {e}")
        import traceback
        traceback.print_exc()
        return Response(
            {'error': 'An unexpected error occurred. Please try again.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reject_request(request, request_id):
    """Reject a material request"""
    try:
        material_request = MaterialRequest.objects.get(id=request_id)
        
        # Only donor can reject
        if material_request.material.donor != request.user:
            return Response(
                {'error': 'Only the donor can reject requests'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Can reject pending or approved requests
        if material_request.status not in ['pending', 'approved']:
            return Response(
                {'error': 'This request cannot be rejected'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        was_approved = material_request.status == 'approved'
        
        # Reject the request
        success = material_request.reject()
        
        if success:
            serializer = MaterialRequestSerializer(material_request, context={'request': request})
            message = 'Request rejected'
            if was_approved:
                message += '. Material is now available again and on-hold requests are restored to pending.'
            
            return Response({
                'success': True,
                'request': serializer.data,
                'message': message
            })
        else:
            return Response(
                {'error': 'Failed to reject request'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    except MaterialRequest.DoesNotExist:
        return Response(
            {'error': 'Request not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        print(f"Error in reject_request: {e}")
        return Response(
            {'error': 'An unexpected error occurred. Please try again.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def complete_request(request, request_id):
    """Mark request as completed (donor confirms handover)"""
    try:
        material_request = MaterialRequest.objects.get(id=request_id)
        
        # Only donor can complete
        if material_request.material.donor != request.user:
            return Response(
                {'error': 'Only the donor can complete requests'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Can only complete approved requests
        if material_request.status != 'approved':
            return Response(
                {'error': 'Only approved requests can be completed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Complete the request
        success = material_request.complete()
        
        if success:
            serializer = MaterialRequestSerializer(material_request, context={'request': request})
            return Response({
                'success': True,
                'request': serializer.data,
                'message': 'Request marked as completed'
            })
        else:
            return Response(
                {'error': 'Failed to complete request'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    except MaterialRequest.DoesNotExist:
        return Response(
            {'error': 'Request not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        print(f"Error in complete_request: {e}")
        return Response(
            {'error': 'An unexpected error occurred. Please try again.'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_requests(request):
    """Get current user's material requests"""
    requests = MaterialRequest.objects.filter(
        requester=request.user
    ).select_related('material', 'material__donor').order_by('-requested_at')
    
    serializer = MaterialRequestSerializer(requests, many=True, context={'request': request})
    
    return Response({
        'count': requests.count(),
        'requests': serializer.data
    })


# ============= PDF Download Views =============

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_pdf(request, material_id):
    """Download PDF material"""
    try:
        # Allow admins to download inactive materials for report verification
        if request.user.is_staff:
            material = StudyMaterial.objects.get(id=material_id, material_type='pdf')
        else:
            material = StudyMaterial.objects.get(id=material_id, material_type='pdf', is_active=True)
        
        if not material.pdf_file:
            return Response(
                {'error': 'PDF file not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Track download (only for active materials)
        if material.is_active:
            MaterialDownload.objects.create(
                material=material,
                user=request.user
            )
        
        # Return file
        try:
            return FileResponse(
                material.pdf_file.open('rb'),
                as_attachment=True,
                filename=f"{material.title}.pdf"
            )
        except Exception as e:
            return Response(
                {'error': f'Error downloading file: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    except StudyMaterial.DoesNotExist:
        return Response(
            {'error': 'Material not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_download_stats(request, material_id):
    """Get download statistics for a PDF"""
    try:
        material = StudyMaterial.objects.get(id=material_id, material_type='pdf')
        
        downloads = MaterialDownload.objects.filter(material=material)
        
        return Response({
            'total_downloads': downloads.count(),
            'unique_users': downloads.values('user').distinct().count(),
            'recent_downloads': MaterialDownloadSerializer(
                downloads.order_by('-downloaded_at')[:10],
                many=True,
                context={'request': request}
            ).data
        })
        
    except StudyMaterial.DoesNotExist:
        return Response(
            {'error': 'Material not found'},
            status=status.HTTP_404_NOT_FOUND
        )


# ============= Search and Filter Views =============

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_received(request, request_id):
    """Mark material as received by requester"""
    try:
        material_request = MaterialRequest.objects.get(id=request_id)
        
        # Only requester can mark as received
        if material_request.requester != request.user:
            return Response(
                {'error': 'Only the requester can mark as received'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Can only mark completed requests as received
        if material_request.status != 'completed':
            return Response(
                {'error': 'Only completed requests can be marked as received'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get feedback and rating
        feedback = request.data.get('feedback', '')
        rating = request.data.get('rating', None)
        
        # Validate rating
        if rating is not None:
            try:
                rating = int(rating)
                if rating < 1 or rating > 5:
                    return Response(
                        {'error': 'Rating must be between 1 and 5'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except (ValueError, TypeError):
                return Response(
                    {'error': 'Invalid rating value'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Mark as received
        success = material_request.mark_received(feedback=feedback, rating=rating)
        
        if success:
            serializer = MaterialRequestSerializer(material_request, context={'request': request})
            return Response({
                'success': True,
                'request': serializer.data,
                'donor_donations_count': material_request.material.donor.successful_donations_count,
                'message': 'Material marked as received. Thank you for your feedback!'
            })
        else:
            return Response(
                {'error': 'Failed to mark as received'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    except MaterialRequest.DoesNotExist:
        return Response(
            {'error': 'Request not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_not_received(request, request_id):
    """Mark material as not received by requester"""
    try:
        material_request = MaterialRequest.objects.get(id=request_id)
        
        # Only requester can mark as not received
        if material_request.requester != request.user:
            return Response(
                {'error': 'Only the requester can mark as not received'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Can only mark completed requests as not received
        if material_request.status != 'completed':
            return Response(
                {'error': 'Only completed requests can be marked as not received'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get feedback
        feedback = request.data.get('feedback', '')
        
        # Mark as not received
        success = material_request.mark_not_received(feedback=feedback)
        
        if success:
            serializer = MaterialRequestSerializer(material_request, context={'request': request})
            return Response({
                'success': True,
                'request': serializer.data,
                'message': 'Marked as not received. Material is now available again for other requesters.'
            })
        else:
            return Response(
                {'error': 'Failed to mark as not received'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    except MaterialRequest.DoesNotExist:
        return Response(
            {'error': 'Request not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_feedback(request, request_id):
    """Submit or update feedback for a request"""
    try:
        material_request = MaterialRequest.objects.get(id=request_id)
        
        # Only requester can submit feedback
        if material_request.requester != request.user:
            return Response(
                {'error': 'Only the requester can submit feedback'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Can only submit feedback for received/not_received requests
        if material_request.status not in ['received', 'not_received']:
            return Response(
                {'error': 'Feedback can only be submitted for received or not received requests'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get feedback and rating
        feedback = request.data.get('feedback', '')
        rating = request.data.get('rating', None)
        
        if not feedback:
            return Response(
                {'error': 'Feedback cannot be empty'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate rating
        if rating is not None:
            try:
                rating = int(rating)
                if rating < 1 or rating > 5:
                    return Response(
                        {'error': 'Rating must be between 1 and 5'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except (ValueError, TypeError):
                return Response(
                    {'error': 'Invalid rating value'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Submit feedback
        success = material_request.submit_feedback(feedback=feedback, rating=rating)
        
        if success:
            serializer = MaterialRequestSerializer(material_request, context={'request': request})
            return Response({
                'success': True,
                'request': serializer.data,
                'message': 'Feedback submitted successfully'
            })
        else:
            return Response(
                {'error': 'Failed to submit feedback'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
    except MaterialRequest.DoesNotExist:
        return Response(
            {'error': 'Request not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_donation_feedback(request, material_id):
    """Get feedback for a donation (donor only)"""
    try:
        material = StudyMaterial.objects.get(id=material_id)
        
        # Only donor can see feedback
        if material.donor != request.user:
            return Response(
                {'error': 'Only the donor can view feedback'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get all requests with feedback
        requests_with_feedback = MaterialRequest.objects.filter(
            material=material,
            status__in=['received', 'not_received'],
            requester_feedback__isnull=False
        ).exclude(requester_feedback='').select_related('requester')
        
        serializer = MaterialRequestSerializer(requests_with_feedback, many=True, context={'request': request})
        
        # Calculate average rating
        ratings = [r.requester_rating for r in requests_with_feedback if r.requester_rating]
        average_rating = sum(ratings) / len(ratings) if ratings else None
        
        return Response({
            'count': requests_with_feedback.count(),
            'average_rating': round(average_rating, 1) if average_rating else None,
            'feedback': serializer.data
        })
        
    except StudyMaterial.DoesNotExist:
        return Response(
            {'error': 'Material not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_donation_stats(request, username=None):
    """Get user's donation statistics"""
    try:
        if username:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user = User.objects.get(username=username)
        else:
            user = request.user
        
        # Get donation statistics
        total_donations = StudyMaterial.objects.filter(donor=user).count()
        active_donations = StudyMaterial.objects.filter(donor=user, is_active=True).count()
        successful_donations = user.successful_donations_count
        
        # Get average rating
        received_requests = MaterialRequest.objects.filter(
            material__donor=user,
            status='received',
            requester_rating__isnull=False
        )
        ratings = [r.requester_rating for r in received_requests]
        average_rating = sum(ratings) / len(ratings) if ratings else None
        
        return Response({
            'username': user.username,
            'total_donations': total_donations,
            'active_donations': active_donations,
            'successful_donations': successful_donations,
            'average_rating': round(average_rating, 1) if average_rating else None,
            'total_ratings': len(ratings)
        })
        
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_materials(request):
    """Search materials by title, course, subject"""
    query = request.query_params.get('q', '')
    user = request.user
    
    materials = StudyMaterial.objects.filter(
        Q(title__icontains=query) |
        Q(course__icontains=query) |
        Q(subject__icontains=query) |
        Q(description__icontains=query),
        is_active=True,
        is_available=True
    ).exclude(donor=user).select_related('donor')
    
    # Apply location filter for books
    user_lat = getattr(user, 'latitude', None)
    user_lon = getattr(user, 'longitude', None)
    
    if user_lat and user_lon:
        materials_within_radius = []
        for material in materials.filter(material_type='book'):
            if material.is_within_radius(user_lat, user_lon, 2.5):
                materials_within_radius.append(material.id)
        
        materials = materials.filter(
            Q(id__in=materials_within_radius) | Q(material_type='pdf')
        )
    
    serializer = StudyMaterialSerializer(materials, many=True, context={'request': request})
    
    return Response({
        'count': materials.count(),
        'results': serializer.data
    })
