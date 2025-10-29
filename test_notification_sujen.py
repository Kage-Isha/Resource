import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from accounts.models import CustomUser
from core.models import Notification

def send_test_notification():
    """Send a test notification to sujen thanking for book donation"""
    try:
        # Get the user 'sujen'
        sujen = CustomUser.objects.get(username='sujen')
        print(f"Found user: {sujen.username} ({sujen.email})")
        
        # Create a thank you notification
        notification = Notification.objects.create(
            recipient=sujen,
            sender=None,  # System notification
            notification_type='material_request',
            message='Thank you for donating a book! Your contribution helps fellow students.'
        )
        
        print(f"✅ Notification created successfully!")
        print(f"   Notification ID: {notification.id}")
        print(f"   Recipient: {notification.recipient.username}")
        print(f"   Message: {notification.message}")
        print(f"   Created at: {notification.created_at}")
        print(f"   Is read: {notification.is_read}")
        
        # Check unread count
        unread_count = Notification.objects.filter(recipient=sujen, is_read=False).count()
        print(f"\n📬 Total unread notifications for {sujen.username}: {unread_count}")
        
    except CustomUser.DoesNotExist:
        print("❌ User 'sujen' not found in the database")
        print("\nAvailable users:")
        for user in CustomUser.objects.all()[:10]:
            print(f"   - {user.username} ({user.email})")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    send_test_notification()
