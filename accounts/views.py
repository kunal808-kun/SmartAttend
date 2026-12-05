
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.utils import timezone
from django.db.models import Count, Q

from .forms import RegistrationForm, AttendanceSessionForm
from .models import profile, Attendance, AttendanceSession, FaceProfile

from datetime import timedelta
from io import BytesIO
import csv
import math
import uuid
import qrcode
import base64


def register_view(request):

    if request.method == 'POST':
        form = RegistrationForm(request.POST)

        if form.is_valid():

            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
                is_active=False if form.cleaned_data['role'] == 'STUDENT' else True
            )

            student_profile = profile.objects.create(
                user=user,
                role=form.cleaned_data['role'],
                department=form.cleaned_data['department']
            )

            if student_profile.role == 'STUDENT':
                request.session['pending_face_user_id'] = user.id
                return redirect('register_face')

            messages.success(
                request,
                'Registration successful! Please log in.'
            )

            return redirect('login')

        else:
            messages.error(
                request,
                'Registration failed. Please correct the errors.'
            )

    else:
        form = RegistrationForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )


def login_view(request):

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect('dashboard')

        else:
            messages.error(
                request,
                'Invalid username or password.'
            )
            return redirect('login')

    return render(request, 'accounts/login.html')


@login_required
def logout_view(request):

    logout(request)
    return redirect('login')


@login_required
def dashboard_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role == 'STUDENT':

        attendance_records = Attendance.objects.filter(
            student=user_profile
        ).order_by('-date')

        total_days = attendance_records.count()

        present_days = attendance_records.filter(
            status='PRESENT'
        ).count()

        percentage = (
            (present_days / total_days) * 100
            if total_days > 0 else 0
        )

        face_registered = FaceProfile.objects.filter(
            student=user_profile
        ).exists()

        return render(
            request,
            'accounts/student_dashboard.html',
            {
                'user_profile': user_profile,
                'attendance_records': attendance_records[:5],
                'total_days': total_days,
                'present_days': present_days,
                'percentage': percentage,
                'face_registered': face_registered,
            }
        )

    elif user_profile.role == 'FACULTY':

        return render(
            request,
            'accounts/faculty_dashboard.html',
            {
                'user_profile': user_profile
            }
        )

    elif user_profile.role == 'ADMIN':

        total_students = profile.objects.filter(
            role='STUDENT'
        ).count()

        total_faculty = profile.objects.filter(
            role='FACULTY'
        ).count()

        total_attendance = Attendance.objects.count()

        return render(
            request,
            'accounts/admin_dashboard.html',
            {
                'user_profile': user_profile,
                'total_students': total_students,
                'total_faculty': total_faculty,
                'total_attendance': total_attendance,
            }
        )


