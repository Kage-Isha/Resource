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
from functools import wraps

from .models import CustomUser, UserLocation, PasswordResetCode
from .forms import (
    CustomUserCreationForm, 
    UserProfileForm, 
    UserLocationForm, 
    CustomPasswordChangeForm,
    EmailVerificationForm,
    PasswordResetForm,
    PasswordResetCodeForm,
    SetNewPasswordForm
)
from django.contrib.auth import login as auth_login
from .email_verification import send_verification_email, verify_email_code, resend_verification_email
from .password_reset import send_password_reset_email, verify_password_reset_code, reset_password, resend_password_reset_code


def no_cache(view_func):
    """Decorator to prevent caching of view responses"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        response = view_func(request, *args, **kwargs)
        response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response
    return wrapper

class SignUpView(CreateView):
    """View for user registration - Step 1: Account creation."""
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('accounts:signup_profile')
    template_name = 'accounts/signup.html'
    
    def dispatch(self, request, *args, **kwargs):
        """Redirect logged-in users to home page."""
        if request.user.is_authenticated:
            return redirect('core:home')
        return super().dispatch(request, *args, **kwargs)
    
    def form_valid(self, form):
        # Save user but don't commit yet
        user = form.save(commit=False)
        user.is_active = False  # Deactivate until email is verified
        user.save()
        
        # Send verification code
        email_sent = send_verification_email(user, user.email, self.request)
        
        if not email_sent:
            # If email fails, delete the user and show error
            user.delete()
            messages.error(self.request, 'Failed to send verification email. Please try again.')
            return redirect('accounts:signup')
        
        # Store user ID in session for verification step
        self.request.session['signup_user_id'] = user.id
        messages.success(self.request, 'Account created! Check your email for the verification code.')
        return redirect('accounts:verify_email_code')

def signup_profile_view(request):
    """Step 2: Complete profile information after account creation."""
    # Get the newly created user from session
    user_id = request.session.get('signup_user_id')
    
    if not user_id:
        return redirect('accounts:signup')
    
    user = get_object_or_404(CustomUser, id=user_id)
    
    # Check if email is verified
    if not user.is_verified:
        messages.warning(request, 'Please verify your email first. Check your inbox for the verification link.')
        return redirect('accounts:resend_verification')
    
    # Log the user in only after email verification
    user.backend = 'django.contrib.auth.backends.ModelBackend'
    auth_login(request, user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            # Clear session data
            del request.session['signup_user_id']
            return redirect('core:home')
    else:
        form = UserProfileForm(instance=user)
    
    return render(request, 'accounts/signup_profile.html', {'form': form})

class ProfileView(LoginRequiredMixin, DetailView):
    """View for displaying user profile - redirects to core:profile."""
    model = CustomUser
    
    def get(self, request, *args, **kwargs):
        # Redirect to core:profile using username instead of pk
        user = self.request.user
        return redirect('core:profile', username=user.username)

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
        return reverse_lazy('core:profile', kwargs={'username': self.request.user.username})
    
    def form_valid(self, form):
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
        return reverse_lazy('core:profile', kwargs={'username': self.request.user.username})
    
    def form_valid(self, form):
        # Save the location data to UserLocation model
        location = form.save(commit=False)
        location.user = self.request.user
        location.save()
        
        # Note: Location data is stored in UserLocation model, not CustomUser
        # The user_location relation provides access via request.user.user_location
        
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
        return reverse_lazy('core:profile', kwargs={'username': self.request.user.username})
    
    def form_valid(self, form):
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Pass the 'next' parameter to the template
        context['next'] = self.request.GET.get('next', '')
        return context

@no_cache
def custom_login(request):
    """Custom login view to handle authentication."""
    # Redirect logged-in users to home page
    if request.user.is_authenticated:
        return redirect('core:home')
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password')
        
        if not email or not password:
            messages.error(request, 'Please provide both email and password.')
            return render(request, 'accounts/login.html')
        
        user = authenticate(request, email=email, password=password)
        
        if user is not None:
            # Check if email is verified before allowing login
            if not user.is_verified:
                messages.error(request, 'Please verify your email first. Check your inbox for the verification code.')
                return redirect('accounts:resend_verification')
            
            login(request, user)
            next_url = request.GET.get('next', 'core:home')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid email or password. Please try again.')
    
    return render(request, 'accounts/login.html')

def custom_logout(request):
    """Custom logout view with complete session termination and history clearing."""
    # Clear all session data
    request.session.flush()
    
    # Perform logout
    logout(request)
    
    # Render intermediate page with JavaScript to clear browser history
    response = render(request, 'accounts/logout.html')
    
    # Aggressive cache prevention headers
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, private, post-check=0, pre-check=0'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    
    # Delete session cookie
    response.delete_cookie('sessionid')
    
    return response

@login_required
def profile_redirect(request):
    """Redirect to the user's profile page."""
    return redirect('core:profile', username=request.user.username)

