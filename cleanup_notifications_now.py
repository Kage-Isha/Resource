#!/usr/bin/env python
"""
Script to immediately clean up duplicate follow notifications.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from django.db.models import Count
from core.models import Notification

print('Cleaning up duplicate notifications...')
print('-' * 50)

# Find duplicate follow notifications (same recipient, sender, type, unread)
duplicates = Notification.objects.filter(
    notification_type='follow',
    is_read=False
).values('recipient', 'sender', 'notification_type').annotate(
    count=Count('id')
).filter(count__gt=1)

deleted_count = 0

for dup in duplicates:
    # Get all notifications matching this combination
    notifications = Notification.objects.filter(
        recipient_id=dup['recipient'],
        sender_id=dup['sender'],
        notification_type=dup['notification_type'],
        is_read=False
    ).order_by('-created_at')
    
    # Keep the most recent one, delete the rest
    notifications_to_delete = list(notifications[1:])
    count = len(notifications_to_delete)
    
    if count > 0:
        sender = notifications.first().sender
        recipient = notifications.first().recipient
        
        for notif in notifications_to_delete:
            notif.delete()
        
        deleted_count += count
        print(f'✓ Deleted {count} duplicate notification(s) from {sender.username} to {recipient.username}')

print('-' * 50)
print(f'✓ Successfully cleaned up {deleted_count} duplicate notification(s)')
print('\nDone! Refresh your notifications page to see the changes.')
