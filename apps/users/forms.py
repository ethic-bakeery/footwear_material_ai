"""
Users App - Forms
Location: apps/users/forms.py

Forms for user registration, login, and profile management
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import UserProfile, SearchHistory


class UserRegistrationForm(UserCreationForm):
    """
    Extended registration form with additional fields
    """
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'Email address',
            'autocomplete': 'email'
        })
    )
    
    first_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'First name',
            'autocomplete': 'given-name'
        })
    )
    
    last_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Last name',
            'autocomplete': 'family-name'
        })
    )
    
    # Additional profile fields
    organization = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Organization (optional)',
            'autocomplete': 'organization'
        })
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={
                'placeholder': 'Username',
                'autocomplete': 'username'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Customize password field placeholders
        self.fields['password1'].widget.attrs.update({
            'placeholder': 'Password',
            'autocomplete': 'new-password'
        })
        self.fields['password2'].widget.attrs.update({
            'placeholder': 'Confirm password',
            'autocomplete': 'new-password'
        })
    
    def save(self, commit=True):
        """Save user and create associated profile"""
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        
        if commit:
            user.save()
            # Update profile with additional fields
            profile = user.profile
            profile.organization = self.cleaned_data.get('organization', '')
            profile.role = self.cleaned_data.get('role', '')
            profile.save()
        
        return user


class UserLoginForm(AuthenticationForm):
    """
    Custom login form with styled widgets
    """
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'placeholder': 'Username',
            'autocomplete': 'username'
        })
    )
    
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Password',
            'autocomplete': 'current-password'
        })
    )
    
    remember_me = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput()
    )


class UserProfileForm(forms.ModelForm):
    # Add User fields manually
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = UserProfile
        fields = [
            'first_name',
            'last_name',
            'email',
            'organization',
            'phone',
            'default_component',
            'default_footwear_type',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email

    def save(self, commit=True):
        profile = super().save(commit=False)

        user = profile.user
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']

        if commit:
            user.save()
            profile.save()

        return profile


class SearchHistoryFilterForm(forms.Form):
    """
    Form for filtering search history
    """
    search_type = forms.ChoiceField(
        choices=[('all', 'All Types')] + SearchHistory.SEARCH_TYPE_CHOICES,
        required=False,
        widget=forms.Select()
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'placeholder': 'From date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'placeholder': 'To date'
        })
    )
    
    target_component = forms.ChoiceField(
        choices=[
            ('all', 'All Components'),
            ('Upper', 'Upper'),
            ('Lining', 'Lining'),
            ('Insole', 'Insole'),
            ('Midsole', 'Midsole'),
            ('Outsole', 'Outsole'),
        ],
        required=False,
        widget=forms.Select()
    )


class SearchHistoryNoteForm(forms.ModelForm):
    """
    Simple form for adding/editing notes on search history entries
    """
    class Meta:
        model = SearchHistory
        fields = ['user_notes']
        widgets = {
            'notes': forms.Textarea(attrs={
                'placeholder': 'Add notes about this search...',
                'rows': 3
            })
        }