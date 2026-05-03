// Dashboard functionality
let currentUser = null;
let currentSection = 'dashboard';

// Check authentication
function checkAuth() {
    currentUser = Auth.currentUser();
    if (!currentUser) {
        window.location.href = 'index.html';
        return;
    }
    loadDashboard();
}

// Load dashboard based on rolea
function loadDashboard() {
    document.getElementById('userInfo').innerHTML = `
        <div class="fw-bold text-white">${currentUser.name}</div>
        <div class="text-capitalize">${currentUser.role}</div>
    `;

    // Show admin features
    if (currentUser.role === 'admin') {
        document.getElementById('adminUsersLink').style.display = 'block';
    }
    if (currentUser.role === 'teacher' || currentUser.role === 'admin') {
        document.getElementById('createAssignmentBtn').style.display = 'block';
        document.getElementById('uploadMaterialBtn').style.display = 'block';
    }

    showSection('dashboard');
    loadChat();
}

// Section navigation
function showSection(section) {
    currentSection = section;
    document.querySelectorAll('.section-content').forEach(el => el.style.display = 'none');
    document.getElementById(section + 'Section').style.display = 'block';
    
    document.querySelectorAll('.nav a').forEach(a => a.classList.remove('active'));
    document.querySelector(`[data-section="${section}"]`).classList.add('active');

    switch(section) {
        case 'dashboard': loadDashboardContent(); break;
        case 'timetable': loadTimetable(); break;
        case 'assignments': loadAssignments(); break;
        case 'materials': loadMaterials(); break;
        case 'chat': loadChat(); break;
        case 'notifications': loadNotifications(); break;
        case 'users': loadUsers(); break;
    }
}

// Dashboard content
function loadDashboardContent() {
    const today = new Date().toLocaleDateString('en-US', { weekday: 'long' });
    const timetable = Storage.get('timetable') || {};
    const todayClasses = timetable[today] || [];
    
    document.getElementById('todaySchedule').innerHTML = todayClasses.length > 0
        ? todayClasses.map(c => `
            <div class="item">
                <div>
                    <div class="title">${c.subject}</div>
                    <div class="meta">${c.time} • ${c.room}</div>
                </div>
            </div>
        `).join('')
        : '<p class="muted">No classes today</p>';

    const notifications = Notifications.get();
    const unreadCount = notifications.filter(n => !n.read).length;
    document.getElementById('notificationBadge').textContent = unreadCount;
    
    document.getElementById('notificationsPreview').innerHTML = notifications.slice(0, 3).map(n => `
        <div class="item">
            <div class="title">${n.title}</div>
            <div class="meta">${n.time}</div>
        </div>
    `).join('') || '<p class="muted">No notifications</p>';

    const assignments = Storage.get('assignments') || [];
    const stats = {
        assignments: assignments.length,
        materials: (Storage.get('studyMaterials') || []).length,
        pending: assignments.filter(a => new Date(a.dueDate) > new Date()).length
    };
    
    document.getElementById('quickStats').innerHTML = `
        <div class="item"><span class="title">Total Assignments</span><span class="badge">${stats.assignments}</span></div>
        <div class="item"><span class="title">Study Materials</span><span class="badge">${stats.materials}</span></div>
        <div class="item"><span class="title">Pending</span><span class="badge">${stats.pending}</span></div>
    `;

    document.getElementById('recentAssignments').innerHTML = assignments.slice(0, 3).map(a => `
        <div class="item">
            <div>
                <div class="title">${a.title}</div>
                <div class="meta">${a.subject} • Due: ${a.dueDate}</div>
            </div>
        </div>
    `).join('') || '<p class="muted">No assignments</p>';

    const materials = Storage.get('studyMaterials') || [];
    document.getElementById('recentMaterials').innerHTML = materials.slice(0, 3).map(m => `
        <div class="item">
            <div>
                <div class="title">${m.title}</div>
                <div class="meta">${m.subject} • ${m.uploadDate}</div>
            </div>
        </div>
    `).join('') || '<p class="muted">No materials</p>';
}

// Timetable
function loadTimetable() {
    const timetable = Storage.get('timetable') || {};
    const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'];
    
    document.getElementById('timetableContent').innerHTML = days.map(day => `
        <div class="mb-3">
            <h5 class="mb-2">${day}</h5>
            ${(timetable[day] || []).map(c => `
                <div class="item">
                    <div>
                        <div class="title">${c.subject}</div>
                        <div class="meta">${c.time} • ${c.room} • ${c.teacher}</div>
                    </div>
                </div>
            `).join('') || '<p class="muted">No classes</p>'}
        </div>
    `).join('');
}

// Assignments
function loadAssignments() {
    const assignments = Storage.get('assignments') || [];
    const users = Storage.get('users') || [];
    
    document.getElementById('assignmentsContent').innerHTML = assignments.map(a => {
        const creator = users.find(u => u.id === a.createdBy);
        return `
            <div class="item">
                <div>
                    <div class="title">${a.title}</div>
                    <div class="meta">${a.subject} • Due: ${a.dueDate} • By: ${creator?.name || 'Unknown'}</div>
                    ${a.description ? `<div class="muted mt-1">${a.description}</div>` : ''}
                </div>
                ${currentUser.role === 'student' ? '<a class="btn btn-sm" href="#">View</a>' : ''}
                ${(currentUser.role === 'teacher' || currentUser.role === 'admin') && a.createdBy === currentUser.id 
                    ? '<button class="btn btn-sm btn-danger" onclick="deleteAssignment(' + a.id + ')">Delete</button>' : ''}
            </div>
        `;
    }).join('') || '<p class="muted">No assignments</p>';
}

