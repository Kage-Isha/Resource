from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from core.models import ContactMessage, Testimonial

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user model"""
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'bio', 'profile_picture', 'current_semester',
            'phone_number',
            'successful_donations_count', 'date_joined',
            'is_staff', 'is_superuser'
        ]
        read_only_fields = ['id', 'successful_donations_count', 'date_joined', 'is_staff', 'is_superuser']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration"""
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'password', 'password2',
            'first_name', 'last_name', 'current_semester',
            'phone_number'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs
    
    def validate_email(self, value):
        if value:
            value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value
    
    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with this username already exists.")
        return value
    
    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile"""
    
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'bio', 'profile_picture',
            'current_semester', 'phone_number'
        ]


class UserBasicSerializer(serializers.ModelSerializer):
    """Basic user serializer for nested representations"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'profile_picture']
        read_only_fields = fields


class UserListSerializer(serializers.ModelSerializer):
    """Serializer for user list in admin panel"""
    full_name = serializers.SerializerMethodField()
    posts_count = serializers.SerializerMethodField()
    materials_count = serializers.SerializerMethodField()
    news_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'full_name', 'first_name', 'last_name',
            'profile_picture', 'is_active', 'is_verified', 'is_staff',
            'current_semester', 'date_joined', 'posts_count', 'materials_count',
            'news_count', 'successful_donations_count'
        ]
        read_only_fields = fields
    
    def get_full_name(self, obj):
        return obj.full_name
    
    def get_posts_count(self, obj):
        try:
            return obj.posts.count()
        except:
            return 0
    
    def get_materials_count(self, obj):
        try:
            return obj.donated_materials.filter(is_active=True).count()
        except:
            return 0
    
    def get_news_count(self, obj):
        return 0  # News cannot be posted by users


class UserDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for user profile in admin panel"""
    full_name = serializers.SerializerMethodField()
    posts_count = serializers.SerializerMethodField()
    materials_count = serializers.SerializerMethodField()
    news_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'full_name', 'first_name', 'last_name',
            'profile_picture', 'bio', 'date_of_birth', 'phone_number',
            'current_semester', 'is_active', 'is_verified', 'is_staff', 'is_superuser',
            'facebook_url', 'twitter_url', 'linkedin_url',
            'successful_donations_count', 'date_joined', 'last_login',
            'posts_count', 'materials_count', 'news_count'
        ]
        read_only_fields = fields
    
    def get_full_name(self, obj):
        return obj.full_name
    
    def get_posts_count(self, obj):
        try:
            return obj.posts.count()
        except:
            return 0
    
    def get_materials_count(self, obj):
        try:
            return obj.donated_materials.filter(is_active=True).count()
        except:
            return 0
    
    def get_news_count(self, obj):
        return 0  # News cannot be posted by users


class AdminCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating admin users (staff)"""
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'password', 'password2',
            'first_name', 'last_name', 'phone_number'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs
    
    def validate_email(self, value):
        # Check if email exists across all users (including superadmins and regular users)
        if value:
            value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value
    
    def validate_username(self, value):
        # Allow duplicate usernames between admins and regular users
        # Only check if username exists among other admins (staff users)
        if User.objects.filter(username=value, is_staff=True).exists():
            raise serializers.ValidationError("An admin with this username already exists.")
        return value
    
    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        
        # Create user with staff privileges
        user = User.objects.create(
            **validated_data,
            is_staff=True,
            is_active=True,
            is_verified=True
        )
        user.set_password(password)
        user.save()
        return user


class AdminListSerializer(serializers.ModelSerializer):
    """Serializer for listing admin users"""
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'full_name', 'first_name', 'last_name',
            'profile_picture', 'is_active', 'phone_number', 'date_joined', 'last_login'
        ]
        read_only_fields = fields
    
    def get_full_name(self, obj):
        return obj.full_name


class AdminUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating admin users"""
    
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'phone_number', 'is_active'
        ]


class ContactMessageSerializer(serializers.ModelSerializer):
    """Serializer for contact messages"""
    user_username = serializers.CharField(source='user.username', read_only=True, allow_null=True)
    user_email = serializers.CharField(source='user.email', read_only=True, allow_null=True)
    user_type = serializers.SerializerMethodField()
    replied_by_username = serializers.CharField(source='replied_by.username', read_only=True, allow_null=True)
    
    class Meta:
        model = ContactMessage
        fields = [
            'id', 'name', 'email', 'subject', 'message', 'user', 
            'user_username', 'user_email', 'user_type',
            'is_read', 'is_replied', 'admin_notes', 'admin_reply',
            'replied_by', 'replied_by_username', 'replied_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'user', 'replied_by', 'replied_at']
    
    def get_user_type(self, obj):
        return 'Registered' if obj.user else 'Guest'


class TestimonialSerializer(serializers.ModelSerializer):
    """Serializer for testimonials"""
    
    class Meta:
        model = Testimonial
        fields = [
            'id', 'name', 'title', 'message', 'user', 'contact_message',
            'is_approved', 'is_featured', 'display_order',
            'created_at', 'updated_at', 'approved_by', 'approved_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'approved_by', 'approved_at']
