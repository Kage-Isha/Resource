from django.core.management.base import BaseCommand
from django.db.models import Count
from core.models import Notification


class Command(BaseCommand):
    help = 'Remove duplicate follow notifications from the same user'

    def handle(self, *args, **options):
        self.stdout.write('Cleaning up duplicate notifications...')
        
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
            notifications_to_delete = notifications[1:]
            count = len(notifications_to_delete)
            
            if count > 0:
                for notif in notifications_to_delete:
                    notif.delete()
                deleted_count += count
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Deleted {count} duplicate notification(s) from sender ID {dup["sender"]} to recipient ID {dup["recipient"]}'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully cleaned up {deleted_count} duplicate notification(s)'
            )
        )
