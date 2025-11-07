from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

UserModel = get_user_model()


class EmailBackend(ModelBackend):
    """
    Custom authentication backend that allows users to log in using email or username.
    """
    def authenticate(self, request, username=None, password=None, email=None, **kwargs):
        if email is None:
            email = kwargs.get('email')
        
        # If email is provided, use it; otherwise use username
        if email:
            lookup_field = email
        else:
            lookup_field = username
            
        if lookup_field is None:
            return None
            
        try:
            # Try to fetch the user by searching for email or username (case-sensitive)
            user = UserModel.objects.get(
                Q(email__exact=lookup_field) | Q(username__exact=lookup_field)
            )
        except UserModel.DoesNotExist:
            # Run the default password hasher once to reduce the timing
            # difference between an existing and a nonexistent user
            UserModel().set_password(password)
            return None
        except UserModel.MultipleObjectsReturned:
            # If multiple users exist, return the first one
            user = UserModel.objects.filter(
                Q(email__exact=lookup_field) | Q(username__exact=lookup_field)
            ).first()
            
        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        
        return None
