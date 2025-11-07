from rest_framework import serializers
from django.utils import timezone
from .models import News, NewsCategory, NewsImage, NewsComment
from accounts.models import CustomUser


class AuthorSerializer(serializers.ModelSerializer):
    """Serializer for author information"""
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'profile_picture']
        read_only_fields = ['id', 'username', 'email']


class NewsCategorySerializer(serializers.ModelSerializer):
    """Serializer for news categories"""
    news_count = serializers.SerializerMethodField()
    
    class Meta:
        model = NewsCategory
        fields = ['id', 'name', 'slug', 'description', 'created_at', 'news_count']
        read_only_fields = ['id', 'slug', 'created_at']
    
    def get_news_count(self, obj):
        return obj.news_articles.filter(status='published').count()


class NewsImageSerializer(serializers.ModelSerializer):
    """Serializer for additional news images"""
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = NewsImage
        fields = ['id', 'image', 'image_url', 'caption', 'order', 'uploaded_at']
        read_only_fields = ['id', 'uploaded_at']
    
    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None


class NewsCommentSerializer(serializers.ModelSerializer):
    """Serializer for news comments"""
    author = AuthorSerializer(read_only=True)
    replies = serializers.SerializerMethodField()
    
    class Meta:
        model = NewsComment
        fields = ['id', 'news', 'author', 'content', 'parent', 'is_approved', 
                  'created_at', 'updated_at', 'replies']
        read_only_fields = ['id', 'author', 'created_at', 'updated_at']
    
    def get_replies(self, obj):
        if obj.replies.exists():
            return NewsCommentSerializer(
                obj.replies.filter(is_approved=True), 
                many=True, 
                context=self.context
            ).data
        return []


class NewsListSerializer(serializers.ModelSerializer):
    """Serializer for news list view (lighter data)"""
    author = AuthorSerializer(read_only=True)
    category = NewsCategorySerializer(read_only=True)
    featured_image_url = serializers.SerializerMethodField()
    tags_list = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    
    class Meta:
        model = News
        fields = ['id', 'title', 'slug', 'summary', 'author', 'category', 
                  'featured_image', 'featured_image_url', 'status', 'is_featured',
                  'views_count', 'tags', 'tags_list', 'created_at', 'updated_at',
                  'published_at', 'valid_from', 'valid_until', 'comments_count']
        read_only_fields = ['id', 'slug', 'views_count', 'created_at', 'updated_at']
    
    def get_featured_image_url(self, obj):
        if obj.featured_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.featured_image.url)
            return obj.featured_image.url
        return None
    
    def get_tags_list(self, obj):
        return obj.get_tags_list()
    
    def get_comments_count(self, obj):
        return obj.comments.filter(is_approved=True).count()


class NewsDetailSerializer(serializers.ModelSerializer):
    """Serializer for detailed news view"""
    author = AuthorSerializer(read_only=True)
    category = NewsCategorySerializer(read_only=True)
    featured_image_url = serializers.SerializerMethodField()
    additional_images = NewsImageSerializer(many=True, read_only=True)
    comments = serializers.SerializerMethodField()
    tags_list = serializers.SerializerMethodField()
    
    class Meta:
        model = News
        fields = ['id', 'title', 'slug', 'summary', 'content', 'author', 'category',
                  'featured_image', 'featured_image_url', 'status', 'is_featured',
                  'views_count', 'tags', 'tags_list', 'meta_description',
                  'created_at', 'updated_at', 'published_at', 'valid_from', 'valid_until',
                  'additional_images', 'comments']
        read_only_fields = ['id', 'slug', 'views_count', 'created_at', 'updated_at']
    
    def get_featured_image_url(self, obj):
        if obj.featured_image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.featured_image.url)
            return obj.featured_image.url
        return None
    
    def get_comments(self, obj):
        # Only return top-level comments (no parent)
        top_level_comments = obj.comments.filter(parent=None, is_approved=True)
        return NewsCommentSerializer(
            top_level_comments, 
            many=True, 
            context=self.context
        ).data
    
    def get_tags_list(self, obj):
        return obj.get_tags_list()


class NewsCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating news"""
    category_id = serializers.IntegerField(write_only=True, required=False, allow_null=True)
    additional_images = NewsImageSerializer(many=True, read_only=True)
    
    class Meta:
        model = News
        fields = ['id', 'title', 'summary', 'content', 'category_id', 'featured_image',
                  'status', 'is_featured', 'tags', 'meta_description', 'published_at',
                  'valid_from', 'valid_until', 'additional_images']
        read_only_fields = ['id']
    
    def validate_category_id(self, value):
        if value is not None:
            try:
                NewsCategory.objects.get(id=value)
            except NewsCategory.DoesNotExist:
                raise serializers.ValidationError("Category does not exist.")
        return value
    
    def create(self, validated_data):
        category_id = validated_data.pop('category_id', None)
        
        # Set author from request user
        validated_data['author'] = self.context['request'].user
        
        # Set category if provided
        if category_id:
            validated_data['category_id'] = category_id
        
        # Auto-set published_at if status is published and not already set
        if validated_data.get('status') == 'published' and not validated_data.get('published_at'):
            validated_data['published_at'] = timezone.now()
        
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        category_id = validated_data.pop('category_id', None)
        
        # Update category if provided
        if category_id is not None:
            instance.category_id = category_id
        
        # Auto-set published_at if status changes to published
        if validated_data.get('status') == 'published' and not instance.published_at:
            validated_data['published_at'] = timezone.now()
        
        return super().update(instance, validated_data)


class NewsImageUploadSerializer(serializers.ModelSerializer):
    """Serializer for uploading additional images to news"""
    class Meta:
        model = NewsImage
        fields = ['id', 'news', 'image', 'caption', 'order']
        read_only_fields = ['id']
