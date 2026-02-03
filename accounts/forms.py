from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm, PasswordChangeForm
from django.contrib.auth import password_validation
from .models import CustomUser, UserLocation, EmailVerificationToken
from django.utils.translation import gettext_lazy as _
from django.core.validators import RegexValidator
import re

TAILWIND_FIELD_CLASS = "appearance-none block w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-md shadow-sm placeholder-gray-400 focus:outline-none focus:ring-primary-500 focus:border-primary-500 dark:bg-gray-700 dark:text-white sm:text-sm"

class CustomUserCreationForm(UserCreationForm):
    """A form for creating new users with email as the primary identifier."""
    email = forms.EmailField(
        label=_("Email"),
        max_length=254,
        widget=forms.EmailInput(attrs={'autocomplete': 'email', 'class': TAILWIND_FIELD_CLASS}),
        help_text=_("Required. Enter a valid email address.")
    )
    
    username = forms.CharField(
        label=_("Username"),
        max_length=30,
        widget=forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS}),
        help_text=_("Required. 30 characters or fewer. Letters, digits and @/./+/-/_ only."),
    )
    
    password1 = forms.CharField(
        label=_("Password"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': TAILWIND_FIELD_CLASS}),
        help_text=password_validation.password_validators_help_text_html(),
    )
    
    password2 = forms.CharField(
        label=_("Password confirmation"),
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': TAILWIND_FIELD_CLASS}),
        strip=False,
        help_text=_("Enter the same password as before, for verification."),
    )
    
    class Meta:
        model = CustomUser
        fields = ("email", "username")
        
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            email = email.lower()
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
        widget=forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS}),
    )
    
    last_name = forms.CharField(
        label=_("Last Name"),
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS}),
    )
    
    phone_number = forms.CharField(
        label=_("Phone Number"),
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS, 'placeholder': 'Enter your phone number'}),
    )
    
    date_of_birth = forms.DateField(
        label=_("Date of Birth"),
        required=False,
        widget=forms.DateInput(attrs={'class': TAILWIND_FIELD_CLASS, 'type': 'date'}),
    )
    
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'phone_number', 'profile_picture', 'bio', 'date_of_birth']
        widgets = {
            'bio': forms.Textarea(attrs={'class': TAILWIND_FIELD_CLASS, 'rows': 4, 'placeholder': 'Tell us about yourself'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If an instance is provided, populate the form fields with existing data
        if self.instance and self.instance.pk:
            self.fields['first_name'].initial = self.instance.first_name or ''
            self.fields['last_name'].initial = self.instance.last_name or ''
            self.fields['phone_number'].initial = self.instance.phone_number or ''
            self.fields['bio'].initial = self.instance.bio or ''
            if self.instance.date_of_birth:
                self.fields['date_of_birth'].initial = self.instance.date_of_birth

class UserLocationForm(forms.ModelForm):
    """A form for updating user location information."""
    class Meta:
        model = UserLocation
        fields = ['address', 'city', 'country', 'postal_code', 'latitude', 'longitude']
        widgets = {
            'address': forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS, 'id': 'autocomplete'}),
            'city': forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS, 'id': 'locality'}),
            'country': forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS, 'id': 'country'}),
            'postal_code': forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS, 'id': 'postal_code'}),
            'latitude': forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS, 'id': 'id_latitude', 'placeholder': 'e.g. 27.7172'}),
            'longitude': forms.TextInput(attrs={'class': TAILWIND_FIELD_CLASS, 'id': 'id_longitude', 'placeholder': 'e.g. 85.3240'}),
        }

class CustomPasswordChangeForm(PasswordChangeForm):
    """A form for changing a user's password with proper styling."""
    old_password = forms.CharField(
        label=_("Old password"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password', 'class': TAILWIND_FIELD_CLASS}),
    )
    
    new_password1 = forms.CharField(
        label=_("New password"),
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': TAILWIND_FIELD_CLASS}),
        help_text=password_validation.password_validators_help_text_html(),
    )
    
    new_password2 = forms.CharField(
        label=_("New password confirmation"),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password', 'class': TAILWIND_FIELD_CLASS}),
    )


class EmailVerificationForm(forms.Form):
    """Form for entering email verification code."""
    code = forms.CharField(
        label=_("Verification Code"),
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': TAILWIND_FIELD_CLASS + ' text-center',
            'placeholder': '000000',
            'autocomplete': 'off',
            'inputmode': 'numeric',
            'maxlength': '6',
            'style': 'font-size: 24px; letter-spacing: 10px; font-weight: bold;'
        }),
        help_text=_("Enter the 6-digit code sent to your email."),
    )
    
    def clean_code(self):
        code = self.cleaned_data.get('code')
        if not code.isdigit():
            raise forms.ValidationError(_("Code must contain only digits."))
        return code


class PasswordResetForm(forms.Form):
    """Form for requesting password reset."""
    email = forms.EmailField(
        label=_("Email Address"),
        max_length=254,
        widget=forms.EmailInput(attrs={
            'autocomplete': 'email',
            'class': TAILWIND_FIELD_CLASS,
            'placeholder': _('Enter your email address')
        }),
        help_text=_("Enter the email address associated with your account."),
    )


class PasswordResetCodeForm(forms.Form):
    """Form for entering password reset code."""
    code = forms.CharField(
        label=_("Reset Code"),
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': TAILWIND_FIELD_CLASS + ' text-center',
            'placeholder': '000000',
            'autocomplete': 'off',
            'inputmode': 'numeric',
            'maxlength': '6',
            'style': 'font-size: 24px; letter-spacing: 10px; font-weight: bold;'
        }),
        help_text=_("Enter the 6-digit code sent to your email."),
    )
    
    def clean_code(self):
        code = self.cleaned_data.get('code')
        if not code.isdigit():
            raise forms.ValidationError(_("Code must contain only digits."))
        return code


class SetNewPasswordForm(forms.Form):
    """Form for setting a new password after code verification."""
    new_password1 = forms.CharField(
        label=_("New Password"),
        strip=False,
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': TAILWIND_FIELD_CLASS,
            'placeholder': _('Enter new password')
        }),
        help_text=_("Password must be at least 8 characters long."),
    )
    
    new_password2 = forms.CharField(
        label=_("Confirm New Password"),
        strip=False,
        widget=forms.PasswordInput(attrs={
            'autocomplete': 'new-password',
            'class': TAILWIND_FIELD_CLASS,
            'placeholder': _('Confirm new password')
        }),
    )
    
    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('new_password1')
        password2 = cleaned_data.get('new_password2')
        
        if password1 and password2:
            if password1 != password2:
                raise forms.ValidationError(_("The passwords do not match."))
            
            if len(password1) < 8:
                raise forms.ValidationError(_("Password must be at least 8 characters long."))
        
        return cleaned_data
