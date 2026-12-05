from django.contrib import admin
from .models import profile, Attendance, AttendanceSession

admin.site.register(profile)
admin.site.register(Attendance)
admin.site.register(AttendanceSession)
# Register your models here.