@login_required
def delete_account(request):
    """View for deleting user account."""
    if request.method == 'POST':
        user = request.user
        user.is_active = False
        user.save()
        logout(request)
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


def verify_email_code_view(request):
    """Verify email using code entered by user."""
    # Get user from session
    user_id = request.session.get('signup_user_id')
    
    if not user_id:
        messages.error(request, 'Please register first.')
        return redirect('accounts:signup')
    
    user = get_object_or_404(CustomUser, id=user_id)
    
    if request.method == 'POST':
        form = EmailVerificationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            success, message, verified_user = verify_email_code(user, code)
            
            if success:
                messages.success(request, message)
                # Clear session and redirect to profile completion
                return redirect('accounts:signup_profile')
            else:
                messages.error(request, message)
    else:
        form = EmailVerificationForm()
    
    return render(request, 'accounts/verify_email_code.html', {'form': form, 'email': user.email})


def verify_email(request, token):
    """Verify email using token (legacy - kept for backward compatibility)."""
    # This is kept for backward compatibility but redirects to code verification
    messages.info(request, 'Please use the code verification method.')
    return redirect('accounts:verify_email_code')


def resend_verification(request):
    """Resend verification email."""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        try:
            user = CustomUser.objects.get(email=email)
            if user.is_verified:
                messages.info(request, 'Your email is already verified.')
            else:
                success, message = resend_verification_email(user, request)
                if success:
                    messages.success(request, message)
                else:
                    messages.error(request, 'Failed to send verification email.')
        except CustomUser.DoesNotExist:
            messages.error(request, 'No user found with this email.')
        
        return redirect('accounts:login')
    
    return render(request, 'accounts/resend_verification.html')


# ============================================================================
# PASSWORD RESET VIEWS (Code-based system, similar to email verification)
# ============================================================================

def password_reset_request(request):
    """Request password reset - Step 1: Enter email."""
    if request.user.is_authenticated:
        return redirect('core:home')
    
    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].lower()
            try:
                user = CustomUser.objects.get(email=email)
                # Send password reset code
                email_sent = send_password_reset_email(user, email, request)
                
                if email_sent:
                    # Store user ID in session for code verification step
                    request.session['password_reset_user_id'] = user.id
                    messages.success(request, 'Password reset code sent! Check your email.')
                    return redirect('accounts:password_reset_code')
                else:
                    messages.error(request, 'Failed to send password reset email. Please try again.')
            except CustomUser.DoesNotExist:
                # For security, don't reveal if email exists
                messages.success(request, 'If an account exists with that email, you will receive a password reset code.')
                return redirect('accounts:login')
    else:
        form = PasswordResetForm()
    
    return render(request, 'accounts/password_reset_request.html', {'form': form})


def password_reset_code_view(request):
    """Verify password reset code - Step 2: Enter code."""
    # Get the user from session
    user_id = request.session.get('password_reset_user_id')
    
    if not user_id:
        messages.error(request, 'Please request a password reset first.')
        return redirect('accounts:password_reset_request')
    
    try:
        user = CustomUser.objects.get(id=user_id)
    except CustomUser.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('accounts:password_reset_request')
    
    if request.method == 'POST':
        form = PasswordResetCodeForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            success, message = verify_password_reset_code(user, code)
            
            if success:
                messages.success(request, message)
                request.session['password_reset_verified'] = True
                return redirect('accounts:password_reset_new_password')
            else:
                messages.error(request, message)
    else:
        form = PasswordResetCodeForm()
    
    return render(request, 'accounts/password_reset_code.html', {
        'form': form,
        'email': user.email
    })


def password_reset_new_password(request):
    """Set new password - Step 3: Enter new password."""
    # Check if code was verified
    if not request.session.get('password_reset_verified'):
        messages.error(request, 'Please verify your reset code first.')
        return redirect('accounts:password_reset_request')
    
    # Get the user from session
    user_id = request.session.get('password_reset_user_id')
    
    if not user_id:
        messages.error(request, 'Session expired. Please request a password reset again.')
        return redirect('accounts:password_reset_request')
    
    try:
        user = CustomUser.objects.get(id=user_id)
    except CustomUser.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('accounts:password_reset_request')
    
    if request.method == 'POST':
        form = SetNewPasswordForm(request.POST)
        if form.is_valid():
            new_password = form.cleaned_data['new_password1']
            success, message = reset_password(user, new_password)
            
            if success:
                messages.success(request, 'Password reset successfully! You can now log in with your new password.')
                # Clear session data
                del request.session['password_reset_user_id']
                del request.session['password_reset_verified']
                return redirect('accounts:login')
            else:
                messages.error(request, message)
    else:
        form = SetNewPasswordForm()
    
    return render(request, 'accounts/password_reset_new_password.html', {'form': form})
