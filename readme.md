
# SmartAttend – Smart Attendance Management System

SmartAttend is a web-based attendance management system developed using Python and Django. It helps educational institutions manage and track student attendance using QR code scanning, GPS location verification, and face recognition.

## Features

### Authentication and User Management
- Role-based authentication for Admin, Faculty, and Students
- User registration and login
- Separate dashboards for each role
- Admin can manage users and their profiles

### Attendance Management
- Faculty can create attendance sessions
- QR code-based attendance marking
- Automatic session expiry
- Students can view their attendance history
- Faculty can view session-wise attendance records
- Manual attendance management

### Security and Verification
- GPS-based location verification
- Face registration and face recognition
- Role-based access restrictions
- Login-protected pages

### Reports and Analytics
- Student attendance reports
- Department-wise attendance reports
- Attendance statistics and charts
- CSV export of attendance records

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web framework |
| SQLite | Database |
| HTML5 | Webpage structure |
| CSS3 | Styling and design |
| JavaScript | Frontend interactions |
| QR Code | Attendance verification |
| Face Recognition | Student verification |
| GPS | Location verification |

## Project Structure

```text
smart_attendance/
│
├── smart_attendance/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── accounts/
│   ├── models.py
│   ├── views.py
│   ├── forms.py
│   └── urls.py
│
├── attendance/
│
├── templates/
│
├── manage.py
├── requirements.txt
├── README.md
└── .gitignore
```

*Note: Update this structure if your actual folder organization differs.*

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
```

### 2. Navigate to the project folder

```bash
cd smart_attendance
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

Windows:

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Apply database migrations

```bash
python manage.py migrate
```

### 7. Run the development server

```bash
python manage.py runserver
```

### 8. Open the application

Visit:

```text
http://127.0.0.1:8000/
```

## Future Enhancements

- REST API integration using Django REST Framework
- Mobile application integration
- Enhanced face verification and liveness detection

## Author

Developed as a full-stack Django project.
