from django.db.models.signals import post_save, post_delete, pre_save
from django.dispatch import receiver
from .models import Post, Like, Comment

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
