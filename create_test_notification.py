import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'bim_resource_share.settings')
django.setup()

from accounts.models import CustomUser
from core.models import Notification

# Get the users
try:
    sujen = CustomUser.objects.get(username='sujen')
    doe = CustomUser.objects.get(username='doe')
    
    # Create a test notification
    notification = Notification.objects.create(
        recipient=sujen,
        sender=doe,
        notification_type='material_request',
        message='Thanks for donating the book! Your contribution helps the community.'
    )
    
    print(f"✅ Notification created successfully!")
    print(f"   Recipient: {sujen.username}")
    print(f"   Sender: {doe.username}")
    print(f"   Message: {notification.message}")
    print(f"   Type: {notification.notification_type}")
    print(f"   Created at: {notification.created_at}")
    
except CustomUser.DoesNotExist as e:
    print(f"❌ Error: User not found - {e}")
    print("\nAvailable users:")
    for user in CustomUser.objects.all()[:10]:
        print(f"   - {user.username}")
