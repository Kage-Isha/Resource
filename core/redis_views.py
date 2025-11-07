"""
API views for Redis-based chat features
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .redis_utils import redis_client
from .models import Conversation, UserFollowing
from django.contrib.auth import get_user_model

User = get_user_model()


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def redis_status(request):
    """Check Redis connection status"""
    is_connected = redis_client.is_connected()
    return Response({
        'redis_connected': is_connected,
        'status': 'connected' if is_connected else 'disconnected',
        'message': 'Redis is working properly' if is_connected else 'Redis is not available. Real-time features may be limited.'
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def online_users(request):
    """Get list of online users (mutual followers)"""
    user = request.user
    
    # Get mutual followers
    following_ids = UserFollowing.objects.filter(user=user).values_list('following_user_id', flat=True)
    mutual_followers = User.objects.filter(
        id__in=following_ids,
        following__following_user=user
    ).values_list('id', flat=True)
    
    # Get all conversation participants
    conversations = Conversation.objects.filter(participants=user)
    participant_ids = set()
    for conv in conversations:
        other_participant = conv.participants.exclude(id=user.id).first()
        if other_participant:
            participant_ids.add(other_participant.id)
    
    # Combine all user IDs to check
    all_user_ids = list(set(mutual_followers) | participant_ids)
    
    # Check which ones are online
    online_user_ids = redis_client.get_online_users(all_user_ids)
    
    return Response({
        'online_users': online_user_ids,
        'count': len(online_user_ids),
        'redis_connected': redis_client.is_connected()
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def unread_messages(request):
    """Get unread message counts for all conversations"""
    user = request.user
    
    # Get user's conversations
    conversations = Conversation.objects.filter(participants=user)
    
    unread_data = []
    total_unread = 0
    
    for conversation in conversations:
        count = redis_client.get_unread_count(user.id, conversation.id)
        if count > 0:
            other_participant = conversation.get_other_participant(user)
            unread_data.append({
                'conversation_id': conversation.id,
                'unread_count': count,
                'other_user': {
                    'id': other_participant.id,
                    'username': other_participant.username,
                }
            })
            total_unread += count
    
    return Response({
        'unread_conversations': unread_data,
        'total_unread': total_unread,
        'redis_connected': redis_client.is_connected()
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_conversation_read(request, conversation_id):
    """Mark all messages in a conversation as read"""
    user = request.user
    
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        
        # Check if user is participant
        if not conversation.can_user_access(user):
            return Response(
                {'error': 'You do not have access to this conversation'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Reset unread counter in Redis
        redis_client.reset_unread(user.id, conversation_id)
        
        return Response({
            'message': 'Conversation marked as read',
            'conversation_id': conversation_id
        })
        
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Conversation not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def typing_users(request, conversation_id):
    """Get list of users currently typing in a conversation"""
    user = request.user
    
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        
        # Check if user is participant
        if not conversation.can_user_access(user):
            return Response(
                {'error': 'You do not have access to this conversation'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get typing users from Redis
        typing_user_ids = redis_client.get_typing_users(conversation_id)
        
        # Exclude current user
        typing_user_ids = [uid for uid in typing_user_ids if uid != user.id]
        
        # Get user details
        typing_users_data = []
        if typing_user_ids:
            typing_users = User.objects.filter(id__in=typing_user_ids)
            typing_users_data = [{
                'id': u.id,
                'username': u.username,
            } for u in typing_users]
        
        return Response({
            'typing_users': typing_users_data,
            'count': len(typing_users_data)
        })
        
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Conversation not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cached_messages(request, conversation_id):
    """Get cached messages from Redis"""
    user = request.user
    
    try:
        conversation = Conversation.objects.get(id=conversation_id)
        
        # Check if user is participant
        if not conversation.can_user_access(user):
            return Response(
                {'error': 'You do not have access to this conversation'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get cached messages from Redis
        limit = int(request.GET.get('limit', 50))
        messages = redis_client.get_cached_messages(conversation_id, limit)
        
        return Response({
            'messages': messages,
            'count': len(messages),
            'cached': True,
            'redis_connected': redis_client.is_connected()
        })
        
    except Conversation.DoesNotExist:
        return Response(
            {'error': 'Conversation not found'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def heartbeat(request):
    """Update user's online status (heartbeat endpoint)"""
    user = request.user
    redis_client.set_user_online(user.id, expire_seconds=300)  # 5 minutes
    
    return Response({
        'status': 'online',
        'timestamp': timezone.now().isoformat()
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def online_status(request):
    """Get online status for all mutual followers and conversation participants"""
    from .models import UserFollowing, Conversation
    
    # Get all mutual followers
    following_ids = UserFollowing.objects.filter(user=request.user).values_list('following_user_id', flat=True)
    mutual_followers = User.objects.filter(
        id__in=following_ids,
        following__following_user=request.user
    ).values_list('id', flat=True)
    
    # Get all conversation participants
    conversations = Conversation.objects.filter(participants=request.user)
    participant_ids = set()
    for conv in conversations:
        other_participant = conv.participants.exclude(id=request.user.id).first()
        if other_participant:
            participant_ids.add(other_participant.id)
    
    # Combine all user IDs to check
    all_user_ids = list(set(mutual_followers) | participant_ids)
    
    # Check which users are online
    online_users = redis_client.get_online_users(all_user_ids)
    
    return Response({
        'online_users': online_users
    })
