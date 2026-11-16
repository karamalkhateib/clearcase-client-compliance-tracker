from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import Client


class StaffAuthenticationForm(AuthenticationForm):
    error_messages = {'invalid_login': 'Sign-in failed. Check your details or contact your administrator.',
                      'inactive': 'Sign-in failed. Check your details or contact your administrator.'}

    def confirm_login_allowed(self, user):
        if not user.is_active or not user.is_staff:
            raise forms.ValidationError(self.error_messages['invalid_login'], code='invalid_login')


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['name', 'email', 'country']
        labels = {'name': 'Full name', 'email': 'Email address', 'country': 'Country of residence'}
        widgets = {'name': forms.TextInput(attrs={'autocomplete': 'name'}),
                   'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
                   'country': forms.TextInput(attrs={'autocomplete': 'country-name'})}

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()
