from django import forms
from .models import Issue
from .models import ResolutionReport
from users.models import User, Department
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

class IssueForm(forms.ModelForm):
    class Meta:
        model = Issue
        fields = [
            'title', 
            'description', 
            'category',
            'street_address',
            'city',
            'district',
            'state',
            'pincode',
            'image'
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter issue title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe the issue in detail'
            }),
            'category': forms.Select(attrs={
                'class': 'form-control'
            }),
            'street_address': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Street name/number'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., New Delhi'
            }),
            'district': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., South Delhi'
            }),
            'state': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Delhi'
            }),
            'pincode': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., 110001'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            if image.size > 5 * 1024 * 1024:  # 5MB limit
                raise ValidationError("Image size should not exceed 5MB")
            if not image.content_type.startswith('image'):
                raise ValidationError("Please upload a valid image file")
        return image


# Rename StaffForm to FieldOfficerForm
class FieldOfficerForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text="Password must be at least 8 characters long",
        required=True
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label="Confirm Password",
        required=True
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'department']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm:
            if password != password_confirm:
                raise ValidationError("Passwords do not match.")
            
            try:
                validate_password(password)
            except ValidationError as e:
                raise ValidationError(f"Password is too weak: {', '.join(e.messages)}")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'field_officer'  # Changed from 'staff' to 'field_officer'
        password = self.cleaned_data.get('password')
        
        if password:
            user.set_password(password)
        
        if commit:
            user.save()
        return user


# NEW FORM: Assign issues to field officers
class AssignIssueForm(forms.ModelForm):
    assigned_field_officer = forms.ModelChoiceField(
        queryset=User.objects.filter(role='field_officer'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        label="Assign to Field Officer"
    )

    class Meta:
        model = Issue
        fields = ['assigned_field_officer']  # Changed from 'assigned_staff'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_field_officer'].queryset = User.objects.filter(role='field_officer').select_related('department')

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class AssignDepartmentForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['department']
        widgets = {
            'department': forms.Select(attrs={'class': 'form-control'}),
        }

class UpdateFieldOfficerPasswordForm(forms.Form):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label="New Password",
        help_text="Password must be at least 8 characters long",
        required=True
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        label="Confirm Password",
        required=True
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm:
            if password != password_confirm:
                raise ValidationError("Passwords do not match.")
            
            try:
                validate_password(password)
            except ValidationError as e:
                raise ValidationError(f"Password is too weak: {', '.join(e.messages)}")

        return cleaned_data

class ResolutionReportForm(forms.ModelForm):
    class Meta:
        model = ResolutionReport
        # Fields the Field Officer is responsible for
        fields = ['action_taken', 'resolution_type', 'after_image', 'reason']
        widgets = {
            'action_taken': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 4, 
                'placeholder': 'Describe what steps were taken...'
            }),
            'resolution_type': forms.Select(attrs={'class': 'form-control', 'id': 'id_resolution_type'}),
            'after_image': forms.FileInput(attrs={'class': 'form-control'}),
            'reason': forms.Select(attrs={'class': 'form-control', 'id': 'id_reason'}),
        }

    def clean(self):
        cleaned = super().clean()
        rtype = cleaned.get('resolution_type')
        after = cleaned.get('after_image')
        reason = cleaned.get('reason')

        # Logic check: If resolved, must have an image
        if rtype in ('permanent', 'temporary') and not after:
            raise forms.ValidationError('An after image is required for permanent or temporary resolutions.')

        # Logic check: If not resolved, must provide a reason
        if rtype == 'not_resolved' and not reason:
            raise forms.ValidationError('A reason is required when resolution type is "Not Resolved".')

        return cleaned