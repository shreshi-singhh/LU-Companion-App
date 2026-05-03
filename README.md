# Lucknow University CS Department - Student Companion App

A simple web application for managing academic activities for Computer Science Department students, teachers, and administrators.

## Features

### For Students
- View dashboard with today's schedule
- Check weekly timetable
- View and track assignments
- Download study materials
- Real-time chat with teachers and peers
- Notifications center

### For Teachers
- Create and manage assignments
- Upload study materials (PDF, DOC, PPT)
- Chat with students
- View class schedules

### For Administrators
- User management (view/delete users)
- Oversee all assignments and materials
- System administration

## Tech Stack

- **Backend**: Flask (Python) - Simple and lightweight
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5
- **Storage**: JSON file (data.json) - No database needed
- **File Storage**: Local uploads folder

## Installation

1. Install Python 3.7 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running the Application

1. Start the Flask server:
```bash
python app.py
```

2. Open your browser and go to:
```
http://localhost:5000
```

## Demo Accounts

- **Student**: `student@lko.univ.in` / `student123`
- **Teacher**: `teacher@lko.univ.in` / `teacher123`
- **Admin**: `admin@lko.univ.in` / `admin123`

## Project Structure

```
shreshi_tutorial/
├── app.py                 # Flask backend (simple)
├── data.json             # Data storage (auto-created)
├── requirements.txt      # Python dependencies
├── templates/            # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── timetable.html
│   ├── assignments.html
│   ├── create_assignment.html
│   ├── notes.html
│   ├── upload_note.html
│   ├── chat.html
│   └── users.html
├── static/               # Static files
│   ├── styles.css
│   └── app.js
└── uploads/             # Uploaded files (auto-created)
```

## Notes

- All data is stored in `data.json` file
- Uploaded files are stored in `uploads/` folder
- The application uses Flask sessions for authentication
- No complex database setup required - everything is simple JSON storage

## Features Overview

- ✅ User authentication (login/register)
- ✅ Role-based access control
- ✅ Timetable management
- ✅ Assignment creation and tracking
- ✅ Study materials upload/download
- ✅ Real-time chat
- ✅ Notifications system
- ✅ User management (admin)
- ✅ Responsive design with Bootstrap 5

