import os
import glob

html_files = glob.glob('templates/*.html')
toggle_html = '\n            <button class="toggle-btn" id="sidebarToggle">\n                <i data-lucide="chevron-left"></i>\n            </button>\n'

for filepath in html_files:
    if 'landing.html' in filepath or 'login.html' in filepath or 'signup.html' in filepath:
        continue
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Simple replacement: Find the closing div of sidebar-logo and insert the button
    if 'id="sidebarToggle"' not in content:
        # Some are single line: <div class="sidebar-logo"><i data-lucide="shield-check"></i><span>Nova HR</span></div>
        # Some are multi-line: 
        # <div class="sidebar-logo">
        #     <i data-lucide="shield-check"></i>
        #     <span>Nova HR</span>
        # </div>
        
        # We can just replace `<nav class="nav-menu">` with `toggle_html + '            <nav class="nav-menu">'`
        content = content.replace('<nav class="nav-menu">', toggle_html + '            <nav class="nav-menu">')
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated {filepath}")
