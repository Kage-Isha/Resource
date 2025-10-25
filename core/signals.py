from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from .models import Post, Like, Comment, Notification
from .material_models import MaterialRequest

@receiver([post_save, post_delete], sender=Like)
def update_like_count(sender, instance, **kwargs):
    """Update the like count for a post when a like is added or removed"""
    instance.post.update_like_count()

@receiver([post_save, post_delete], sender=Comment)
def update_comment_count(sender, instance, **kwargs):
    """Update the comment count for a post when a comment is added or removed"""
    instance.post.update_comment_count()

@receiver(pre_save, sender=Comment)
def update_comment_parent(sender, instance, **kwargs):
    """Update the comment count when a reply is added"""
    if instance.parent:
        instance.parent.post.update_comment_count()


# Material Request Notifications

@receiver(post_save, sender=MaterialRequest)
def notify_material_request(sender, instance, created, **kwargs):
    """Notify donor when someone requests their material"""
    if created and instance.status == 'pending':
        # Notify donor about new request
        Notification.objects.create(
            recipient=instance.material.donor,
            sender=instance.requester,
            notification_type='material_request',
            message=f'requested your material: {instance.material.title}'
        )


@receiver(post_save, sender=MaterialRequest)
def notify_request_status_change(sender, instance, created, **kwargs):
    """Notify requester when their request status changes"""
    if not created:  # Only for updates, not new requests
        if instance.status == 'approved':
            Notification.objects.create(
                recipient=instance.requester,
                sender=instance.material.donor,
                notification_type='request_approved',
                message=f'approved your request for: {instance.material.title}'
            )
        elif instance.status == 'rejected':
            Notification.objects.create(
                recipient=instance.requester,
                sender=instance.material.donor,
                notification_type='request_rejected',
                message=f'rejected your request for: {instance.material.title}'
            )
        elif instance.status == 'completed':
            Notification.objects.create(
                recipient=instance.requester,
                sender=instance.material.donor,
                notification_type='request_completed',
                message=f'marked your request as completed for: {instance.material.title}. Please confirm receipt.'
            )
