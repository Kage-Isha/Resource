from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from django.db.models import F
from .report_models import Report, ReportStatistics
from .models import Post, Message
from accounts.models import CustomUser


class ReportSerializer(serializers.ModelSerializer):
    """Serializer for creating and viewing reports."""
    
    reporter_username = serializers.CharField(source='reporter.username', read_only=True)
    reported_user_username = serializers.CharField(source='reported_user.username', read_only=True)
    reporter_profile_picture = serializers.SerializerMethodField()
    reported_user_profile_picture = serializers.SerializerMethodField()
    
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    # Fields for creating reports
    post_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    message_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    profile_username = serializers.CharField(write_only=True, required=False, allow_null=True)
    
    class Meta:
        model = Report
        fields = [
            'id', 'reporter', 'reporter_username', 'reporter_profile_picture',
            'reported_user', 'reported_user_username', 'reported_user_profile_picture',
            'report_type', 'report_type_display', 'reason', 'reason_display',
            'description', 'screenshot', 'reported_message_text',
            'status', 'status_display', 'reviewed_by', 'reviewed_at',
            'admin_notes', 'action_taken', 'created_at', 'updated_at',
            'post_id', 'message_id', 'profile_username'
        ]
        read_only_fields = [
            'id', 'reporter', 'reported_user', 'status', 'reviewed_by',
            'reviewed_at', 'admin_notes', 'action_taken', 'created_at', 'updated_at'
        ]
    
    def get_reporter_profile_picture(self, obj):
        if obj.reporter.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.reporter.profile_picture.url)
        return None
    
    def get_reported_user_profile_picture(self, obj):
        if obj.reported_user.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.reported_user.profile_picture.url)
        return None
    
    def validate_screenshot(self, value):
        """Validate screenshot field."""
        import logging
        logger = logging.getLogger(__name__)
        
        if not value:
            logger.warning("Screenshot validation failed: No screenshot provided")
            raise serializers.ValidationError("Screenshot is required as evidence.")
        
        # Validate file size (max 10MB)
        try:
            if value.size > 10 * 1024 * 1024:
                logger.warning(f"Screenshot validation failed: File too large ({value.size} bytes)")
                raise serializers.ValidationError("Screenshot file size must be less than 10MB.")
        except AttributeError as e:
            logger.error(f"Screenshot validation error: {e}")
            raise serializers.ValidationError("Invalid screenshot file.")
        
        return value
    
    def validate(self, data):
        """Validate that exactly one of post_id, message_id, or profile_username is provided."""
        post_id = data.get('post_id')
        message_id = data.get('message_id')
        profile_username = data.get('profile_username')
        report_type = data.get('report_type')
        
        # Count how many are provided
        provided_count = sum([
            post_id is not None,
            message_id is not None,
            profile_username is not None
        ])
        
        if provided_count == 0:
            raise serializers.ValidationError(
                "You must provide either post_id, message_id, or profile_username."
            )
        
        if provided_count > 1:
            raise serializers.ValidationError(
                "You can only report one item at a time. Provide only one of: post_id, message_id, or profile_username."
            )
        
        # Validate report_type matches the provided ID
        if post_id and report_type != 'post':
            raise serializers.ValidationError(
                "report_type must be 'post' when providing post_id."
            )
        if message_id and report_type != 'message':
            raise serializers.ValidationError(
                "report_type must be 'message' when providing message_id."
            )
        if profile_username and report_type != 'profile':
            raise serializers.ValidationError(
                "report_type must be 'profile' when providing profile_username."
            )
        
        # Validate that the reported item exists
        if post_id:
            try:
                post = Post.objects.get(id=post_id)
                data['_post'] = post
                data['_reported_user'] = post.author
            except Post.DoesNotExist:
                raise serializers.ValidationError({"post_id": "Post not found."})
        
        elif message_id:
            try:
                message = Message.objects.get(id=message_id)
                data['_message'] = message
                data['_reported_user'] = message.sender
            except Message.DoesNotExist:
                raise serializers.ValidationError({"message_id": "Message not found."})
        
        elif profile_username:
            try:
                user = CustomUser.objects.get(username=profile_username)
                data['_reported_user'] = user
            except CustomUser.DoesNotExist:
                raise serializers.ValidationError({"profile_username": "User not found."})
        
        # Prevent self-reporting
        request = self.context.get('request')
        if request and data['_reported_user'] == request.user:
            raise serializers.ValidationError(
                "You cannot report yourself."
            )
        
        return data
    
    def create(self, validated_data):
        """Create a new report."""
        request = self.context.get('request')
        
        # Extract the temporary fields
        post = validated_data.pop('_post', None)
        message = validated_data.pop('_message', None)
        reported_user = validated_data.pop('_reported_user')
        
        # Remove write-only fields
        validated_data.pop('post_id', None)
        validated_data.pop('message_id', None)
        validated_data.pop('profile_username', None)
        
        # Remove reporter if it exists (will be set explicitly)
        validated_data.pop('reporter', None)
        
        # Create the report
        report = Report.objects.create(
            reporter=request.user,
            reported_user=reported_user,
            **validated_data
        )
        
        # Set the generic foreign key
        if post:
            report.content_type = ContentType.objects.get_for_model(Post)
            report.object_id = post.id
        elif message:
            report.content_type = ContentType.objects.get_for_model(Message)
            report.object_id = message.id
        else:
            # Profile report - link to the user
            report.content_type = ContentType.objects.get_for_model(CustomUser)
            report.object_id = reported_user.id
        
        report.save()
        
        # Update report statistics using atomic operations
        stats, created = ReportStatistics.objects.get_or_create(user=reported_user)
        stats.total_reports_received = F('total_reports_received') + 1
        stats.last_reported_at = report.created_at
        stats.save(update_fields=['total_reports_received', 'last_reported_at'])
        
        reporter_stats, created = ReportStatistics.objects.get_or_create(user=request.user)
        reporter_stats.total_reports_made = F('total_reports_made') + 1
        reporter_stats.last_report_made_at = report.created_at
        reporter_stats.save(update_fields=['total_reports_made', 'last_report_made_at'])
        
        return report


class ReportDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for viewing individual reports (admin use)."""
    
    reporter = serializers.SerializerMethodField()
    reported_user = serializers.SerializerMethodField()
    reviewed_by_username = serializers.SerializerMethodField()
    
    report_type_display = serializers.CharField(source='get_report_type_display', read_only=True)
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    reported_content_details = serializers.SerializerMethodField()
    
    class Meta:
        model = Report
        fields = '__all__'
    
    def get_reporter(self, obj):
        return {
            'id': obj.reporter.id,
            'username': obj.reporter.username,
            'email': obj.reporter.email,
            'profile_picture': self._get_profile_picture_url(obj.reporter),
        }
    
    def get_reviewed_by_username(self, obj):
        """Get reviewer username, handling None case."""
        return obj.reviewed_by.username if obj.reviewed_by else None
    
    def get_reported_user(self, obj):
        return {
            'id': obj.reported_user.id,
            'username': obj.reported_user.username,
            'email': obj.reported_user.email,
            'profile_picture': self._get_profile_picture_url(obj.reported_user),
            'report_count': obj.reported_user.report_count,
        }
    
    def _get_profile_picture_url(self, user):
        if user.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(user.profile_picture.url)
        return None
    
    def get_reported_content_details(self, obj):
        """Get details about the reported content."""
        if obj.report_type == 'post' and obj.reported_content:
            post = obj.reported_content
            return {
                'type': 'post',
                'id': post.id,
                'content': post.content[:200] if post.content else '',
                'created_at': post.created_at,
                'media_type': post.media_type,
            }
        elif obj.report_type == 'message' and obj.reported_content:
            message = obj.reported_content
            return {
                'type': 'message',
                'id': message.id,
                'content': obj.reported_message_text[:200] if obj.reported_message_text else '',
                'created_at': message.created_at,
            }
        elif obj.report_type == 'profile':
            return {
                'type': 'profile',
                'username': obj.reported_user.username,
                'bio': obj.reported_user.bio[:200] if obj.reported_user.bio else '',
            }
        return None


class ReportActionSerializer(serializers.Serializer):
    """Serializer for admin actions on reports."""
    
    action = serializers.ChoiceField(
        choices=['verify', 'reject', 'under_review', 'resolve'],
        required=True
    )
    admin_notes = serializers.CharField(required=False, allow_blank=True)
    action_taken = serializers.CharField(required=False, allow_blank=True)
    
    def validate(self, data):
        action = data.get('action')
        
        if action in ['verify', 'resolve'] and not data.get('action_taken'):
            raise serializers.ValidationError({
                'action_taken': 'This field is required when verifying or resolving a report.'
            })
        
        return data


class ReportStatisticsSerializer(serializers.ModelSerializer):
    """Serializer for report statistics."""
    
    username = serializers.CharField(source='user.username', read_only=True)
    report_accuracy_rate = serializers.FloatField(read_only=True)
    is_flagged_user = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = ReportStatistics
        fields = [
            'username', 'total_reports_received', 'verified_reports_received',
            'total_reports_made', 'false_reports_made', 'report_accuracy_rate',
            'is_flagged_user', 'last_reported_at', 'last_report_made_at'
        ]
        read_only_fields = fields
