from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import CustomUser, UserLocation
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django import forms

class CustomUserChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = CustomUser
        fields = '__all__'

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('email', 'username')

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm
    
    list_display = ('email', 'username', 'first_name', 'last_name', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('email',)
    
    fieldsets = (
        (None, {'fields': ('email', 'username', 'password')}),
        (_('Personal info'), {
            'fields': ('first_name', 'last_name', 'phone_number', 'profile_picture', 'bio', 'date_of_birth', 'current_semester')
        }),
        # Note: Location is managed via UserLocation model (see UserLocationAdmin)
        (_('Social'), {
            'fields': ('facebook_url', 'twitter_url', 'linkedin_url')
        }),
        (_('Donation Stats'), {
            'fields': ('successful_donations_count',)
        }),
        (_('Ban & Report Info'), {
            'fields': ('is_banned', 'ban_count', 'ban_reason', 'banned_at', 'report_count'),
            'classes': ('collapse',)
        }),
        (_('Permissions'), {
            'fields': ('is_active', 'is_verified', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (_('Important dates'), {
            'fields': ('last_login', 'date_joined', 'created_at', 'updated_at')
        }),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'password1', 'password2'),
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at', 'last_login', 'date_joined', 'banned_at', 'report_count', 'successful_donations_count')

@admin.register(UserLocation)
class UserLocationAdmin(admin.ModelAdmin):
    list_display = ('user', 'city', 'country', 'last_updated')
    search_fields = ('user__username', 'user__email', 'city', 'country')
    list_filter = ('country', 'city')
    readonly_fields = ('last_updated',)
