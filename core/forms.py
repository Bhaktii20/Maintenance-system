"""
Forms for Smart College Maintenance Management System
"""
from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from .models import User, Complaint, Feedback, Assignment
from .utils import ai_predict_priority


# ─────────────────────────────────────────────
# Authentication Forms
# ─────────────────────────────────────────────
class StudentRegisterForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input', 'placeholder': 'Create a strong password'
        })
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input', 'placeholder': 'Repeat your password'
        })
    )

    class Meta:
        model = User
        fields = ['name', 'email', 'department', 'phone']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'College Email'}),
            'department': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Department / Course'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Phone Number'}),
        }

    def clean_password2(self):
        p1 = self.cleaned_data.get('password1')
        p2 = self.cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise ValidationError('Passwords do not match.')
        if p1 and len(p1) < 8:
            raise ValidationError('Password must be at least 8 characters.')
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'student'
        user.status = 'active'
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class StaffRegisterForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-input', 'placeholder': 'Create a strong password'})
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-input', 'placeholder': 'Repeat your password'})
    )

    class Meta:
        model = User
        fields = ['name', 'email', 'department', 'phone']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'Official Email'}),
            'department': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Department / Section'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Contact Number'}),
        }

    def clean_password2(self):
        p1 = self.cleaned_data.get('password1')
        p2 = self.cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise ValidationError('Passwords do not match.')
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'staff'
        user.status = 'inactive'  # Requires admin approval
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'Email Address', 'autofocus': True})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-input', 'placeholder': 'Password'})
    )


# ─────────────────────────────────────────────
# Complaint Forms
# ─────────────────────────────────────────────
class ComplaintForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ['complaint_type', 'description', 'building', 'floor', 'room', 'image']
        widgets = {
            'complaint_type': forms.Select(attrs={'class': 'form-select', 'id': 'id_complaint_type'}),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 4,
                'placeholder': 'Describe the issue in detail...',
                'id': 'id_description'
            }),
            'building': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g., Main Building, Hostel A'}),
            'floor': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g., Ground, 1st, 2nd'}),
            'room': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g., Lab 101, Room 204'}),
            'image': forms.FileInput(attrs={'class': 'form-file', 'accept': 'image/*'}),
        }
        labels = {
            'complaint_type': 'Issue Category',
            'description': 'Describe the Problem',
            'building': 'Building Name',
            'floor': 'Floor',
            'room': 'Room / Area',
            'image': 'Attach Photo (Optional)',
        }


class AdminComplaintUpdateForm(forms.ModelForm):
    class Meta:
        model = Complaint
        fields = ['priority', 'status']
        widgets = {
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class StaffUpdateForm(forms.ModelForm):
    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-textarea',
            'rows': 3,
            'placeholder': 'Add work remarks or notes...'
        })
    )

    class Meta:
        model = Complaint
        fields = ['status']
        widgets = {
            'status': forms.Select(
                choices=[
                    ('in_progress', 'In Progress'),
                    ('completed', 'Completed'),
                ],
                attrs={'class': 'form-select'}
            ),
        }


# ─────────────────────────────────────────────
# Assignment Form
# ─────────────────────────────────────────────
class AssignmentForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['staff'].queryset = User.objects.filter(
            role='staff', status='active'
        )
        self.fields['staff'].label_from_instance = lambda obj: f"{obj.name} ({obj.department or 'General'})"

    class Meta:
        model = Assignment
        fields = ['staff', 'notes']
        widgets = {
            'staff': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 2,
                'placeholder': 'Optional instructions for the staff member...'
            }),
        }


# ─────────────────────────────────────────────
# Feedback Form
# ─────────────────────────────────────────────
class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.HiddenInput(attrs={'id': 'rating-input'}),
            'comment': forms.Textarea(attrs={
                'class': 'form-textarea',
                'rows': 3,
                'placeholder': 'Share your experience (optional)...'
            }),
        }


# ─────────────────────────────────────────────
# User Management Forms (Admin)
# ─────────────────────────────────────────────
class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['name', 'email', 'department', 'phone', 'role', 'status']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input'}),
            'email': forms.EmailInput(attrs={'class': 'form-input'}),
            'department': forms.TextInput(attrs={'class': 'form-input'}),
            'phone': forms.TextInput(attrs={'class': 'form-input'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
