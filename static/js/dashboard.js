// Dashboard Logic with Task Management Integration
document.addEventListener('DOMContentLoaded', () => {
    const token = localStorage.getItem('jwt_token');
    const currentUser = JSON.parse(localStorage.getItem('currentUser') || '{}');
    
    // 1. Auth Guard - Redirect to login if no token and not on login/signup
    const path = window.location.pathname;
    const isAuthPage = path === '/' || path.includes('login') || path.includes('signup');
    
    if (!token && !isAuthPage) {
        window.location.href = 'login.html';
        return;
    }

    // 2. Role Guard - Prevent cross-dashboard leakage
    const isHRPage = path.includes('hr-');
    if (token && currentUser.role) {
        if (currentUser.role === 'employee' && isHRPage) {
            window.location.href = 'dashboard.html';
            return;
        }
        if (currentUser.role === 'hr' && (path.includes('dashboard.html') && !isHRPage)) {
            window.location.href = 'hr-dashboard.html';
            return;
        }
    }

    // 3. Dynamic Sidebar - Fix shared pages like feedback.html
    const navMenu = document.querySelector('.nav-menu');
    if (navMenu && currentUser.role) {
        if (currentUser.role === 'employee') {
            navMenu.innerHTML = `
                <li class="nav-item"><a href="dashboard.html" class="nav-link ${path.includes('dashboard') ? 'active' : ''}"><i data-lucide="layout-dashboard"></i><span>Dashboard</span></a></li>
                <li class="nav-item"><a href="profile.html" class="nav-link"><i data-lucide="user"></i><span>Profile</span></a></li>
                <li class="nav-item"><a href="documents.html" class="nav-link"><i data-lucide="file-text"></i><span>Documents</span></a></li>
                <li class="nav-item"><a href="performance.html" class="nav-link"><i data-lucide="trending-up"></i><span>Performance</span></a></li>
                <li class="nav-item"><a href="leave.html" class="nav-link"><i data-lucide="calendar"></i><span>Leave</span></a></li>
                <li class="nav-item"><a href="feedback.html" class="nav-link ${path.includes('feedback') ? 'active' : ''}"><i data-lucide="message-square"></i><span>Feedback</span></a></li>
                <li class="nav-item"><a href="chatbot.html" class="nav-link"><i data-lucide="bot"></i><span>AI Assistant</span></a></li>
            `;
        } else {
            navMenu.innerHTML = `
                <li class="nav-item"><a href="hr-dashboard.html" class="nav-link ${path.includes('hr-dashboard') ? 'active' : ''}"><i data-lucide="layout-dashboard"></i><span>Dashboard</span></a></li>
                <li class="nav-item"><a href="hr-jobs.html" class="nav-link ${path.includes('hr-jobs') ? 'active' : ''}"><i data-lucide="briefcase"></i><span>Jobs</span></a></li>
                <li class="nav-item"><a href="hr-tasks.html" class="nav-link ${path.includes('hr-tasks') ? 'active' : ''}"><i data-lucide="check-square"></i><span>Tasks</span></a></li>
                <li class="nav-item"><a href="hr-candidates.html" class="nav-link ${path.includes('hr-candidates') ? 'active' : ''}"><i data-lucide="users"></i><span>Candidates</span></a></li>
                <li class="nav-item"><a href="hr-copilot.html" class="nav-link ${path.includes('hr-copilot') ? 'active' : ''}"><i data-lucide="sparkles"></i><span>AI HR Copilot</span></a></li>
                <li class="nav-item"><a href="hr-analytics.html" class="nav-link ${path.includes('hr-analytics') ? 'active' : ''}"><i data-lucide="bar-chart-3"></i><span>Analytics</span></a></li>
                <li class="nav-item"><a href="feedback.html" class="nav-link ${path.includes('feedback') ? 'active' : ''}"><i data-lucide="message-square"></i><span>Feedback</span></a></li>
            `;
        }
        if (window.lucide) lucide.createIcons();
    }

    // Sidebar Toggle Logic
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.querySelector('.sidebar');
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', () => {
            sidebar.classList.toggle('collapsed');
        });
    }

    // Helper for API calls
    window.apiCall = async function apiCall(endpoint, options = {}) {
        const token = localStorage.getItem('jwt_token');
        
        // Prevent sending "Bearer null" or "Bearer undefined" which causes 422 errors
        if (!token || token === 'null' || token === 'undefined') {
            localStorage.removeItem('jwt_token');
            localStorage.removeItem('currentUser');
            window.location.href = 'login.html';
            return null;
        }

        const defaultOptions = {
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            }
        };
        const mergedOptions = { ...defaultOptions, ...options };
        try {
            const res = await fetch(endpoint, mergedOptions);
            
            // Handle specific JWT failures (401 Unauthorized, 422 Unprocessable Entity for bad tokens)
            if (res.status === 401 || (res.status === 422 && String(endpoint).includes('/profile'))) {
                localStorage.removeItem('jwt_token');
                localStorage.removeItem('currentUser');
                window.location.href = 'login.html';
                return null;
            }
            
            const text = await res.text();
            let data;
            try {
                data = JSON.parse(text);
            } catch (e) {
                console.error('Invalid JSON from server:', text);
                throw new Error(`Server error (not JSON). Status: ${res.status}`);
            }

            if (!res.ok) {
                throw new Error(data.message || `API Error ${res.status}`);
            }
            return data;
        } catch (err) {
            console.error(`API Error (${endpoint}):`, err);
            throw err;
        }
    }

    // Shared Header Info
    const userRoleElement = document.getElementById('userRole');
    const userEmailElement = document.getElementById('userEmail');
    const userInitialElement = document.getElementById('userInitial');

    if (userEmailElement) userEmailElement.textContent = currentUser.email || 'User';
    if (userRoleElement) userRoleElement.textContent = (currentUser.role || 'Employee').toUpperCase();
    if (userInitialElement && currentUser.email) {
        userInitialElement.textContent = currentUser.email[0].toUpperCase();
    }

    // === HR TASK MANAGEMENT ===
    const assigneeSelect = document.getElementById('assigneeSelect');
    if (assigneeSelect && currentUser.role && currentUser.role.toLowerCase() === 'hr') {
        const fetchUsers = async () => {
            try {
                const users = await apiCall('/users');
                if (users) {
                    assigneeSelect.innerHTML = '<option value="">Select Employee</option>' + 
                        users.map(u => `<option value="${u.id}">${u.email}</option>`).join('');
                }
            } catch (err) { console.error('Error fetching users:', err); }
        };
        fetchUsers();
    }

    const createTaskForm = document.getElementById('createTaskForm');
    if (createTaskForm) {
        createTaskForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const data = {
                title: document.getElementById('taskTitle').value,
                description: document.getElementById('taskDesc').value,
                assigned_to: parseInt(document.getElementById('assigneeSelect').value),
                due_date: document.getElementById('dueDate').value
            };

            try {
                const res = await apiCall('/tasks', {
                    method: 'POST',
                    body: JSON.stringify(data)
                });
                if (res) {
                    alert('Task assigned successfully!');
                    createTaskForm.reset();
                    fetchTasks();
                }
            } catch (err) { alert('Error: ' + err.message); }
        });
    }

    // === FETCH AND RENDER TASKS ===
    const taskList = document.getElementById('taskList');
    const empTaskList = document.getElementById('empTaskList');

    const fetchTasks = async () => {
        if (!taskList && !empTaskList) return;
        try {
            const tasks = await apiCall('/tasks');
            if (tasks) {
                if (taskList) renderHRTasks(tasks);
                if (empTaskList) renderEmployeeTasks(tasks);
            }
        } catch (err) { console.error('Error fetching tasks:', err); }
    };

    function renderHRTasks(tasks) {
        if (tasks.length === 0) {
            taskList.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 20px;">No tasks assigned yet.</p>';
            return;
        }
        taskList.innerHTML = tasks.map(task => `
            <div class="candidate-item" style="border: none; background: rgba(255, 255, 255, 0.02); border-radius: 12px; margin-bottom: 12px; padding: 16px;">
                <div class="candidate-info">
                    <div class="profile-img" style="width: 36px; height: 36px; background: ${getStatusColor(task.status)}20; color: ${getStatusColor(task.status)};">
                        <i data-lucide="${task.status === 'completed' ? 'check-circle' : 'clock'}" style="width: 18px;"></i>
                    </div>
                    <div>
                        <div style="font-weight: 600; font-size: 0.875rem;">${task.title}</div>
                        <div style="font-size: 0.75rem; color: var(--text-secondary);">Assigned to: ${task.assignee_email} | Due: ${task.due_date}</div>
                    </div>
                </div>
                <div style="text-align: right;">
                    <span class="status-badge" style="background: ${getStatusColor(task.status)}20; color: ${getStatusColor(task.status)}; text-transform: uppercase; font-size: 0.625rem;">${task.status.replace('_', ' ')}</span>
                </div>
            </div>
        `).join('');
        lucide.createIcons();
    }

    function renderEmployeeTasks(tasks) {
        if (tasks.length === 0) {
            empTaskList.innerHTML = '<div class="card" style="text-align: center; color: var(--text-secondary); padding: 40px;">No tasks assigned to you.</div>';
            return;
        }
        empTaskList.innerHTML = tasks.map(task => `
            <div class="card" style="margin-bottom: 20px; border-left: 4px solid ${getStatusColor(task.status)};">
                <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
                    <div>
                        <h4 style="font-size: 1rem; margin-bottom: 4px;">${task.title}</h4>
                        <p style="color: var(--text-secondary); font-size: 0.875rem;">${task.description}</p>
                    </div>
                    <span class="status-badge" style="background: ${getStatusColor(task.status)}20; color: ${getStatusColor(task.status)};">${task.status.replace('_', ' ')}</span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 20px;">
                    <span style="font-size: 0.75rem; color: var(--text-secondary);">Due Date: <b>${task.due_date}</b></span>
                    <div style="display: flex; gap: 8px;">
                        ${task.status === 'pending' ? `<button onclick="updateStatus(${task.id}, 'in_progress')" class="btn btn-secondary" style="padding: 6px 12px; font-size: 0.75rem;">Start Task</button>` : ''}
                        ${task.status !== 'completed' ? `<button onclick="updateStatus(${task.id}, 'completed')" class="btn btn-primary" style="padding: 6px 12px; font-size: 0.75rem;">Mark Completed</button>` : ''}
                    </div>
                </div>
            </div>
        `).join('');
        lucide.createIcons();
    }

    window.updateStatus = async (taskId, newStatus) => {
        try {
            const res = await fetch(`/tasks/${taskId}`, {
                method: 'PUT',
                headers: { 
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({ status: newStatus })
            });
            if (res.ok) fetchTasks();
        } catch (err) { console.error('Error updating task:', err); }
    };

    function getStatusColor(status) {
        if (status === 'completed') return '#81C995'; // Green
        if (status === 'in_progress') return '#8AB4F8'; // Blue
        return '#FBBC05'; // Yellow
    }

    // === EMPLOYEE DASHBOARD STATS (Leave Balance & Profile) ===
    if (currentUser.role === 'employee' || path.includes('profile.html')) {
        const welcomeText = document.getElementById('welcomeText');
        const dashLeaveBalance = document.getElementById('dashLeaveBalance');
        
        const fetchProfile = async () => {
            const profile = await apiCall('/profile');
            if (profile) {
                if (welcomeText) welcomeText.textContent = `Welcome back, ${profile.fullname}`;
                if (dashLeaveBalance) dashLeaveBalance.textContent = profile.leave_balance;
                
                // Update profile page if we are on it
                if (document.getElementById('profileName')) {
                    document.getElementById('profileName').textContent = profile.fullname;
                    document.getElementById('profileEmail').textContent = profile.email;
                    document.getElementById('largeInitial').textContent = profile.fullname[0];
                    
                    document.getElementById('dispRole').textContent = profile.role === 'hr' ? 'HR Manager' : 'Employee';
                    document.getElementById('dispDept').textContent = profile.dept;
                    document.getElementById('dispLoc').textContent = profile.location;
                    document.getElementById('dispJoin').textContent = profile.joining_date;
                    document.getElementById('dispEmpID').textContent = profile.employee_id;
                    document.getElementById('dispManager').textContent = profile.manager;
                    document.getElementById('dispPhone').textContent = profile.phone;
                    document.getElementById('leavesRem').textContent = profile.leave_balance;
                    
                    // Status Badge
                    const badge = document.getElementById('statusBadge');
                    badge.textContent = profile.status;
                    badge.className = 'status-badge ' + (profile.status === 'Active' ? 'status-approved' : profile.status === 'On Leave' ? 'status-pending' : 'status-rejected');
                    
                    // Skills
                    const skillContainer = document.getElementById('skillContainer');
                    if (skillContainer) {
                        const skillList = profile.skills.split(',').map(s => s.trim());
                        skillContainer.innerHTML = skillList.map(s => `<span class="status-badge" style="background: var(--bg-hover); color: var(--text-primary); border:none;">${s}</span>`).join('');
                    }

                    // Prepare Edit Modal
                    document.getElementById('editFullname').value = profile.fullname;
                    document.getElementById('editEmail').value = profile.email;
                    document.getElementById('editPhone').value = profile.phone;
                    document.getElementById('editLocation').value = profile.location;
                    document.getElementById('editSkills').value = profile.skills;
                }
            }
        };
        fetchProfile();

        // Edit Profile Logic
        const editBtn = document.getElementById('editProfileBtn');
        const modal = document.getElementById('editModal');
        const saveBtn = document.getElementById('saveProfileBtn');

        if (editBtn) {
            editBtn.addEventListener('click', () => {
                modal.style.display = 'flex';
            });
        }

        if (saveBtn) {
            saveBtn.addEventListener('click', async () => {
                const data = {
                    fullname: document.getElementById('editFullname').value,
                    email: document.getElementById('editEmail').value,
                    phone: document.getElementById('editPhone').value,
                    location: document.getElementById('editLocation').value,
                    skills: document.getElementById('editSkills').value
                };
                
                console.log('Sending Profile Update:', data);
                saveBtn.disabled = true;
                saveBtn.textContent = 'Saving...';

                try {
                    const res = await apiCall('/profile', {
                        method: 'PATCH',
                        body: JSON.stringify(data)
                    });
                    
                    if (res) {
                        modal.style.display = 'none';
                        await fetchProfile();
                        alert('Success: Profile updated and saved in database!');
                    } else {
                        alert('Error: Could not save profile changes. Please try logging out and in again.');
                    }
                } catch (err) {
                    alert('Error: ' + err.message);
                } finally {
                    saveBtn.disabled = false;
                    saveBtn.textContent = 'Save Changes';
                }
            });
        }
    }

    // === LEAVE MANAGEMENT PAGE ===
    const applyLeaveBtn = document.getElementById('applyLeaveBtn');
    const leaveBalanceElem = document.getElementById('leaveBalance');
    const leaveHistoryList = document.querySelector('.candidate-list');

    const fetchLeaveData = async () => {
        if (!path.includes('leave.html')) return;
        const leaves = await apiCall('/leaves');
        const profile = await apiCall('/profile');
        
        if (profile && leaveBalanceElem) leaveBalanceElem.textContent = profile.leave_balance;
        
        if (leaves && leaveHistoryList) {
            leaveHistoryList.innerHTML = leaves.map(l => `
                <div class="candidate-item">
                    <div class="candidate-info">
                        <div class="status-badge ${l.status === 'approved' ? 'status-approved' : l.status === 'pending' ? 'status-pending' : 'status-rejected'}">${l.status}</div>
                        <div>
                            <div style="font-weight: 500;">${l.type}</div>
                            <div style="font-size: 0.75rem; color: var(--text-secondary);">${l.start} - ${l.end}</div>
                        </div>
                    </div>
                </div>
            `).join('') || '<p style="text-align:center; padding:20px; color:var(--text-secondary);">No leave history.</p>';
        }
    };

    if (applyLeaveBtn) {
        applyLeaveBtn.addEventListener('click', async () => {
            const data = {
                leave_type: document.querySelector('select').value,
                start_date: document.querySelectorAll('input[type="date"]')[0].value,
                end_date: document.querySelectorAll('input[type="date"]')[1].value,
                reason: document.querySelector('textarea').value
            };
            
            if (!data.start_date || !data.end_date) {
                alert('Please select dates');
                return;
            }

            const res = await apiCall('/leaves', { method: 'POST', body: JSON.stringify(data) });
            if (res) {
                alert('Leave request submitted!');
                fetchLeaveData();
            }
        });
        fetchLeaveData();
    }

    // === HR DASHBOARD STATS & PENDING LIST ===
    const statValues = document.querySelectorAll('.stat-value');
    if (statValues.length > 0 && currentUser.role === 'hr') {
        const fetchStats = async () => {
            try {
                const res = await fetch('/analytics/stats', {
                    headers: { 'Authorization': `Bearer ${token}` }
                });
                const stats = await res.json();
                if (statValues[0]) statValues[0].textContent = stats.employees.toLocaleString();
                if (statValues[1]) statValues[1].textContent = stats.jobs;
                if (statValues[2]) statValues[2].textContent = stats.candidates;
            } catch (err) { console.error('Error fetching stats:', err); }
        };
        fetchStats();

        // Populate Pending Verifications on HR Dashboard
        const pendingList = document.getElementById('pendingVerificationsList');
        if (pendingList) {
            const fetchPending = async () => {
                try {
                    const res = await fetch('/candidates', {
                        headers: { 'Authorization': `Bearer ${token}` }
                    });
                    const candidates = await res.json();
                    const pending = candidates.filter(c => c.status === 'applied' || c.status === 'interviewed');
                    pendingList.innerHTML = pending.map(c => `
                        <div class="candidate-item">
                            <div class="candidate-info">
                                <div class="profile-img" style="width: 32px; height: 32px; background: var(--bg-hover);">${c.name[0]}</div>
                                <div>
                                    <div style="font-weight: 500; font-size: 0.875rem;">${c.name}</div>
                                    <div style="font-size: 0.75rem; color: var(--text-secondary);">${c.role}</div>
                                </div>
                            </div>
                            <button onclick="window.location.href='hr-candidates.html'" class="btn btn-secondary" style="padding: 4px 12px; font-size: 0.75rem;">Review</button>
                        </div>
                    `).join('') || '<p style="text-align:center; padding:20px; color:var(--text-secondary);">No pending verifications.</p>';
                    if (window.lucide) lucide.createIcons();
                } catch (err) { console.error('Error fetching pending:', err); }
            };
            fetchPending();
        }
    }

    // === JOB MANAGEMENT ===
    const jobForm = document.getElementById('jobForm');
    const jobList = document.querySelector('.candidate-list'); // Used for jobs on hr-jobs.html
    const fetchJobs = async () => {
        if (!window.location.href.includes('hr-jobs.html')) return;
        try {
            const res = await fetch('/jobs');
            const jobs = await res.json();
            if (jobList) {
                jobList.innerHTML = jobs.map(j => `
                    <div class="candidate-item">
                        <div class="candidate-info">
                            <i data-lucide="briefcase" style="color: var(--accent);"></i>
                            <div>
                                <div style="font-weight: 500; font-size: 0.875rem;">${j.title}</div>
                                <div style="font-size: 0.75rem; color: var(--text-secondary);">Skills: ${j.skills} | Req: ${j.experience}</div>
                            </div>
                        </div>
                        <span class="status-badge status-approved">Active</span>
                    </div>
                `).join('') || '<p style="text-align:center; padding:20px; color:var(--text-secondary);">No jobs posted yet.</p>';
                lucide.createIcons();
            }
        } catch (err) { console.error('Error fetching jobs:', err); }
    };

    if (jobForm) {
        jobForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const data = {
                title: document.getElementById('jobTitle').value,
                skills: document.getElementById('skills').value,
                experience: document.getElementById('experience').value
            };
            try {
                const res = await fetch('/jobs', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
                    body: JSON.stringify(data)
                });
                if (res.ok) {
                    alert('Job posted successfully!');
                    jobForm.reset();
                    fetchJobs();
                }
            } catch (err) { alert('Error posting job'); }
        });
        fetchJobs();
    }

    // === CANDIDATE MANAGEMENT ===
    const hrCandidateList = document.getElementById('pendingVerificationsList'); // Re-using ID for simplicity or check page
    const fetchCandidates = async () => {
        const listContainer = document.querySelector('.candidate-list');
        if (!window.location.href.includes('hr-candidates.html') || !listContainer) return;
        try {
            const res = await fetch('/candidates', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const candidates = await res.json();
            listContainer.innerHTML = candidates.map(c => `
                <div class="candidate-item">
                    <div class="candidate-info">
                        <div class="profile-img" style="width: 32px; height: 32px; font-size: 0.75rem; background: var(--bg-hover);">${c.name[0]}</div>
                        <div>
                            <div style="font-weight: 500; font-size: 0.875rem;">${c.name}</div>
                            <div style="font-size: 0.75rem; color: var(--text-secondary);">${c.role}</div>
                        </div>
                    </div>
                    <div style="text-align: right;">
                        <div style="font-weight: 600; color: var(--accent);">${c.score}% Match</div>
                        <span class="status-badge ${c.status === 'offered' ? 'status-approved' : 'status-pending'}">${c.status}</span>
                    </div>
                </div>
            `).join('') || '<p style="text-align:center; padding:20px; color:var(--text-secondary);">No candidates found.</p>';
        } catch (err) { console.error('Error fetching candidates:', err); }
    };
    fetchCandidates();

    // === FEEDBACK SYSTEM ===
    const feedbackList = document.querySelector('.card .feedback-msg')?.parentElement;
    const fetchFeedback = async () => {
        if (!window.location.href.includes('feedback.html') || !feedbackList) return;
        try {
            const res = await fetch('/feedback', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            const feedbacks = await res.json();
            // Clear existing mocks except header
            const header = feedbackList.querySelector('div');
            feedbackList.innerHTML = '';
            if (header) feedbackList.appendChild(header);
            
            feedbacks.forEach(f => {
                const msg = document.createElement('div');
                msg.className = `feedback-msg feedback-hr`; // Default to manager feedback for demo
                msg.innerHTML = `
                    <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                        <strong style="color: var(--accent);">Performance Review</strong>
                        <span style="font-size: 0.75rem; color: var(--text-secondary);">${new Date(f.date).toLocaleDateString()}</span>
                    </div>
                    <p>${f.comment} (Rating: ${f.rating || 'N/A'})</p>
                `;
                feedbackList.appendChild(msg);
            });
        } catch (err) { console.error('Error fetching feedback:', err); }
    };
    fetchFeedback();

    // === ANALYTICS CHART LOGIC ===
    const chartBars = document.querySelectorAll('.chart-bar');
    if (chartBars.length > 0) {
        chartBars.forEach(bar => {
            const height = bar.getAttribute('data-height');
            if (height) {
                // Animate bars on load
                setTimeout(() => {
                    bar.style.height = height + '%';
                }, 100);
            }
        });
    }

    // === EMPLOYEE CHATBOT LOGIC ===
    const chatInput = document.getElementById('chatInput');
    const sendChatBtn = document.getElementById('sendChatBtn');
    const chatMessages = document.getElementById('chatMessages');

    if (sendChatBtn && chatInput && chatMessages) {
        const appendEmpMessage = (text, sender) => {
            const msgDiv = document.createElement('div');
            msgDiv.className = `feedback-msg feedback-${sender}`;
            msgDiv.style.maxWidth = '80%';
            msgDiv.style.alignSelf = sender === 'ai' ? 'flex-start' : 'flex-end';
            msgDiv.innerHTML = `
                <div style="font-size: 0.75rem; color: var(--text-secondary); margin-bottom: 4px;">${sender === 'ai' ? 'HR Assistant' : 'You'}</div>
                ${text}
            `;
            chatMessages.appendChild(msgDiv);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        };

        const handleChat = async () => {
            const message = chatInput.value.trim();
            if (!message) return;

            appendEmpMessage(message, 'hr'); // Using 'hr' class for user bubble color
            chatInput.value = '';

            try {
                const data = await apiCall('/chatbot', {
                    method: 'POST',
                    body: JSON.stringify({ message })
                });
                if (data) {
                    appendEmpMessage(data.response.replace(/\n/g, '<br>'), 'ai');
                    if (window.speakText) window.speakText(data.response);
                }
            } catch (err) {
                appendEmpMessage(`Error: ${err.message || 'Could not reach HR Assistant.'}`, 'ai');
            }
        };

        sendChatBtn.addEventListener('click', handleChat);
        chatInput.addEventListener('keypress', (e) => { if (e.key === 'Enter') handleChat(); });
    }

    // === GLOBAL SEARCH LOGIC ===
    const globalSearch = document.getElementById('globalSearch');
    if (globalSearch) {
        globalSearch.addEventListener('input', (e) => {
            const searchTerm = e.target.value.toLowerCase().trim();
            
            // Identify list items to filter (most pages use .candidate-item)
            let items = document.querySelectorAll('.candidate-item, .task-container .card, #empTaskList .card');
            
            items.forEach(item => {
                const text = item.textContent.toLowerCase();
                if (text.includes(searchTerm)) {
                    item.style.display = '';
                } else {
                    item.style.display = 'none';
                }
            });
            
            // Special handling for section headers or empty messages if needed
            // (Optional: can add logic to hide empty containers)
        });
    }

    // === LOGOUT LOGIC ===
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            localStorage.removeItem('jwt_token');
            localStorage.removeItem('currentUser');
            window.location.href = 'login.html';
        });
    }

    fetchTasks();

    // === FLOATING AI COPILOT BUTTON ===
    if (!path.includes('copilot.html') && !path.includes('chatbot.html')) {
        const fab = document.createElement('a');
        fab.href = currentUser.role === 'hr' ? 'hr-copilot.html' : 'chatbot.html';
        fab.className = 'ai-fab';
        fab.innerHTML = '<i data-lucide="sparkles"></i>';
        document.body.appendChild(fab);
        if (window.lucide) lucide.createIcons();
    }

    // === TEXT-TO-SPEECH (TTS) LOGIC ===
    window.ttsEnabled = false;
    const speakerBtn = document.getElementById('toggleSpeakerBtn');
    const speakerIcon = document.getElementById('speakerIcon');

    if (speakerBtn) {
        speakerBtn.addEventListener('click', () => {
            window.ttsEnabled = !window.ttsEnabled;
            speakerBtn.classList.toggle('active', window.ttsEnabled);
            if (speakerIcon) {
                speakerIcon.setAttribute('data-lucide', window.ttsEnabled ? 'volume-2' : 'volume-x');
                if (window.lucide) lucide.createIcons();
            }
            if (!window.ttsEnabled) window.speechSynthesis.cancel();
        });
    }

    window.speakText = function(text) {
        if (!window.ttsEnabled || !window.speechSynthesis) return;
        
        // Clean markdown characters for better speech
        const cleanText = text.replace(/\*\*/g, '').replace(/\*/g, '').replace(/#/g, '');
        
        const utterance = new SpeechSynthesisUtterance(cleanText);
        utterance.rate = 1.05; // Slightly faster for natural feel
        utterance.pitch = 1;
        window.speechSynthesis.speak(utterance);
    };
});
