"""
Check user types in the database
Run with: python manage.py shell < check_users.py
"""
from accounts.models import CustomUser

print("\n=== User Statistics ===")
total = CustomUser.objects.count()
superadmins = CustomUser.objects.filter(is_superuser=True).count()
staff = CustomUser.objects.filter(is_staff=True, is_superuser=False).count()
regular = CustomUser.objects.filter(is_staff=False, is_superuser=False).count()

print(f"Total users: {total}")
print(f"Superadmins: {superadmins}")
print(f"Staff admins: {staff}")
print(f"Regular users: {regular}")

print("\n=== All Users ===")
for user in CustomUser.objects.all():
    user_type = "Superadmin" if user.is_superuser else ("Staff Admin" if user.is_staff else "Regular User")
    print(f"{user.username} ({user.email}) - {user_type}")