@login_required
def mark_attendance(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'FACULTY':
        return redirect('dashboard')

    students = profile.objects.filter(role='STUDENT')

    if request.method == 'POST':

        for student in students:
            status = request.POST.get(f'attendance_{student.id}')

            if status in ['PRESENT', 'ABSENT']:
                Attendance.objects.update_or_create(
                    student=student,
                    date=timezone.now().date(),
                    defaults={
                        'status': status,
                        'marked_by': request.user
                    }
                )

        messages.success(request, 'Attendance updated successfully!')
        return redirect('mark_attendance')

    return render(
        request,
        'accounts/mark_attendance.html',
        {'students': students}
    )


@login_required
def student_attendance_view(request):

    user_profile = profile.objects.get(user=request.user)

    attendance_records = Attendance.objects.filter(
        student=user_profile
    ).select_related(
        'session',
        'marked_by'
    ).order_by('-date', '-session__start_time')

    total_days = attendance_records.count()

    present_days = attendance_records.filter(
        status='PRESENT'
    ).count()

    if total_days > 0:
        percentage = (present_days / total_days) * 100
    else:
        percentage = 0

    return render(
        request,
        'accounts/student_attendance.html',
        {
            'attendance_records': attendance_records,
            'total_days': total_days,
            'present_days': present_days,
            'percentage': percentage
        }
    )


@login_required
def faculty_attendance_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'FACULTY':
        return redirect('dashboard')

    attendance_records = Attendance.objects.filter(
        session__faculty=request.user
    ).select_related(
        'student__user',
        'marked_by',
        'session'
    ).order_by('-date', '-session__start_time')

    selected_date = request.GET.get('date')

    if selected_date:
        attendance_records = attendance_records.filter(
            date=selected_date
        )

    total_records = attendance_records.count()

    total_present = attendance_records.filter(
        status='PRESENT'
    ).count()

    total_absent = attendance_records.filter(
        status='ABSENT'
    ).count()

    attendance_percentage = (
        (total_present / total_records) * 100
        if total_records > 0 else 0
    )

    sessions = AttendanceSession.objects.filter(
        faculty=request.user
    ).order_by('-session_date', '-start_time')

    if selected_date:
        sessions = sessions.filter(
            session_date=selected_date
        )

    session_reports = []

    for session in sessions:

        total_students = profile.objects.filter(
            role='STUDENT',
            department=session.department
        ).count()

        present_students = session.attendance_records.filter(
            status='PRESENT'
        ).count()

        absent_students = max(
            total_students - present_students,
            0
        )

        percentage = (
            (present_students / total_students) * 100
            if total_students > 0 else 0
        )

        session_reports.append({
            'session': session,
            'total_students': total_students,
            'present_students': present_students,
            'absent_students': absent_students,
            'percentage': round(percentage, 2)
        })

    return render(
        request,
        'accounts/faculty_attendance.html',
        {
            'attendance_records': attendance_records,
            'selected_date': selected_date,
            'total_records': total_records,
            'total_present': total_present,
            'total_absent': total_absent,
            'attendance_percentage': round(attendance_percentage, 2),
            'session_reports': session_reports,
        }
    )


@login_required
def export_attendance_csv(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'FACULTY':
        return redirect('dashboard')

    attendance_records = Attendance.objects.filter(
        session__faculty=request.user
    ).select_related(
        'student__user',
        'session'
    ).order_by('-date', '-session__start_time')

    selected_date = request.GET.get('date')

    if selected_date:
        attendance_records = attendance_records.filter(date=selected_date)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = (
        'attachment; filename="attendance_report.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        'Student',
        'Department',
        'Date',
        'Session Department',
        'Session Time',
        'Status'
    ])

    for record in attendance_records:
        writer.writerow([
            record.student.user.username,
            record.student.department,
            record.date,
            record.session.department if record.session else '-',
            record.session.start_time if record.session else '-',
            record.status
        ])

    return response


@login_required
def create_attendance_session(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'FACULTY':
        messages.error(request, 'Only faculty members can create sessions.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = AttendanceSessionForm(request.POST)

        latitude = request.POST.get('latitude')
        longitude = request.POST.get('longitude')

        if not latitude or not longitude:
            messages.error(
                request,
                'Please allow location access to create a session.'
            )

        elif form.is_valid():
            try:
                latitude = float(latitude)
                longitude = float(longitude)

                if not (
                    -90 <= latitude <= 90
                    and -180 <= longitude <= 180
                ):
                    raise ValueError

            except (ValueError, TypeError):
                messages.error(request, 'Invalid classroom location.')

            else:
                session = form.save(commit=False)
                session.faculty = request.user
                session.session_code = str(uuid.uuid4())
                session.start_time = timezone.localtime().time()
                session.expires_at = timezone.now() + timedelta(minutes=10)
                session.latitude = latitude
                session.longitude = longitude
                session.save()

                qr_url = request.build_absolute_uri(
                    '/accounts/scan-attendance/?code=' + session.session_code
                )

                qr = qrcode.make(qr_url)

                buffer = BytesIO()
                qr.save(buffer, format='PNG')

                qr_image = base64.b64encode(
                    buffer.getvalue()
                ).decode('utf-8')

                messages.success(
                    request,
                    'Attendance session created successfully!'
                )

                return render(
                    request,
                    'accounts/session_created.html',
                    {
                        'session': session,
                        'qr_image': qr_image
                    }
                )

    else:
        form = AttendanceSessionForm()

    return render(
        request,
        'accounts/create_session.html',
        {'form': form}
    )


@login_required
def scan_attendance_view(request):

    user_profile = profile.objects.get(user=request.user)

    session_code = request.GET.get('code') or request.POST.get('code')
    message = ''

    if request.method == 'POST':

        if user_profile.role != 'STUDENT':
            message = 'Only students can mark attendance.'

        elif not session_code:
            message = 'Invalid attendance session.'

        else:
            try:
                session = AttendanceSession.objects.get(
                    session_code=session_code
                )

                if not session.is_active:
                    message = 'This attendance session is closed.'

                elif session.session_date != timezone.localdate():
                    message = 'This attendance session is not valid for today.'

                elif not session.expires_at or timezone.now() >= session.expires_at:
                    session.is_active = False
                    session.save()
                    message = 'This QR code has expired.'

                elif user_profile.department != session.department:
                    message = 'You are not allowed to attend this department session.'

                elif session.latitude is None or session.longitude is None:
                    message = 'Classroom location is not available for this session.'

                else:
                    try:
                        student_lat = float(request.POST.get('latitude'))
                        student_lon = float(request.POST.get('longitude'))
                        accuracy = float(request.POST.get('accuracy'))

                        if not (
                            -90 <= student_lat <= 90
                            and -180 <= student_lon <= 180
                        ):
                            raise ValueError

                        if accuracy <= 0 or accuracy > 1000:
                            message = 'GPS accuracy is too low. Please try again.'

                        else:
                            earth_radius = 6371000

                            lat1 = math.radians(session.latitude)
                            lat2 = math.radians(student_lat)

                            delta_lat = math.radians(
                                student_lat - session.latitude
                            )

                            delta_lon = math.radians(
                                student_lon - session.longitude
                            )

                            a = (
                                math.sin(delta_lat / 2) ** 2
                                + math.cos(lat1)
                                * math.cos(lat2)
                                * math.sin(delta_lon / 2) ** 2
                            )

                            distance = earth_radius * 2 * math.atan2(
                                math.sqrt(a),
                                math.sqrt(1 - a)
                            )

                            if distance > session.allowed_radius:
                                message = 'You are outside the classroom attendance area.'

                            elif not request.FILES.get('face_image'):
                                message = 'Please capture your face for verification.'

                            else:
                                try:
                                    import numpy as np
                                    from PIL import Image
                                    from deepface import DeepFace

                                    face_profile = FaceProfile.objects.get(
                                        student=user_profile
                                    )

                                    image = Image.open(
                                        BytesIO(
                                            request.FILES['face_image'].read()
                                        )
                                    ).convert('RGB')

                                    result = DeepFace.represent(
                                        img_path=np.array(image),
                                        model_name='Facenet',
                                        enforce_detection=True
                                    )

                                    live_embedding = np.array(
                                        result[0]['embedding']
                                    )

                                    registered_embedding = np.array(
                                        face_profile.face_embedding
                                    )

                                    cosine_distance = 1 - (
                                        np.dot(
                                            live_embedding,
                                            registered_embedding
                                        )
                                        /
                                        (
                                            np.linalg.norm(live_embedding)
                                            * np.linalg.norm(registered_embedding)
                                        )
                                    )

                                    if cosine_distance > 0.40:
                                        message = 'Face verification failed. Please try again.'

                                    else:
                                        attendance, created = Attendance.objects.get_or_create(
                                            student=user_profile,
                                            session=session,
                                            defaults={
                                                'date': session.session_date,
                                                'status': 'PRESENT',
                                                'marked_by': session.faculty
                                            }
                                        )

                                        if created:
                                            message = 'Face verified and attendance marked successfully!'
                                        else:
                                            message = 'Attendance has already been recorded for this session.'

                                except FaceProfile.DoesNotExist:
                                    message = 'Please complete face registration first.'

                                except Exception:
                                    message = 'Face verification failed. Please capture a clear face image and try again.'

                    except (ValueError, TypeError):
                        message = 'Unable to get a valid GPS location. Please try again.'

            except AttendanceSession.DoesNotExist:
                message = 'Invalid attendance session.'

    return render(
        request,
        'accounts/scan_attendance.html',
        {
            'session_code': session_code,
            'message': message
        }
    )


@login_required
def manage_users_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'ADMIN':
        return redirect('dashboard')

    all_users = profile.objects.select_related('user').all().order_by('id')

    return render(
        request,
        'accounts/manage_users.html',
        {
            'all_users': all_users
        }
    )


@login_required
def delete_user_view(request, user_id):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'ADMIN':
        return redirect('dashboard')

    if request.method != 'POST':
        return redirect('manage_users')

    user_to_delete = get_object_or_404(User, id=user_id)

    if user_to_delete == request.user:
        messages.error(request, 'You cannot delete your own account.')
        return redirect('manage_users')

    user_to_delete.delete()

    messages.success(request, 'User deleted successfully!')
    return redirect('manage_users')


@login_required
def admin_attendance_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'ADMIN':
        return redirect('dashboard')

    attendance_records = Attendance.objects.select_related(
        'student__user',
        'marked_by',
        'session'
    ).order_by('-date', '-session__start_time')

    selected_date = request.GET.get('date')
    selected_department = request.GET.get('department')

    if selected_date:
        attendance_records = attendance_records.filter(
            date=selected_date
        )

    if selected_department:
        attendance_records = attendance_records.filter(
            student__department=selected_department
        )

    total_records = attendance_records.count()

    present_count = attendance_records.filter(
        status='PRESENT'
    ).count()

    absent_count = attendance_records.filter(
        status='ABSENT'
    ).count()

    departments = profile.objects.values_list(
        'department', flat=True
    ).distinct()

    return render(request, 'accounts/admin_attendance.html', {
        'attendance_records': attendance_records,
        'departments': departments,
        'selected_date': selected_date,
        'selected_department': selected_department,
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
    })


@login_required
def admin_export_attendance(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'ADMIN':
        return redirect('dashboard')

    attendance_records = Attendance.objects.select_related(
        'student__user',
        'marked_by',
        'session'
    ).order_by('-date', '-session__start_time')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = (
        'attachment; filename="admin_attendance.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        'Student',
        'Email',
        'Department',
        'Date',
        'Session Department',
        'Session Time',
        'Status',
        'Marked By'
    ])

    for record in attendance_records:
        writer.writerow([
            record.student.user.username,
            record.student.user.email,
            record.student.department,
            record.date,
            record.session.department if record.session else '-',
            record.session.start_time if record.session else '-',
            record.status,
            record.marked_by.username if record.marked_by else '-'
        ])

    return response


@login_required
def department_report_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'ADMIN':
        return redirect('dashboard')

    department_data = profile.objects.filter(
        role='STUDENT'
    ).values('department').annotate(
        total_students=Count('id', distinct=True),
        total_attendance=Count(
            'attendance_records',
            filter=Q(attendance_records__session__isnull=False)
        )
    ).order_by('department')

    return render(request, 'accounts/department_report.html', {
        'department_data': department_data
    })


@login_required
def student_report_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'ADMIN':
        return redirect('dashboard')

    student_data = profile.objects.filter(
        role='STUDENT'
    ).annotate(
        total_days=Count(
            'attendance_records',
            filter=Q(attendance_records__session__isnull=False)
        ),
        present_days=Count(
            'attendance_records',
            filter=Q(
                attendance_records__session__isnull=False,
                attendance_records__status='PRESENT'
            )
        )
    ).order_by('user__username')

    for student in student_data:
        if student.total_days > 0:
            student.percentage = round(
                (student.present_days / student.total_days) * 100, 2
            )
        else:
            student.percentage = 0

    return render(request, 'accounts/student_report.html', {
        'student_data': student_data
    })


@login_required
def attendance_chart_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'ADMIN':
        return redirect('dashboard')

    present_count = Attendance.objects.filter(
        status='PRESENT',
        session__isnull=False
    ).count()

    absent_count = Attendance.objects.filter(
        status='ABSENT',
        session__isnull=False
    ).count()

    return render(request, 'accounts/attendance_chart.html', {
        'present_count': present_count,
        'absent_count': absent_count
    })


@login_required
def edit_user_view(request, user_id):

    current_profile = profile.objects.get(user=request.user)

    if current_profile.role != 'ADMIN':
        return redirect('dashboard')

    user_to_edit = get_object_or_404(User, id=user_id)

    user_to_edit_profile = get_object_or_404(
        profile, user=user_to_edit
    )

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        role = request.POST.get('role', '')
        department = request.POST.get('department', '').strip()

        if not username or not department:
            messages.error(request, 'Username and department are required.')
            return redirect('edit_user', user_id=user_id)

        if User.objects.filter(username=username).exclude(
            id=user_to_edit.id
        ).exists():
            messages.error(request, 'This username already exists.')
            return redirect('edit_user', user_id=user_id)

        if email and User.objects.filter(email=email).exclude(
            id=user_to_edit.id
        ).exists():
            messages.error(request, 'This email is already registered.')
            return redirect('edit_user', user_id=user_id)

        valid_roles = [choice[0] for choice in profile.ROLE_CHOICES]

        if role not in valid_roles:
            messages.error(request, 'Please select a valid role.')
            return redirect('edit_user', user_id=user_id)

        user_to_edit.username = username
        user_to_edit.email = email

        user_to_edit_profile.role = role
        user_to_edit_profile.department = department
        user_to_edit_profile.roll_number = request.POST.get(
            'roll_number', ''
        ).strip()
        user_to_edit_profile.employee_id = request.POST.get(
            'employee_id', ''
        ).strip()

        user_to_edit.save()
        user_to_edit_profile.save()

        messages.success(request, 'User updated successfully!')
        return redirect('manage_users')

    return render(request, 'accounts/edit_user.html', {
        'edit_user': user_to_edit,
        'edit_profile': user_to_edit_profile
    })


@login_required
def faculty_sessions_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'FACULTY':
        return redirect('dashboard')

    sessions = AttendanceSession.objects.filter(
        faculty=request.user
    ).order_by('-session_date', '-start_time')

    current_time = timezone.now()

    for session in sessions:
        if session.is_active and (
            not session.expires_at or current_time >= session.expires_at
        ):
            session.display_status = 'Expired'

        elif session.is_active:
            session.display_status = 'Active'

        else:
            session.display_status = 'Closed'

    return render(request, 'accounts/faculty_sessions.html', {
        'sessions': sessions
    })


@login_required
def close_attendance_session(request, session_id):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'FACULTY':
        messages.error(request, 'Only faculty members can close sessions.')
        return redirect('dashboard')

    session = get_object_or_404(
        AttendanceSession,
        id=session_id,
        faculty=request.user
    )

    if request.method != 'POST':
        return redirect('faculty_sessions')

    if not session.is_active:
        messages.error(request, 'This session is already closed.')
        return redirect('faculty_sessions')

    session.is_active = False
    session.save()

    messages.success(request, 'Attendance session closed successfully!')

    return redirect('faculty_sessions')


def register_face(request):

    pending_user_id = request.session.get('pending_face_user_id')

    if not pending_user_id:
        messages.error(request, 'Please complete normal registration first.')
        return redirect('register')

    try:
        student_profile = profile.objects.get(
            user_id=pending_user_id,
            role='STUDENT'
        )

    except profile.DoesNotExist:
        request.session.pop('pending_face_user_id', None)
        return redirect('register')

    if request.method == 'POST' and request.FILES.get('face_image'):

        try:
            import numpy as np
            from PIL import Image
            from deepface import DeepFace

            image = Image.open(
                BytesIO(request.FILES['face_image'].read())
            ).convert('RGB')

            result = DeepFace.represent(
                img_path=np.array(image),
                model_name='Facenet',
                enforce_detection=True
            )

            embedding = result[0]['embedding']

            FaceProfile.objects.update_or_create(
                student=student_profile,
                defaults={'face_embedding': embedding}
            )

            student_profile.user.is_active = True
            student_profile.user.save()

            request.session.pop('pending_face_user_id', None)

            messages.success(
                request,
                'Registration and face registration completed successfully! Please log in.'
            )

            return redirect('login')

        except Exception:
            messages.error(
                request,
                'Face registration failed. Please capture a clear face image and try again.'
            )

    return render(
        request,
        'accounts/register_face.html'
    )


@login_required
def student_face_registration_view(request):

    user_profile = profile.objects.get(user=request.user)

    if user_profile.role != 'STUDENT':
        return redirect('dashboard')

    if request.method == 'POST' and request.FILES.get('face_image'):

        try:
            import numpy as np
            from PIL import Image
            from deepface import DeepFace

            image = Image.open(
                BytesIO(request.FILES['face_image'].read())
            ).convert('RGB')

            result = DeepFace.represent(
                img_path=np.array(image),
                model_name='Facenet',
                enforce_detection=True
            )

            embedding = result[0]['embedding']

            FaceProfile.objects.update_or_create(
                student=user_profile,
                defaults={'face_embedding': embedding}
            )

            messages.success(
                request,
                'Face registration completed successfully!'
            )

            return redirect('dashboard')

        except Exception:
            messages.error(
                request,
                'Face registration failed. Please capture a clear face image.'
            )

    return render(
        request,
        'accounts/register_face.html'
    )
