document.addEventListener('DOMContentLoaded', () => {
    const sidebar = document.querySelector('.sidebar');
    const toggleBtn = document.createElement('button');
    toggleBtn.className = 'toggle-btn';
    toggleBtn.id = 'toggleSidebar';
    toggleBtn.innerHTML = '<i data-lucide="chevron-left"></i>';
    
    // Check for existing toggle button or append new one
    if (!document.getElementById('toggleSidebar')) {
        sidebar.appendChild(toggleBtn);
        lucide.createIcons();
    }

    const tBtn = document.getElementById('toggleSidebar');
    
    // Check if collapsed state is saved
    if (localStorage.getItem('sidebarCollapsed') === 'true') {
        sidebar.classList.add('collapsed');
    }

    tBtn.addEventListener('click', () => {
        sidebar.classList.toggle('collapsed');
        const isCollapsed = sidebar.classList.contains('collapsed');
        localStorage.setItem('sidebarCollapsed', isCollapsed);
    });

    // Add data-title to nav links if missing for tooltips
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        if (!link.getAttribute('data-title')) {
            const text = link.querySelector('span').textContent;
            link.setAttribute('data-title', text);
        }
    });
});
