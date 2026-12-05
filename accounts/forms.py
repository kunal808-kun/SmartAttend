from django.contrib.auth.password_validation import validate_password
from django import forms
from django.contrib.auth.models import User
from .models import profile, AttendanceSession


class RegistrationForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput,
        min_length=8
    )

    role = forms.ChoiceField(
    choices=[
        ('STUDENT', 'Student'),
        ('FACULTY', 'Faculty'),
    ]
   )

    department = forms.CharField(
        max_length=100
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def clean_email(self):
        email = self.cleaned_data['email']

        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("This email is already registered.")

        return email
    def clean_password(self):
        password = self.cleaned_data['password']
        validate_password(password)
        return password


class AttendanceSessionForm(forms.ModelForm):

    class Meta:
        model = AttendanceSession
        fields = ['department']
