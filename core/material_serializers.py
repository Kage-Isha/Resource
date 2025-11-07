from rest_framework import serializers
from django.contrib.auth import get_user_model
from .material_models import StudyMaterial, MaterialRequest, MaterialDownload
from .serializers import UserSerializer

User = get_user_model()


class StudyMaterialSerializer(serializers.ModelSerializer):
    """Serializer for Study Material"""
    donor = UserSerializer(read_only=True)
    distance_km = serializers.SerializerMethodField()
    download_count = serializers.SerializerMethodField()
    request_count = serializers.SerializerMethodField()
    has_requested = serializers.SerializerMethodField()
    
    class Meta:
        model = StudyMaterial
        fields = [
            'id', 'donor', 'title', 'description', 'material_type',
            'semester', 'course', 'subject',
            'book_image', 'pdf_file',
            'latitude', 'longitude', 'location_address',
            'is_available', 'is_active',
            'created_at', 'updated_at',
            'distance_km', 'download_count', 'request_count', 'has_requested'
        ]
        read_only_fields = [
            'id', 'donor', 'latitude', 'longitude', 'location_address',
            'created_at', 'updated_at'
        ]
    
    def get_distance_km(self, obj):
        """Calculate distance from current user's location"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            user = request.user
            user_lat = getattr(user, 'latitude', None)
            user_lon = getattr(user, 'longitude', None)
            
            if user_lat and user_lon:
                distance = obj.get_distance_from(user_lat, user_lon)
                return round(distance, 2) if distance else None
        return None
    
    def get_download_count(self, obj):
        """Get download count for PDFs"""
        if obj.material_type == 'pdf':
            return obj.downloads.count()
        return 0
    
    def get_request_count(self, obj):
        """Get number of requests"""
        return obj.requests.count()
    
    def get_has_requested(self, obj):
        """Check if current user has requested this material"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return MaterialRequest.objects.filter(
                material=obj,
                requester=request.user
            ).exists()
        return False


class MaterialCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating materials"""
    
    class Meta:
        model = StudyMaterial
        fields = [
            'title', 'description', 'material_type',
            'semester', 'course', 'subject',
            'book_image', 'pdf_file', 'is_available'
        ]
    
    def validate(self, data):
        """Validate material data"""
        material_type = data.get('material_type')
        
        # Validate user has location set (only for creation)
        if not self.instance:
            request = self.context.get('request')
            if request and request.user:
                user = request.user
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
                
                # Raise error if location not set
                if not user_lat or not user_lon:
                    raise serializers.ValidationError({
                        'location': 'Please set your location in your profile before donating materials. Location is required for all donations.'
                    })
        
        # Check if book has image
        if material_type == 'book':
            if not data.get('book_image') and not self.instance:
                raise serializers.ValidationError({
                    'book_image': 'Physical books must have an image'
                })
            if data.get('pdf_file'):
                raise serializers.ValidationError({
                    'pdf_file': 'Physical books cannot have PDF files'
                })
        
        # Check if PDF has file
        if material_type == 'pdf':
            if not data.get('pdf_file') and not self.instance:
                raise serializers.ValidationError({
                    'pdf_file': 'PDF materials must have a PDF file'
                })
            if data.get('book_image'):
                raise serializers.ValidationError({
                    'book_image': 'PDF materials cannot have book images'
                })
        
        return data


class MaterialRequestSerializer(serializers.ModelSerializer):
    """Serializer for Material Requests"""
    material = StudyMaterialSerializer(read_only=True)
    requester = UserSerializer(read_only=True)
    conversation_id = serializers.SerializerMethodField()
    can_mark_received = serializers.SerializerMethodField()
    
    class Meta:
        model = MaterialRequest
        fields = [
            'id', 'material', 'requester', 'message', 'status',
            'requested_at', 'responded_at', 'completed_at', 'received_at',
            'conversation_id', 'requester_feedback', 'requester_rating',
            'feedback_submitted_at', 'can_mark_received'
        ]
        read_only_fields = [
            'id', 'requested_at', 'responded_at', 'completed_at', 'received_at',
            'feedback_submitted_at'
        ]
    
    def get_conversation_id(self, obj):
        """Get conversation ID if exists"""
        return obj.conversation.id if obj.conversation else None
    
    def get_can_mark_received(self, obj):
        """Check if requester can mark as received/not received"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.status == 'completed' and obj.requester == request.user
        return False


class MaterialDownloadSerializer(serializers.ModelSerializer):
    """Serializer for Material Downloads"""
    user = UserSerializer(read_only=True)
    material_title = serializers.CharField(source='material.title', read_only=True)
    
    class Meta:
        model = MaterialDownload
        fields = ['id', 'material', 'material_title', 'user', 'downloaded_at']
        read_only_fields = ['id', 'downloaded_at']


class MaterialStatsSerializer(serializers.Serializer):
    """Serializer for material statistics"""
    total_donations = serializers.IntegerField()
    total_books = serializers.IntegerField()
    total_pdfs = serializers.IntegerField()
    total_requests = serializers.IntegerField()
    pending_requests = serializers.IntegerField()
    approved_requests = serializers.IntegerField()
    completed_requests = serializers.IntegerField()
