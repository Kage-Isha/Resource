from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Post, Like, Comment, UserFollowing,
    Conversation, Message, MessageReadReceipt
)

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    followers_count = serializers.SerializerMethodField()
    following_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    is_mutual = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'profile_picture', 'bio', 'date_joined',
            'followers_count', 'following_count', 'is_following', 'is_mutual'
        ]
        read_only_fields = ['id', 'date_joined']
    
    def get_followers_count(self, obj):
        return obj.followers.count()
    
    def get_following_count(self, obj):
        return obj.following.count()
    
    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return UserFollowing.is_following(request.user, obj)
        return False
    
    def get_is_mutual(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return UserFollowing.are_mutual_followers(request.user, obj)
        return False


class UserFollowingSerializer(serializers.ModelSerializer):
    """Serializer for UserFollowing model"""
    user = UserSerializer(read_only=True)
    following_user = UserSerializer(read_only=True)
    
    class Meta:
        model = UserFollowing
        fields = ['id', 'user', 'following_user', 'created_at']
        read_only_fields = ['id', 'created_at']


class PostSerializer(serializers.ModelSerializer):
    """Serializer for Post model"""
    author = UserSerializer(read_only=True)
    is_liked = serializers.SerializerMethodField()
    
    class Meta:
        model = Post
        fields = [
            'id', 'slug', 'author', 'content', 'media_file', 'media_type',
            'location', 'created_at', 'updated_at',
            'like_count', 'comment_count', 'is_liked'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at', 'like_count', 'comment_count']
    
    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Like.objects.filter(user=request.user, post=obj).exists()
        return False


class LikeSerializer(serializers.ModelSerializer):
    """Serializer for Like model"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = Like
        fields = ['id', 'user', 'post', 'created_at']
        read_only_fields = ['id', 'created_at']


class CommentSerializer(serializers.ModelSerializer):
    """Serializer for Comment model"""
    author = UserSerializer(read_only=True)
    replies = serializers.SerializerMethodField()
    replies_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Comment
        fields = [
            'id', 'post', 'author', 'content', 'parent',
            'created_at', 'updated_at', 'replies', 'replies_count'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_replies(self, obj):
        if obj.parent is None:  # Only get replies for top-level comments
            replies = obj.replies.all()
            return CommentSerializer(replies, many=True, context=self.context).data
        return []
    
    def get_replies_count(self, obj):
        return obj.replies.count()


class MessageSerializer(serializers.ModelSerializer):
    """Serializer for Message model"""
    sender = UserSerializer(read_only=True)
    is_own_message = serializers.SerializerMethodField()
    content = serializers.SerializerMethodField()  # Decrypt content before sending
    
    class Meta:
        model = Message
        fields = [
            'id', 'conversation', 'sender', 'content', 'media_file',
            'created_at', 'is_read', 'read_at', 'is_own_message'
        ]
        read_only_fields = ['id', 'created_at', 'is_read', 'read_at']
    
    def get_content(self, obj):
        """Decrypt message content before sending to API"""
        return obj.get_content()
    
    def get_is_own_message(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.sender == request.user
        return False


class ConversationSerializer(serializers.ModelSerializer):
    """Serializer for Conversation model"""
    participants = UserSerializer(many=True, read_only=True)
    last_message = MessageSerializer(read_only=True)
    other_participant = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    is_other_online = serializers.SerializerMethodField()
    
    class Meta:
        model = Conversation
        fields = [
            'id', 'participants', 'other_participant', 'last_message',
            'created_at', 'updated_at', 'unread_count', 'is_other_online'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_other_participant(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            other_user = obj.get_other_participant(request.user)
            if other_user:
                return UserSerializer(other_user, context=self.context).data
        return None
    
    def get_unread_count(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Message.objects.filter(
                conversation=obj,
                is_read=False
            ).exclude(sender=request.user).count()
        return 0
    
    def get_is_other_online(self, obj):
        """Check if the other participant is online using Redis"""
        from .redis_utils import redis_client
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            other_user = obj.get_other_participant(request.user)
            if other_user:
                return redis_client.is_user_online(other_user.id)
        return False


class MessageReadReceiptSerializer(serializers.ModelSerializer):
    """Serializer for MessageReadReceipt model"""
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = MessageReadReceipt
        fields = ['id', 'message', 'user', 'read_at']
        read_only_fields = ['id', 'read_at']
