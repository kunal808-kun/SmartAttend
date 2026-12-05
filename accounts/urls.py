from django.urls import path
from . import views
urlpatterns = [
    path('register/',views.register_view,name='register'),
    path('login/',views.login_view,name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/',views.dashboard_view,name='dashboard'),
    path('mark_attendance/', views.mark_attendance, name='mark_attendance'),
    path(
    'student-attendance/',
    views.student_attendance_view,
    name='student_attendance'
),
path('faculty-attendance/', views.faculty_attendance_view, name='faculty_attendance'),
path('export-attendance/', views.export_attendance_csv, name='export_attendance'),
path('create-session/', views.create_attendance_session, name='create_session'),
path('scan-attendance/', views.scan_attendance_view, name='scan_attendance'),
path('manage-users/', views.manage_users_view, name='manage_users'),
path('delete-user/<int:user_id>/', views.delete_user_view, name='delete_user'),
path('admin-attendance/', views.admin_attendance_view, name='admin_attendance'),
path('admin-export-attendance/', views.admin_export_attendance, name='admin_export_attendance'),
path('department-report/', views.department_report_view, name='department_report'),
path('student-report/', views.student_report_view, name='student_report'),
path('attendance-chart/', views.attendance_chart_view, name='attendance_chart'),
path('edit-user/<int:user_id>/', views.edit_user_view, name='edit_user'),
path('faculty-sessions/', views.faculty_sessions_view, name='faculty_sessions'),
path(
    'close-session/<int:session_id>/',
    views.close_attendance_session,
    name='close_session'
),
path('register-face/', views.register_face, name='register_face'),
path(
    'register-face-existing/',
    views.student_face_registration_view,
    name='student_face_registration'
),
]
