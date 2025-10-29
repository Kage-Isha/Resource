"""
Test search functionality
Run with: python manage.py shell < test_search.py
"""
from accounts.models import CustomUser

print("\n=== Testing Search ===")
print(f"Total users: {CustomUser.objects.count()}")
print(f"Regular users: {CustomUser.objects.filter(is_staff=False, is_superuser=False).count()}")
print(f"Staff: {CustomUser.objects.filter(is_staff=True).count()}")
print(f"Superadmins: {CustomUser.objects.filter(is_superuser=True).count()}")

print("\n=== Regular Users ===")
regular_users = CustomUser.objects.filter(is_staff=False, is_superuser=False)
for user in regular_users:
    print(f"- {user.username} ({user.email})")

print("\n=== Search Test (username starts with 's') ===")
search_results = CustomUser.objects.filter(
    username__istartswith='s',
    is_staff=False,
    is_superuser=False
)
print(f"Found {search_results.count()} users")
for user in search_results:
    print(f"- {user.username}")
