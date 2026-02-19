from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django.contrib.auth import get_user_model
from .models import CivilianProfile, Message, Department, FieldOfficerProfile

User = get_user_model()
class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')


class CustomAuthenticationForm(AuthenticationForm):
    class Meta:
        model = User
        fields = ('username', 'password')


# 🔥 THIS IS THE CORRECT PROFILE FORM
class CivilianProfileForm(forms.ModelForm):
    first_name = forms.CharField()
    last_name = forms.CharField()
    email = forms.EmailField()

    class Meta:
        model = CivilianProfile
        fields = [
            'age', 'job', 'phone',
            'house_name', 'city', 'district',
            'state', 'pincode'
        ]

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email
class SendMessageForm(forms.ModelForm):
    recipient_type = forms.ChoiceField(
        choices=Message.RECIPIENT_TYPE_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label="Send To:",
        initial='both'
    )
    
    class Meta:
        model = Message
        fields = ['recipient_type', 'title', 'message', 'message_type']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Message title'
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5,
                'placeholder': 'Type your message here'
            }),
            'message_type': forms.Select(attrs={'class': 'form-control'}),
        }
class FieldOfficerProfileForm(forms.ModelForm):
    first_name = forms.CharField()
    last_name = forms.CharField()
    email = forms.EmailField()
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)

    class Meta:
        model = FieldOfficerProfile
        fields = ['phone', 'bio', 'is_active']

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email
            self.fields['department'].initial = user.department
