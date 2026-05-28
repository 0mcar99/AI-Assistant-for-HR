// Real Authentication API Logic for Task System
const API_URL = ''; // Relative path for Flask

document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('loginForm');
    const signupForm = document.getElementById('signupForm');

    // Handle Login
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;

            const btn = loginForm.querySelector('button');
            btn.disabled = true;
            btn.textContent = 'Signing In...';

            try {
                const res = await fetch(`${API_URL}/auth/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password })
                });
                
                const data = await res.json();
                
                if (res.ok) {
                    localStorage.setItem('jwt_token', data.token);
                    localStorage.setItem('currentUser', JSON.stringify(data.user));
                    handleRedirect(data.user);
                } else {
                    alert(data.message || 'Login failed');
                }
            } catch (err) {
                console.error('Login error:', err);
                alert('A network error occurred.');
            } finally {
                btn.disabled = false;
                btn.textContent = 'Sign In';
            }
        });
    }

    // Handle Signup
    if (signupForm) {
        signupForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;
            const role = document.getElementById('role').value;

            const btn = signupForm.querySelector('button');
            btn.disabled = true;
            btn.textContent = 'Creating Account...';

            try {
                const res = await fetch(`${API_URL}/auth/signup`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password, role })
                });

                const data = await res.json();
                
                if (res.ok) {
                    localStorage.setItem('jwt_token', data.token);
                    localStorage.setItem('currentUser', JSON.stringify(data.user));
                    handleRedirect(data.user);
                } else {
                    alert(data.message || 'Signup failed');
                }
            } catch (err) {
                alert('A network error occurred.');
            } finally {
                btn.disabled = false;
                btn.textContent = 'Get Started';
            }
        });
    }

    function handleRedirect(user) {
        if (user.role === 'hr') {
            window.location.href = 'hr-dashboard.html';
        } else {
            if (user.verification_status !== 'approved') {
                window.location.href = 'upload-offer.html';
            } else {
                window.location.href = 'dashboard.html';
            }
        }
    }

    // Logout functionality
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            localStorage.removeItem('jwt_token');
            localStorage.removeItem('currentUser');
            window.location.href = 'login.html';
        });
    }
});
