import re
import glob

files = glob.glob('templates/hr-*.html') + ['templates/feedback.html']
nav_item_multi = '''                <li class="nav-item">
                    <a href="hr-attendance.html" class="nav-link">
                        <i data-lucide="calendar"></i>
                        <span>Attendance</span>
                    </a>
                </li>\n'''

nav_item_single = '<li class="nav-item"><a href="hr-attendance.html" class="nav-link"><i data-lucide="calendar"></i><span>Attendance</span></a></li>\n                '

for f in files:
    with open(f, 'r', encoding='utf-8') as file:
        content = file.read()
    
    if 'hr-attendance.html' in content:
        continue

    pattern_multi = r'(<li class="nav-item">\s*<a href="hr-copilot\.html")'
    pattern_single = r'(<li class="nav-item"><a href="hr-copilot\.html")'

    if re.search(pattern_multi, content):
        content = re.sub(pattern_multi, nav_item_multi + r'\1', content)
    elif re.search(pattern_single, content):
        content = re.sub(pattern_single, nav_item_single + r'\1', content)

    with open(f, 'w', encoding='utf-8') as file:
        file.write(content)
print('Done!')
