from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class profile(models.Model):
    ROLE_CHOICES=[
        ('STUDENT','Student'),
        ('FACULTY','Faculty'),
        ('ADMIN','Admin'),
    ]
    user =models.OneToOneField(User,on_delete=models.CASCADE)
    role = models.CharField(max_length=50,choices=ROLE_CHOICES)
    roll_number = models.CharField(max_length=50,blank=True,null=True)
    employee_id = models.CharField(max_length=50,blank=True,null=True)
    department = models.CharField(max_length=50)
    def __str__(self):
        return self.user.username

class Attendance(models.Model):

    STATUS_CHOICES = [
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
    ]

    student = models.ForeignKey(
        profile,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )

    date = models.DateField()

    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES
    )

    marked_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True
    )

    session = models.ForeignKey(
        'AttendanceSession',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='attendance_records'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['student', 'session'],
                name='unique_student_attendance_per_session'
            )
        ]
class AttendanceSession(models.Model):
    faculty = models.ForeignKey(User, on_delete=models.CASCADE)
    department = models.CharField(max_length=100)
    session_date = models.DateField(default=timezone.now)
    start_time = models.TimeField(default=timezone.localtime)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    session_code = models.CharField(max_length=100, unique=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    allowed_radius = models.IntegerField(default=100)

    def __str__(self):
        return f"{self.department} - {self.session_date} - {self.faculty.username}"
class FaceProfile(models.Model):
    student = models.OneToOneField(
        profile,
        on_delete=models.CASCADE,
        related_name='face_profile'
    )

    face_embedding = models.JSONField()

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Face Profile - {self.student.user.username}"
    
# Create your models here.
