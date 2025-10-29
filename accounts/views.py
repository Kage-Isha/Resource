from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.http import JsonResponse
from django.views.generic import CreateView, UpdateView, DetailView, TemplateView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import PasswordChangeView

from .models import CustomUser, UserLocation
from .forms import (
    CustomUserCreationForm, 
    UserProfileForm, 
    UserLocationForm, 
    CustomPasswordChangeForm
)
from django.contrib.auth import login as auth_login

class SignUpView(CreateView):
    """View for user registration - Step 1: Account creation."""
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('accounts:signup_profile')
    template_name = 'accounts/signup.html'
    
    def form_valid(self, form):
        # Save user but don't commit yet - we'll add profile info in step 2
        user = form.save(commit=False)
        user.save()
        # Store user ID in session for step 2
        self.request.session['signup_user_id'] = user.id
        messages.success(
            self.request, 
            _('Account created! Now complete your profile.')
        )
        return redirect(self.success_url)

def signup_profile_view(request):
    """Step 2: Complete profile information after account creation."""
    # Get the newly created user from session
    user_id = request.session.get('signup_user_id')
    
    if not user_id:
        messages.error(request, 'Please sign up first.')
        return redirect('accounts:signup')
    
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Log the user in automatically with backend specified
    user.backend = 'django.contrib.auth.backends.ModelBackend'
    auth_login(request, user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            # Clear session data
            del request.session['signup_user_id']
            messages.success(request, _('Profile completed! Welcome to BIM Resource Share.'))
            return redirect('core:home')
    else:
        form = UserProfileForm(instance=user)
    
    return render(request, 'accounts/signup_profile.html', {'form': form})

class ProfileView(LoginRequiredMixin, DetailView):
    """View for displaying user profile."""
    model = CustomUser
    template_name = 'accounts/profile.html'
    context_object_name = 'profile_user'
    
    def get_object(self):
        return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from core.models import UserFollowing
        
        # Get follower and following counts
        profile_user = self.get_object()
        context['followers_count'] = UserFollowing.objects.filter(following_user=profile_user).count()
        context['following_count'] = UserFollowing.objects.filter(user=profile_user).count()
        
        return context

class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    """View for updating user profile."""
    model = CustomUser
    form_class = UserProfileForm
    template_name = 'accounts/profile_edit.html'
    
    def get_object(self):
        return self.request.user
    
    def get_success_url(self):
        # Check if there's a 'next' parameter to redirect back
        next_url = self.request.GET.get('next') or self.request.POST.get('next')
        if next_url:
            return next_url
        return reverse_lazy('accounts:profile', kwargs={'pk': self.request.user.pk})
    
    def form_valid(self, form):
        messages.success(self.request, _('Your profile has been updated!'))
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Pass the 'next' parameter to the template
        context['next'] = self.request.GET.get('next', '')
        return context

class LocationUpdateView(LoginRequiredMixin, UpdateView):
    """View for updating user location."""
    model = UserLocation
    form_class = UserLocationForm
    template_name = 'accounts/location_edit.html'
    
    def get_object(self):
        obj, created = UserLocation.objects.get_or_create(user=self.request.user)
        return obj
    
    def get_success_url(self):
        # Check if there's a 'next' parameter to redirect back
        next_url = self.request.GET.get('next') or self.request.POST.get('next')
        if next_url:
            return next_url
        return reverse_lazy('accounts:profile', kwargs={'pk': self.request.user.pk})
    
    def form_valid(self, form):
        # Save the location data
        location = form.save(commit=False)
        location.user = self.request.user
        location.save()
        
        # Update the user's location fields
        user = self.request.user
        user.latitude = location.latitude
        user.longitude = location.longitude
        user.save()
        
        messages.success(self.request, _('Your location has been updated!'))
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Pass the 'next' parameter to the template
        context['next'] = self.request.GET.get('next', '')
        return context

class CustomPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    """View for changing user password."""
    form_class = CustomPasswordChangeForm
    template_name = 'accounts/password_change.html'
    
    def get_success_url(self):
        # Check if there's a 'next' parameter to redirect back
        next_url = self.request.GET.get('next') or self.request.POST.get('next')
        if next_url:
            return next_url
        return reverse_lazy('accounts:profile', kwargs={'pk': self.request.user.pk})
    
    def form_valid(self, form):
        messages.success(self.request, _('Your password was successfully updated!'))
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Pass the 'next' parameter to the template
        context['next'] = self.request.GET.get('next', '')
        return context

def custom_login(request):
    """Custom login view to handle authentication."""
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        user = authenticate(request, email=email, password=password)
        
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next', 'core:home')
            messages.success(request, _('You have been logged in successfully!'))
            return redirect(next_url)
        else:
            messages.error(request, _('Invalid email or password. Please try again.'))
    
    return render(request, 'accounts/login.html')

def custom_logout(request):
    """Custom logout view."""
    logout(request)
    messages.success(request, _('You have been logged out successfully.'))
    return redirect('core:home')

@login_required
def profile_redirect(request):
    """Redirect to the user's profile page."""
    return redirect('accounts:profile', pk=request.user.pk)

@login_required
def delete_account(request):
    """View for deleting user account."""
    if request.method == 'POST':
        user = request.user
        user.is_active = False
        user.save()
        logout(request)
        messages.success(request, _('Your account has been deleted successfully.'))
        return redirect('core:home')
    
    return render(request, 'accounts/account_confirm_delete.html')

# API Views
@login_required
def check_username_availability(request):
    """Check if a username is available."""
    username = request.GET.get('username', None)
    data = {
        'is_taken': CustomUser.objects.filter(username__iexact=username).exists()
    }
    return JsonResponse(data)

@login_required
def check_email_availability(request):
    """Check if an email is available."""
    email = request.GET.get('email', None)
    data = {
        'is_taken': CustomUser.objects.filter(email__iexact=email).exists()
    }
    return JsonResponse(data)
