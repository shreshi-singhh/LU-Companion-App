from flask import Flask, render_template, request, redirect, url_for, session, send_file, flash
import json
import os
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'ppt', 'pptx'}

# Data storage file
DATA_FILE = 'data.json'

def _today_ymd() -> str:
    return datetime.now().strftime('%Y-%m-%d')

def load_data():
    """Load data from JSON file"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            data = json.load(f)
            # Backward-compatible defaults for newly added features
            data.setdefault('exams', [])
            data.setdefault('notices', [])
            data.setdefault('assignment_status', {})  # user_id -> {assignment_id: "pending"|"completed"}
            data.setdefault('attendance', {})  # user_id -> {subject: {"attended": int, "total": int}}
            data.setdefault('marks', {})  # user_id -> {subject: [{"assessment": str, "score": float, "max": float, "date": "YYYY-MM-DD"}]}
            data.setdefault('results', {})  # user_id -> [{"semester": str, "sgpa": float, "cgpa": float}]
            data.setdefault('todos', {})  # user_id -> [{"id": int, "task": str, "subject": str, "priority": str, "done": bool}]
            return data
    return {
        'users': [
            {'id': 1, 'email': 'student@lko.univ.in', 'password': 'student123', 'name': 'Shreshi Singh', 'role': 'student', 'department': 'CS'},
            {'id': 2, 'email': 'rita@lko.univ.in', 'password': 'student123', 'name': 'Rita Singh', 'role': 'student', 'department': 'CS'},
            {'id': 3, 'email': 'teacher@lko.univ.in', 'password': 'teacher123', 'name': 'Pradeep Sir', 'role': 'teacher', 'department': 'CS'},
            {'id': 4, 'email': 'admin@lko.univ.in', 'password': 'admin123', 'name': 'Admin User', 'role': 'admin', 'department': 'CS'}
        ],
        'assignments': [
            {'id': 1, 'title': 'Implement Linked List', 'subject': 'CSE201', 'due_date': '2024-11-10', 'created_by': 3, 'description': 'Create a linked list implementation in C++'},
            {'id': 2, 'title': 'Problem Set 4', 'subject': 'MTH110', 'due_date': '2024-11-12', 'created_by': 3, 'description': 'Solve problems 1-10 from Chapter 4'},
        ],
        'materials': [
            {'id': 1, 'title': 'Data Structures Notes', 'subject': 'CSE201', 'uploaded_by': 3, 'upload_date': '2024-11-01', 'filename': 'ds_notes.pdf'},
        ],
        'messages': [
            {'id': 1, 'sender': 'Shreshi Singh', 'message': 'Anyone understood Question 3?', 'time': '10:02', 'role': 'student'},
            {'id': 2, 'sender': 'Pradeep Sir', 'message': 'We can discuss after class.', 'time': '10:05', 'role': 'teacher'},
        ],
        'notifications': [
            {'id': 1, 'title': 'Assignment 2 deadline moved', 'message': 'Due date extended to Nov 12', 'time': '2h ago', 'read': False},
        ],
        'exams': [],
        'notices': [],
        'assignment_status': {},
        'attendance': {},
        'marks': {},
        'results': {},
        'timetable': {
            'Monday': [
                {'time': '09:00-10:00', 'subject': 'CSE201: Data Structures', 'room': 'A2', 'teacher': 'Pradeep Sir'},
                {'time': '11:00-12:00', 'subject': 'MTH110: Discrete Math', 'room': 'B1', 'teacher': 'Dr. Kumar'},
            ],
            'Tuesday': [
                {'time': '09:00-11:00', 'subject': 'CSE201 Lab', 'room': 'Lab A', 'teacher': 'Pradeep Sir'},
            ],
            'Wednesday': [
                {'time': '10:00-11:00', 'subject': 'MTH110: Discrete Math', 'room': 'B1', 'teacher': 'Dr. Kumar'},
            ],
            'Thursday': [
                {'time': '09:00-10:00', 'subject': 'CSE201: Data Structures', 'room': 'A2', 'teacher': 'Pradeep Sir'},
            ],
            'Friday': [
                {'time': '10:00-12:00', 'subject': 'CSE301 Lab', 'room': 'Lab B', 'teacher': 'Dr. Patel'},
            ]
        }
    }

def save_data(data):
    """Save data to JSON file"""
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def get_current_user():
    """Get current logged in user"""
    if 'user_id' in session:
        data = load_data()
        return next((u for u in data['users'] if u['id'] == session['user_id']), None)
    return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def _normalize_int(value, default=0, min_value=0):
    try:
        iv = int(value)
        return iv if iv >= min_value else default
    except (TypeError, ValueError):
        return default

def _normalize_float(value, default=0.0, min_value=0.0):
    try:
        fv = float(value)
        return fv if fv >= min_value else default
    except (TypeError, ValueError):
        return default

@app.context_processor
def inject_global_notifications():
    """Inject notifications into every template for the navbar bell."""
    user = get_current_user()
    if user:
        data = load_data()
        notifications = data.get('notifications', [])
        unread = sum(1 for n in notifications if not n.get('read', False))
        return {
            'global_notifications': notifications,
            'global_unread_count': unread,
            'current_user': user
        }
    return {'current_user': None, 'global_notifications': [], 'global_unread_count': 0}


@app.route('/notifications/<int:id>/read', methods=['POST'])
def mark_notification_read(id):
    """Mark a single notification as read."""
    user = get_current_user()
    if not user:
        return {'error': 'unauthorized'}, 401
    data = load_data()
    for n in data.get('notifications', []):
        if n.get('id') == id:
            n['read'] = True
            break
    save_data(data)
    return {'success': True}


@app.route('/notifications/read-all', methods=['POST'])
def mark_all_notifications_read():
    """Mark all notifications as read."""
    user = get_current_user()
    if not user:
        return {'error': 'unauthorized'}, 401
    data = load_data()
    for n in data.get('notifications', []):
        n['read'] = True
    save_data(data)
    return {'success': True}


@app.route('/')
def index():
    if get_current_user():
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if get_current_user():
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        data = load_data()
        user = next((u for u in data['users'] if u['email'] == email and u['password'] == password), None)
        
        if user:
            session['user_id'] = user['id']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid email or password')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if get_current_user():
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        data = load_data()
        email = request.form.get('email')
        
        if any(u['email'] == email for u in data['users']):
            return render_template('register.html', error='Email already registered')
        
        new_user = {
            'id': max([u['id'] for u in data['users']], default=0) + 1,
            'email': email,
            'password': request.form.get('password'),
            'name': request.form.get('name'),
            'role': request.form.get('role'),
            'department': 'CS'
        }
        data['users'].append(new_user)
        save_data(data)
        session['user_id'] = new_user['id']
        return redirect(url_for('dashboard'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    today = datetime.now().strftime('%A')
    today_date = datetime.now().strftime('%A, %d %B %Y')
    today_classes = data['timetable'].get(today, [])
    
    notifications = data.get('notifications', [])
    unread = sum(1 for n in notifications if not n.get('read', False))
    recent_notifications = notifications[:3]
    
    assignments = data.get('assignments', [])
    materials = data.get('materials', [])
    exams = data.get('exams', [])
    assignment_status = data.get('assignment_status', {})

    completion_rate = None
    if user.get('role') == 'student':
        user_key = str(user['id'])
        statuses = assignment_status.get(user_key, {})
        if assignments:
            completed = sum(1 for a in assignments if statuses.get(str(a['id'])) == 'completed')
            completion_rate = round((completed / max(len(assignments), 1)) * 100)
    
    stats = {
        'total_assignments': len(assignments),
        'total_materials': len(materials),
        'pending_assignments': sum(1 for a in assignments if a['due_date'] >= _today_ymd()),
        'upcoming_exams': sum(1 for e in exams if e.get('date', '') >= _today_ymd()),
        'completion_rate': completion_rate
    }

    # Next exam countdown
    next_exam = None
    upcoming = sorted([e for e in exams if e.get('date', '') >= _today_ymd()], key=lambda e: e['date'])
    if upcoming:
        from datetime import date as _date
        parts = upcoming[0]['date'].split('-')
        exam_date = _date(int(parts[0]), int(parts[1]), int(parts[2]))
        days_left = (exam_date - datetime.now().date()).days
        next_exam = {**upcoming[0], 'days_left': max(days_left, 0)}

    # Attendance summary for dashboard
    attendance_summary = {}
    if user.get('role') == 'student':
        att = data.get('attendance', {}).get(str(user['id']), {})
        for subj, rec in att.items():
            total = rec.get('total', 0)
            attended = rec.get('attended', 0)
            pct = round((attended / total) * 100, 1) if total > 0 else 0
            attendance_summary[subj] = pct
    
    return render_template('dashboard.html', 
                         current_user=user,
                         today_date=today_date,
                         today_classes=today_classes,
                         unread_notifications=unread,
                         recent_notifications=recent_notifications,
                         stats=stats,
                         next_exam=next_exam,
                         attendance_summary=attendance_summary,
                         recent_assignments=assignments[:3],
                         recent_materials=materials[:3])

@app.route('/timetable')
def timetable():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    return render_template('timetable.html', current_user=user, timetable=data.get('timetable', {}))

@app.route('/assignments')
def assignments():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    assignments = data.get('assignments', [])
    users = {u['id']: u['name'] for u in data['users']}
    assignment_status = data.get('assignment_status', {})
    
    for assignment in assignments:
        assignment['created_by_name'] = users.get(assignment.get('created_by'))
        if user.get('role') == 'student':
            user_key = str(user['id'])
            assignment['status'] = assignment_status.get(user_key, {}).get(str(assignment['id']), 'pending')
    
    return render_template('assignments.html', current_user=user, assignments=assignments)

@app.route('/assignments/<int:id>/status', methods=['POST'])
def set_assignment_status(id):
    user = get_current_user()
    if not user or user.get('role') != 'student':
        return redirect(url_for('assignments'))

    status = (request.form.get('status') or '').strip().lower()
    if status not in ['pending', 'completed']:
        status = 'pending'

    data = load_data()
    assignments = data.get('assignments', [])
    if not any(a.get('id') == id for a in assignments):
        return redirect(url_for('assignments'))

    user_key = str(user['id'])
    data.setdefault('assignment_status', {}).setdefault(user_key, {})[str(id)] = status
    save_data(data)
    return redirect(url_for('assignments'))

@app.route('/assignments/create', methods=['GET', 'POST'])
def create_assignment():
    user = get_current_user()
    if not user or user['role'] not in ['teacher', 'admin']:
        return redirect(url_for('assignments'))
    
    if request.method == 'POST':
        data = load_data()
        new_assignment = {
            'id': max([a['id'] for a in data.get('assignments', [])], default=0) + 1,
            'title': request.form.get('title'),
            'subject': request.form.get('subject'),
            'due_date': request.form.get('due_date'),
            'description': request.form.get('description', ''),
            'created_by': user['id']
        }
        data.setdefault('assignments', []).append(new_assignment)
        
        # Add notification
        data.setdefault('notifications', []).insert(0, {
            'id': max([n['id'] for n in data.get('notifications', [])], default=0) + 1,
            'title': 'New assignment created',
            'message': f"{new_assignment['title']} has been posted",
            'time': 'Just now',
            'read': False
        })
        
        save_data(data)
        return redirect(url_for('assignments'))
    
    return render_template('create_assignment.html', current_user=user)

@app.route('/assignments/<int:id>/delete', methods=['POST'])
def delete_assignment(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    assignments = data.get('assignments', [])
    assignment = next((a for a in assignments if a['id'] == id), None)
    
    if assignment and (user['role'] in ['admin'] or assignment.get('created_by') == user['id']):
        data['assignments'] = [a for a in assignments if a['id'] != id]
        save_data(data)
    
    return redirect(url_for('assignments'))

@app.route('/notes')
def notes():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    materials = data.get('materials', [])
    users = {u['id']: u['name'] for u in data['users']}
    
    for material in materials:
        material['uploaded_by_name'] = users.get(material.get('uploaded_by'))
    
    subjects = sorted({m.get('subject') for m in materials if m.get('subject')})
    selected_subject = (request.args.get('subject') or '').strip()
    if selected_subject:
        materials = [m for m in materials if m.get('subject') == selected_subject]

    return render_template(
        'notes.html',
        current_user=user,
        materials=materials,
        subjects=subjects,
        selected_subject=selected_subject
    )

@app.route('/notes/upload', methods=['GET', 'POST'])
def upload_note():
    user = get_current_user()
    if not user or user['role'] not in ['teacher', 'admin']:
        return redirect(url_for('notes'))
    
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('upload_note.html', current_user=user, error='No file selected')
        
        file = request.files['file']
        if file.filename == '':
            return render_template('upload_note.html', current_user=user, error='No file selected')
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            data = load_data()
            new_material = {
                'id': max([m['id'] for m in data.get('materials', [])], default=0) + 1,
                'title': request.form.get('title'),
                'subject': request.form.get('subject'),
                'uploaded_by': user['id'],
                'upload_date': datetime.now().strftime('%Y-%m-%d'),
                'filename': filename
            }
            data.setdefault('materials', []).append(new_material)
            save_data(data)
            
            return redirect(url_for('notes'))
        else:
            return render_template('upload_note.html', current_user=user, error='Invalid file type')
    
    return render_template('upload_note.html', current_user=user)

@app.route('/notes/<int:id>/download')
def download_note(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    material = next((m for m in data.get('materials', []) if m['id'] == id), None)
    
    if material:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], material['filename'])
        if os.path.exists(filepath):
            return send_file(filepath, as_attachment=True)
    
    flash('File not found')
    return redirect(url_for('notes'))

@app.route('/uploads/<filename>')
def serve_upload(filename):
    """Serve files from uploads folder for direct download"""
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)
    return 'File not found', 404

@app.route('/notes/<int:id>/delete', methods=['POST'])
def delete_note(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    materials = data.get('materials', [])
    material = next((m for m in materials if m['id'] == id), None)
    
    if material and (user['role'] in ['admin'] or material.get('uploaded_by') == user['id']):
        # Delete file
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], material['filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
        
        data['materials'] = [m for m in materials if m['id'] != id]
        save_data(data)
    
    return redirect(url_for('notes'))

@app.route('/chat', methods=['GET', 'POST'])
def chat():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    data = load_data()
    
    if request.method == 'POST':
        message_text = request.form.get('message')
        if message_text:
            new_message = {
                'id': max([m['id'] for m in data.get('messages', [])], default=0) + 1,
                'sender': user['name'],
                'message': message_text,
                'time': datetime.now().strftime('%H:%M'),
                'role': user['role']
            }
            data.setdefault('messages', []).append(new_message)
            save_data(data)
            return redirect(url_for('chat'))
    
    messages = data.get('messages', [])
    return render_template('chat.html', current_user=user, messages=messages)

@app.route('/users')
def users():
    user = get_current_user()
    if not user or user['role'] != 'admin':
        return redirect(url_for('dashboard'))
    
    data = load_data()
    return render_template('users.html', current_user=user, users=data.get('users', []))

@app.route('/users/<int:id>/delete', methods=['POST'])
def delete_user(id):
    user = get_current_user()
    if not user or user['role'] != 'admin':
        return redirect(url_for('dashboard'))
    
    data = load_data()
    if id != user['id']:  # Can't delete yourself
        data['users'] = [u for u in data.get('users', []) if u['id'] != id]
        save_data(data)
    
    return redirect(url_for('users'))

@app.route('/academic-tracking', methods=['GET'])
def academic_tracking():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))

    data = load_data()
    users = data.get('users', [])
    students = [u for u in users if u.get('role') == 'student']

    selected_student_id = user['id']
    if user.get('role') in ['teacher', 'admin']:
        qs = request.args.get('student_id')
        if qs and qs.isdigit():
            selected_student_id = int(qs)
        elif students:
            selected_student_id = students[0]['id']

    selected_student = next((u for u in users if u.get('id') == selected_student_id), None)
    if not selected_student:
        return redirect(url_for('dashboard'))

    sid_key = str(selected_student_id)
    attendance = data.get('attendance', {}).get(sid_key, {})
    marks = data.get('marks', {}).get(sid_key, {})
    results = data.get('results', {}).get(sid_key, [])

    return render_template(
        'academic_tracking.html',
        current_user=user,
        students=students,
        selected_student=selected_student,
        attendance=attendance,
        marks=marks,
        results=results
    )

@app.route('/academic-tracking/attendance', methods=['POST'])
def upsert_attendance():
    user = get_current_user()
    if not user or user.get('role') not in ['teacher', 'admin']:
        return redirect(url_for('academic_tracking'))

    student_id = _normalize_int(request.form.get('student_id'), default=0, min_value=1)
    subject = (request.form.get('subject') or '').strip()
    attended = _normalize_int(request.form.get('attended'), default=0, min_value=0)
    total = _normalize_int(request.form.get('total'), default=0, min_value=0)

    if not student_id or not subject:
        return redirect(url_for('academic_tracking', student_id=student_id or None))

    if total > 0 and attended > total:
        attended = total

    data = load_data()
    sid_key = str(student_id)
    data.setdefault('attendance', {}).setdefault(sid_key, {})[subject] = {
        'attended': attended,
        'total': total
    }
    save_data(data)
    return redirect(url_for('academic_tracking', student_id=student_id))

@app.route('/academic-tracking/marks', methods=['POST'])
def add_mark():
    user = get_current_user()
    if not user or user.get('role') not in ['teacher', 'admin']:
        return redirect(url_for('academic_tracking'))

    student_id = _normalize_int(request.form.get('student_id'), default=0, min_value=1)
    subject = (request.form.get('subject') or '').strip()
    assessment = (request.form.get('assessment') or '').strip()
    score = _normalize_float(request.form.get('score'), default=0.0, min_value=0.0)
    max_score = _normalize_float(request.form.get('max'), default=100.0, min_value=0.0)
    date = (request.form.get('date') or _today_ymd()).strip()

    if not student_id or not subject or not assessment:
        return redirect(url_for('academic_tracking', student_id=student_id or None))

    if max_score > 0 and score > max_score:
        score = max_score

    data = load_data()
    sid_key = str(student_id)
    subj_list = data.setdefault('marks', {}).setdefault(sid_key, {}).setdefault(subject, [])
    subj_list.append({
        'assessment': assessment,
        'score': score,
        'max': max_score,
        'date': date
    })
    save_data(data)
    return redirect(url_for('academic_tracking', student_id=student_id))

@app.route('/academic-tracking/results', methods=['POST'])
def upsert_result():
    user = get_current_user()
    if not user or user.get('role') not in ['teacher', 'admin']:
        return redirect(url_for('academic_tracking'))

    student_id = _normalize_int(request.form.get('student_id'), default=0, min_value=1)
    semester = (request.form.get('semester') or '').strip()
    sgpa = _normalize_float(request.form.get('sgpa'), default=0.0, min_value=0.0)
    cgpa = _normalize_float(request.form.get('cgpa'), default=0.0, min_value=0.0)

    if not student_id or not semester:
        return redirect(url_for('academic_tracking', student_id=student_id or None))

    data = load_data()
    sid_key = str(student_id)
    results = data.setdefault('results', {}).setdefault(sid_key, [])
    existing = next((r for r in results if r.get('semester') == semester), None)
    if existing:
        existing['sgpa'] = sgpa
        existing['cgpa'] = cgpa
    else:
        results.append({'semester': semester, 'sgpa': sgpa, 'cgpa': cgpa})

    save_data(data)
    return redirect(url_for('academic_tracking', student_id=student_id))

@app.route('/academic-planning', methods=['GET'])
def academic_planning():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))

    data = load_data()
    assignments = sorted(data.get('assignments', []), key=lambda a: a.get('due_date', '9999-12-31'))
    upcoming_assignments = [a for a in assignments if a.get('due_date', '') >= _today_ymd()]

    exams = sorted(data.get('exams', []), key=lambda e: e.get('date', '9999-12-31'))
    upcoming_exams = [e for e in exams if e.get('date', '') >= _today_ymd()]

    notices = data.get('notices', [])
    return render_template(
        'academic_planning.html',
        current_user=user,
        upcoming_assignments=upcoming_assignments,
        upcoming_exams=upcoming_exams,
        notices=notices
    )

@app.route('/academic-planning/exams/create', methods=['POST'])
def create_exam():
    user = get_current_user()
    if not user or user.get('role') not in ['teacher', 'admin']:
        return redirect(url_for('academic_planning'))

    title = (request.form.get('title') or '').strip()
    subject = (request.form.get('subject') or '').strip()
    date = (request.form.get('date') or '').strip()
    time = (request.form.get('time') or '').strip()
    venue = (request.form.get('venue') or '').strip()

    if not title or not date:
        return redirect(url_for('academic_planning'))

    data = load_data()
    data.setdefault('exams', []).insert(0, {
        'id': max([e.get('id', 0) for e in data.get('exams', [])], default=0) + 1,
        'title': title,
        'subject': subject,
        'date': date,
        'time': time,
        'venue': venue,
        'created_by': user['id']
    })
    save_data(data)
    return redirect(url_for('academic_planning'))

@app.route('/academic-planning/exams/<int:id>/delete', methods=['POST'])
def delete_exam(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))

    data = load_data()
    exam = next((e for e in data.get('exams', []) if e.get('id') == id), None)
    if exam and (user.get('role') == 'admin' or exam.get('created_by') == user['id']):
        data['exams'] = [e for e in data.get('exams', []) if e.get('id') != id]
        save_data(data)

    return redirect(url_for('academic_planning'))

@app.route('/academic-planning/notices/create', methods=['POST'])
def create_notice():
    user = get_current_user()
    if not user or user.get('role') not in ['teacher', 'admin']:
        return redirect(url_for('academic_planning'))

    title = (request.form.get('title') or '').strip()
    message = (request.form.get('message') or '').strip()
    if not title or not message:
        return redirect(url_for('academic_planning'))

    data = load_data()
    data.setdefault('notices', []).insert(0, {
        'id': max([n.get('id', 0) for n in data.get('notices', [])], default=0) + 1,
        'title': title,
        'message': message,
        'date': _today_ymd(),
        'created_by': user['id']
    })
    save_data(data)
    return redirect(url_for('academic_planning'))

@app.route('/academic-planning/notices/<int:id>/delete', methods=['POST'])
def delete_notice(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))

    data = load_data()
    notice = next((n for n in data.get('notices', []) if n.get('id') == id), None)
    if notice and (user.get('role') == 'admin' or notice.get('created_by') == user['id']):
        data['notices'] = [n for n in data.get('notices', []) if n.get('id') != id]
        save_data(data)

    return redirect(url_for('academic_planning'))

@app.route('/performance-analysis', methods=['GET'])
def performance_analysis():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    return render_template('performance_analysis.html', current_user=user)

@app.route('/api/performance', methods=['GET'])
def api_performance():
    user = get_current_user()
    if not user:
        return {'error': 'unauthorized'}, 401

    data = load_data()
    assignments = data.get('assignments', [])
    assignment_status = data.get('assignment_status', {})
    all_users = data.get('users', [])
    students = [u for u in all_users if u.get('role') == 'student']

    # ── Teacher / Admin: class-wide overview ──
    if user.get('role') in ['teacher', 'admin']:
        student_names = []
        avg_marks_list = []
        avg_attendance_list = []
        cgpa_list = []
        completion_list = []

        for s in students:
            sid = str(s['id'])
            student_names.append(s.get('name', f'Student {sid}'))

            # Average marks %
            s_marks = data.get('marks', {}).get(sid, {})
            all_pcts = []
            for subj, entries in s_marks.items():
                for e in entries:
                    mx = _normalize_float(e.get('max'), 0.0, 0.0)
                    sc = _normalize_float(e.get('score'), 0.0, 0.0)
                    if mx > 0:
                        all_pcts.append((sc / mx) * 100)
            avg_marks_list.append(round(sum(all_pcts) / len(all_pcts), 1) if all_pcts else 0)

            # Average attendance %
            s_att = data.get('attendance', {}).get(sid, {})
            att_pcts = []
            for subj, rec in s_att.items():
                total = _normalize_int(rec.get('total'), 0, 0)
                attended = _normalize_int(rec.get('attended'), 0, 0)
                if total > 0:
                    att_pcts.append((attended / total) * 100)
            avg_attendance_list.append(round(sum(att_pcts) / len(att_pcts), 1) if att_pcts else 0)

            # Latest CGPA
            s_results = data.get('results', {}).get(sid, [])
            cgpa_list.append(s_results[-1].get('cgpa', 0) if s_results else 0)

            # Assignment completion rate
            statuses = assignment_status.get(sid, {})
            completed = sum(1 for a in assignments if statuses.get(str(a.get('id'))) == 'completed')
            rate = round((completed / max(len(assignments), 1)) * 100, 1)
            completion_list.append(rate)

        # Subject-wise class average marks
        subject_avg = {}
        for s in students:
            sid = str(s['id'])
            s_marks = data.get('marks', {}).get(sid, {})
            for subj, entries in s_marks.items():
                pcts = []
                for e in entries:
                    mx = _normalize_float(e.get('max'), 0.0, 0.0)
                    sc = _normalize_float(e.get('score'), 0.0, 0.0)
                    if mx > 0:
                        pcts.append((sc / mx) * 100)
                if pcts:
                    subject_avg.setdefault(subj, []).append(sum(pcts) / len(pcts))
        subj_labels = sorted(subject_avg.keys())
        subj_values = [round(sum(subject_avg[s]) / len(subject_avg[s]), 1) for s in subj_labels]

        return {
            'mode': 'class',
            'student_names': student_names,
            'avg_marks': avg_marks_list,
            'avg_attendance': avg_attendance_list,
            'cgpa': cgpa_list,
            'completion': completion_list,
            'subject_avg': {'labels': subj_labels, 'values': subj_values}
        }

    # ── Student: personal performance ──
    sid_key = str(user['id'])
    attendance = data.get('attendance', {}).get(sid_key, {})
    marks = data.get('marks', {}).get(sid_key, {})

    # Attendance chart
    attendance_labels = []
    attendance_values = []
    for subject, rec in sorted(attendance.items(), key=lambda kv: kv[0]):
        total = _normalize_int(rec.get('total'), default=0, min_value=0)
        attended = _normalize_int(rec.get('attended'), default=0, min_value=0)
        pct = round((attended / total) * 100, 1) if total > 0 else 0
        attendance_labels.append(subject)
        attendance_values.append(pct)

    # Marks: average percentage per subject
    marks_labels = []
    marks_values = []
    for subject, entries in sorted(marks.items(), key=lambda kv: kv[0]):
        if not entries:
            continue
        percentages = []
        for e in entries:
            mx = _normalize_float(e.get('max'), default=0.0, min_value=0.0)
            sc = _normalize_float(e.get('score'), default=0.0, min_value=0.0)
            if mx > 0:
                percentages.append((sc / mx) * 100)
        avg = round(sum(percentages) / len(percentages), 1) if percentages else 0
        marks_labels.append(subject)
        marks_values.append(avg)

    # Trend: pick subject with most entries
    trend_subject = None
    trend_entries = []
    marks_time_series = []
    for subject, entries in marks.items():
        if len(entries) > len(trend_entries):
            trend_subject = subject
            trend_entries = entries
    if trend_subject:
        trend_entries = sorted(trend_entries, key=lambda e: e.get('date', '9999-12-31'))
        for e in trend_entries[-12:]:
            mx = _normalize_float(e.get('max'), default=0.0, min_value=0.0)
            sc = _normalize_float(e.get('score'), default=0.0, min_value=0.0)
            pct = round((sc / mx) * 100, 1) if mx > 0 else 0
            marks_time_series.append({
                'label': f"{e.get('assessment', '')} ({e.get('date', '')})".strip(),
                'value': pct
            })

    # Assignment completion
    statuses = assignment_status.get(sid_key, {})
    completed = sum(1 for a in assignments if statuses.get(str(a.get('id'))) == 'completed')
    pending = max(len(assignments) - completed, 0)

    return {
        'mode': 'student',
        'attendance': {'labels': attendance_labels, 'values': attendance_values},
        'marks': {'labels': marks_labels, 'values': marks_values},
        'trend': {'subject': trend_subject, 'points': marks_time_series},
        'tasks': {'completed': completed, 'pending': pending, 'total': len(assignments)}
    }

@app.route('/profile')
def profile():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    data = load_data()
    sid_key = str(user['id'])
    attendance = data.get('attendance', {}).get(sid_key, {})
    results = data.get('results', {}).get(sid_key, [])
    latest_result = results[-1] if results else None
    assignments = data.get('assignments', [])
    statuses = data.get('assignment_status', {}).get(sid_key, {})
    completed_assignments = sum(1 for a in assignments if statuses.get(str(a['id'])) == 'completed')
    return render_template('profile.html',
                         current_user=user,
                         attendance=attendance,
                         results=results,
                         latest_result=latest_result,
                         total_assignments=len(assignments),
                         completed_assignments=completed_assignments)


@app.route('/study-planner')
def study_planner():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    data = load_data()
    sid_key = str(user['id'])
    todos = data.get('todos', {}).get(sid_key, [])
    return render_template('study_planner.html', current_user=user, todos=todos)


@app.route('/study-planner/add', methods=['POST'])
def add_todo():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    task = (request.form.get('task') or '').strip()
    if not task:
        return redirect(url_for('study_planner'))
    subject = (request.form.get('subject') or '').strip()
    priority = (request.form.get('priority') or 'medium').strip().lower()
    if priority not in ['high', 'medium', 'low']:
        priority = 'medium'
    data = load_data()
    sid_key = str(user['id'])
    user_todos = data.setdefault('todos', {}).setdefault(sid_key, [])
    new_id = max([t.get('id', 0) for t in user_todos], default=0) + 1
    user_todos.append({'id': new_id, 'task': task, 'subject': subject, 'priority': priority, 'done': False})
    save_data(data)
    return redirect(url_for('study_planner'))


@app.route('/study-planner/<int:id>/toggle', methods=['POST'])
def toggle_todo(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    data = load_data()
    sid_key = str(user['id'])
    todos = data.get('todos', {}).get(sid_key, [])
    for t in todos:
        if t.get('id') == id:
            t['done'] = not t.get('done', False)
            break
    save_data(data)
    return redirect(url_for('study_planner'))


@app.route('/study-planner/<int:id>/delete', methods=['POST'])
def delete_todo(id):
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    data = load_data()
    sid_key = str(user['id'])
    todos = data.get('todos', {}).get(sid_key, [])
    data['todos'][sid_key] = [t for t in todos if t.get('id') != id]
    save_data(data)
    return redirect(url_for('study_planner'))


if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True, port=5000, use_reloader=False)

