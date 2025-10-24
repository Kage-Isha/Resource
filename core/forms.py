from django import forms
from django.core.validators import EmailValidator
from django.utils.translation import gettext_lazy as _

class ContactForm(forms.Form):
    """Contact form for the contact page"""
    name = forms.CharField(
        label=_('Your Name'),
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter your name'),
            'required': 'required',
        })
    )
    
    email = forms.EmailField(
        label=_('Email Address'),
        validators=[EmailValidator()],
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter your email'),
            'required': 'required',
        })
    )
    
    subject = forms.CharField(
        label=_('Subject'),
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': _('Enter subject'),
            'required': 'required',
        })
    )
    
    message = forms.CharField(
        label=_('Your Message'),
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 5,
            'placeholder': _('Enter your message here...'),
            'required': 'required',
        })
    )
    
    def clean_message(self):
        """Validate the message field"""
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise forms.ValidationError(_('Message is too short. Please provide more details.'))
        return message
