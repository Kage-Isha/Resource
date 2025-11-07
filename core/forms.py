from django import forms
from django.core.validators import EmailValidator
from django.utils.translation import gettext_lazy as _

class ContactForm(forms.Form):
    """Contact form for the contact page"""
    name = forms.CharField(
        label=_('Your Name'),
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 dark:bg-gray-700 dark:text-white transition-colors',
            'placeholder': _('Enter your name'),
            'required': 'required',
        })
    )
    
    email = forms.EmailField(
        label=_('Email Address'),
        validators=[EmailValidator()],
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 dark:bg-gray-700 dark:text-white transition-colors',
            'placeholder': _('Enter your email'),
            'required': 'required',
        })
    )
    
    SUBJECT_CHOICES = [
        ('', _('Select a topic')),
        ('feedback', _('Feedback')),
        ('request', _('Request')),
        ('support', _('Technical Support')),
        ('other', _('Other')),
    ]
    
    subject = forms.ChoiceField(
        label=_('Topic'),
        choices=SUBJECT_CHOICES,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 dark:bg-gray-700 dark:text-white transition-colors',
            'required': 'required',
        })
    )
    
    message = forms.CharField(
        label=_('Your Message'),
        widget=forms.Textarea(attrs={
            'class': 'w-full px-4 py-3 border border-gray-300 dark:border-gray-600 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 dark:bg-gray-700 dark:text-white transition-colors resize-none',
            'rows': 6,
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