// Study Materials
function loadMaterials() {
    const materials = Storage.get('studyMaterials') || [];
    const users = Storage.get('users') || [];
    
    document.getElementById('materialsContent').innerHTML = materials.map(m => {
        const uploader = users.find(u => u.id === m.uploadedBy);
        const filename = m.file || m.filename || '';
        // Escape single quotes in filename for onclick
        const escapedFilename = filename.replace(/'/g, "\\'");
        return `
            <div class="item">
                <div>
                    <div class="title">${m.title}</div>
                    <div class="meta">${m.subject} • Uploaded: ${m.uploadDate} • By: ${uploader?.name || 'Unknown'}</div>
                </div>
                <a class="btn btn-sm" href="#" onclick="downloadMaterial('${escapedFilename}'); return false;">Download</a>
            </div>
        `;
    }).join('') || '<p class="muted">No study materials</p>';
}

// Chat
function loadChat() {
    const messages = Chat.getMessages();
    const chatBox = document.getElementById('chatBox');
    if (chatBox) {
        chatBox.innerHTML = messages.map(m => `
            <div class="mb-2">
                <div class="muted small">${m.time} • ${m.sender} <span class="badge bg-secondary">${m.role}</span></div>
                <div>${m.message}</div>
            </div>
        `).join('');
        chatBox.scrollTop = chatBox.scrollHeight;
    }
}

function sendMessage() {
    const input = document.getElementById('chatInput');
    if (!input || !input.value.trim()) return;
    
    Chat.addMessage(currentUser.name, input.value, currentUser.role);
    input.value = '';
    loadChat();
    Notifications.add('New chat message', `${currentUser.name} sent a message`);
}

// Notifications
function loadNotifications() {
    const notifications = Notifications.get();
    document.getElementById('notificationsContent').innerHTML = notifications.map(n => `
        <div class="item ${n.read ? '' : 'border-primary'}" onclick="markNotificationRead(${n.id})">
            <div>
                <div class="title">${n.title}</div>
                <div class="meta">${n.message} • ${n.time}</div>
            </div>
        </div>
    `).join('') || '<p class="muted">No notifications</p>';
}

function markNotificationRead(id) {
    Notifications.markRead(id);
    loadNotifications();
    loadDashboardContent();
}

// User Management (Admin)
function loadUsers() {
    if (currentUser.role !== 'admin') return;
    const users = Storage.get('users') || [];
    document.getElementById('usersContent').innerHTML = `
        <table class="table">
            <thead>
                <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Role</th>
                    <th>Department</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                ${users.map(u => `
                    <tr>
                        <td>${u.name}</td>
                        <td>${u.email}</td>
                        <td><span class="badge">${u.role}</span></td>
                        <td>${u.department}</td>
                        <td>
                            ${u.id !== currentUser.id ? 
                                `<button class="btn btn-sm btn-danger" onclick="deleteUser(${u.id})">Delete</button>` : 
                                '<span class="muted">Current User</span>'}
                        </td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

function deleteUser(id) {
    if (confirm('Are you sure you want to delete this user?')) {
        const users = Storage.get('users') || [];
        Storage.set('users', users.filter(u => u.id !== id));
        loadUsers();
    }
}

// Create Assignment (Teacher)
function showCreateAssignment() {
    new bootstrap.Modal(document.getElementById('createAssignmentModal')).show();
}

function createAssignment(e) {
    e.preventDefault();
    const assignments = Storage.get('assignments') || [];
    const newAssignment = {
        id: Date.now(),
        title: document.getElementById('assignmentTitle').value,
        subject: document.getElementById('assignmentSubject').value,
        dueDate: document.getElementById('assignmentDueDate').value,
        description: document.getElementById('assignmentDescription').value,
        createdBy: currentUser.id
    };
    assignments.push(newAssignment);
    Storage.set('assignments', assignments);
    bootstrap.Modal.getInstance(document.getElementById('createAssignmentModal')).hide();
    document.getElementById('assignmentForm').reset();
    loadAssignments();
    Notifications.add('New assignment created', `${newAssignment.title} has been posted`);
}

function deleteAssignment(id) {
    if (confirm('Are you sure you want to delete this assignment?')) {
        const assignments = Storage.get('assignments') || [];
        Storage.set('assignments', assignments.filter(a => a.id !== id));
        loadAssignments();
    }
}

// Upload Material (Teacher)
function showUploadMaterial() {
    new bootstrap.Modal(document.getElementById('uploadMaterialModal')).show();
}

function uploadMaterial(e) {
    e.preventDefault();
    const materials = Storage.get('studyMaterials') || [];
    const newMaterial = {
        id: Date.now(),
        title: document.getElementById('materialTitle').value,
        subject: document.getElementById('materialSubject').value,
        file: document.getElementById('materialFile').value,
        uploadedBy: currentUser.id,
        uploadDate: new Date().toISOString().split('T')[0]
    };
    materials.push(newMaterial);
    Storage.set('studyMaterials', materials);
    bootstrap.Modal.getInstance(document.getElementById('uploadMaterialModal')).hide();
    document.getElementById('materialForm').reset();
    loadMaterials();
    Notifications.add('New study material uploaded', `${newMaterial.title} is now available`);
}

function downloadMaterial(filename) {
    if (!filename) {
        alert('File not found');
        return;
    }
    
    // Download file using Flask route
    const fileUrl = `/uploads/${encodeURIComponent(filename)}`;
    const link = document.createElement('a');
    link.href = fileUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// Logout
function handleLogout() {
    if (confirm('Are you sure you want to logout?')) {
        Auth.logout();
        window.location.href = 'index.html';
    }
}

// Initialize
checkAuth();

