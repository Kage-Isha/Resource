from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, PasswordChangeForm
from django.contrib.auth import password_validation
from .models import CustomUser, UserLocation
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator
import re

class CustomUserCreationForm(UserCreationForm):
    """A form for creating new users with email as the primary identifier."""
    email = forms.EmailField(
        label=_("Email"),
        max_length=254,
        widget=forms.EmailInput(attrs={'autocomplete': 'email', 'class': 'form-control'}),
        help_text=_("Required. Enter a valid email address.")
    )
    
    username = forms.CharField(
        label=_("Username"),
        max_length=30,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        help_text=_("Required. 30 characters or fewer. Letters, digits and @/./+/-/_ only."),
    )
    
    password1 = forms.CharField(
        label=_("Password"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
        help_text=password_validation.password_validators_help_text_html(),
    )
    
    password2 = forms.CharField(
        label=_("Password confirmation"),
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
        strip=False,
        help_text=_("Enter the same password as before, for verification."),
    )
    
    class Meta:
        model = CustomUser
        fields = ("email", "username")
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError(_("A user with that email already exists."))
        return email
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if not re.match(r'^[\w.@+-]+$', username):
            raise forms.ValidationError(_(
                'Enter a valid username. This value may contain only letters, numbers ', 
                'and @/./+/-/_ characters.'
            ))
        if CustomUser.objects.filter(username=username).exists():
            raise forms.ValidationError(_("A user with that username already exists."))
        return username
    

class CustomUserChangeForm(UserChangeForm):
    """A form for updating users with proper password hashing."""
    class Meta:
        model = CustomUser
        fields = ('email', 'username', 'first_name', 'last_name', 'phone_number', 
                 'profile_picture', 'bio', 'date_of_birth')

class UserProfileForm(forms.ModelForm):
    """A form for updating user profile information."""
    first_name = forms.CharField(
        label=_("First Name"),
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    
    last_name = forms.CharField(
        label=_("Last Name"),
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    
    phone_number = forms.CharField(
        label=_("Phone Number"),
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your phone number'}),
    )
    
    date_of_birth = forms.DateField(
        label=_("Date of Birth"),
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )
    
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'phone_number', 'profile_picture', 'bio', 'date_of_birth']
        widgets = {
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Tell us about yourself'}),
        }

class UserLocationForm(forms.ModelForm):
    """A form for updating user location information."""
    class Meta:
        model = UserLocation
        fields = ['address', 'city', 'country', 'postal_code', 'latitude', 'longitude']
        widgets = {
            'address': forms.TextInput(attrs={'class': 'form-control', 'id': 'autocomplete'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'id': 'locality'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'id': 'country'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'id': 'postal_code'}),
            'latitude': forms.HiddenInput(attrs={'id': 'id_latitude'}),
            'longitude': forms.HiddenInput(attrs={'id': 'id_longitude'}),
        }

class CustomPasswordChangeForm(PasswordChangeForm):
    """A form for changing a user's password with proper styling."""
    old_password = forms.CharField(
        label=_("Old password"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password', 'class': 'form-control'}),
    )
    
    new_password1 = forms.CharField(
        label=_("New password"),
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
        strip=False,
        help_text=password_validation.password_validators_help_text_html(),
    )
    
    new_password2 = forms.CharField(
        label=_("New password confirmation"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': 'form-control'}),
    )
