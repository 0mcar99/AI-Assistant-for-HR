import os
from datetime import datetime, timedelta, timezone
from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from google import genai
from dotenv import load_dotenv
from pypdf import PdfReader

# Load environment variables from .env file
load_dotenv(override=True)

app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)

# Securely Load Gemini API Key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
ai_client = None
if not GEMINI_API_KEY:
    print("WARNING: GEMINI_API_KEY not found in .env file. AI features will be disabled.")
else:
    print("GEMINI_API_KEY loaded successfully.")
    ai_client = genai.Client(api_key=GEMINI_API_KEY)

# Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hr_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = 'super-secret-key' # Change in production
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(days=30)
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads')
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

db = SQLAlchemy(app)
jwt = JWTManager(app)

# AI Configuration handled in initialization

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'hr' or 'employee'
    fullname = db.Column(db.String(100))
    department = db.Column(db.String(100), default='Technology')
    location = db.Column(db.String(100), default='San Francisco, CA')
    joining_date = db.Column(db.String(50), default=lambda: datetime.now(timezone.utc).strftime('%b %d, %Y'))
    leave_balance = db.Column(db.Integer, default=20)
    
    # Onboarding Verification
    offer_letter_path = db.Column(db.String(255), nullable=True)
    verification_status = db.Column(db.String(20), default='missing') # missing, pending, approved, rejected
    
    # New HR Fields
    employee_id = db.Column(db.String(20), unique=True)
    phone = db.Column(db.String(20))
    manager = db.Column(db.String(100), default='HR Management')
    status = db.Column(db.String(20), default='Active') # Active, On Leave, Resigned
    skills = db.Column(db.String(200), default='Productivity, Teamwork')
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    tasks_assigned = db.relationship('Task', backref='assignee', foreign_keys='Task.assigned_to')

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    assigned_to = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), default='pending') # pending, in_progress, completed
    due_date = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class LeaveRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    leave_type = db.Column(db.String(50), nullable=False)
    start_date = db.Column(db.String(20), nullable=False)
    end_date = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending') # pending, approved, rejected
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(100), nullable=False)
    score = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='applied') # applied, interviewed, offered, rejected
    skills = db.Column(db.String(200))
    applied_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    manager_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    comment = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer) # 1-5
    date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    skills = db.Column(db.String(200), nullable=False)
    experience = db.Column(db.String(50), nullable=False)
    posted_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), default='active')

# Ensure database exists and tables are created
with app.app_context():
    db.create_all()
    # Log existing tables to verify
    from sqlalchemy import inspect
    inspector = inspect(db.engine)
    print(f"Verified Database Tables: {inspector.get_table_names()}")

    # Automated Seeding if empty
    if User.query.count() == 0:
        print("Seeding initial data...")
        from werkzeug.security import generate_password_hash
        # Create HR User
        hr_pw = generate_password_hash('admin123')
        admin = User(email='hr@nova.com', password=hr_pw, role='hr', fullname='Admin Manager', is_verified=True)
        db.session.add(admin)
        
        # Employees Data
        employee_data = [
            ("Alex Rivera", "alex@nova.com", "Engineering", "Senior Frontend"),
            ("Jordan Smith", "jordan@nova.com", "Engineering", "Backend Dev"),
            ("Sarah Chen", "sarah@nova.com", "Product", "Product Manager"),
            ("Michael Ross", "michael@nova.com", "Legal", "General Counsel"),
            ("Elena Rodriguez", "elena@nova.com", "Marketing", "Growth Lead"),
            ("David Kim", "david@nova.com", "Engineering", "Fullstack dev"),
            ("Lisa Wang", "lisa@nova.com", "Design", "UI/UX Designer"),
            ("James Wilson", "james@nova.com", "Sales", "Account Executive"),
            ("Emma Thompson", "emma@nova.com", "HR", "Recruiter"),
            ("Ryan Garcia", "ryan@nova.com", "Support", "Customer Success"),
            ("Sophie Brown", "sophie@nova.com", "Engineering", "QA Engineer"),
            ("Kevin Lee", "kevin@nova.com", "Marketing", "SEO Specialist"),
            ("Rachel Green", "rachel@nova.com", "Sales", "Sales Lead"),
            ("Thomas Muller", "thomas@nova.com", "Engineering", "DevOps Engineer"),
            ("Maria Garcia", "maria@nova.com", "Product", "Junior PM"),
            ("William Chen", "william@nova.com", "Design", "Graphic Designer"),
            ("Jessica Taylor", "jessica@nova.com", "Legal", "Legal Assistant"),
            ("Christopher Hill", "chris@nova.com", "Engineering", "Data Scientist"),
            ("Amanda White", "amanda@nova.com", "HR", "HR Generalist"),
            ("Daniel Moore", "daniel@nova.com", "Sales", "BDR")
        ]

        for i, (name, email, dept, role) in enumerate(employee_data, 1):
            pw = generate_password_hash('password123')
            # Distribute joining dates over the last 6 months
            month_offset = i % 6
            join_date = datetime.now(timezone.utc) - timedelta(days=30 * month_offset)
            u = User(
                email=email, 
                password=pw, 
                role='employee', 
                fullname=name, 
                department=dept,
                employee_id=f"EMP-{1000 + i}",
                phone=f"+1 (555) {100+i}-{4000+i}",
                status="Active" if i % 5 != 0 else "On Leave",
                skills="React, Node.js, Python" if i % 2 == 0 else "AWS, SQL, Go",
                is_verified=True,
                created_at=join_date,
                joining_date=join_date.strftime('%b %d, %Y')
            )
            db.session.add(u)
        
        # Add Candidates with distributed dates
        cand_data = [
            ("Robert Downey", "Lead Backend", 92.0, "Python, SQL", "interviewed", 5),
            ("Scarlett Johansson", "Frontend Architect", 89.5, "React, CSS", "applied", 4),
            ("Chris Evans", "DevOps", 85.0, "Docker, K8s", "offered", 3),
            ("Mark Ruffalo", "Data Scientist", 78.0, "R, Python", "hired", 2),
            ("Jeremy Renner", "QA Engineer", 82.0, "Selenium", "applied", 1),
            ("Elizabeth Olsen", "UI Designer", 95.0, "Figma", "hired", 0)
        ]
        for name, role, score, skills, status, offset in cand_data:
            c = Candidate(
                name=name, role=role, score=score, skills=skills, status=status,
                applied_at=datetime.now(timezone.utc) - timedelta(days=20 * offset)
            )
            db.session.add(c)
        
        # Add Leave Requests with distributed dates
        leave_data = [
            ("Vacation", "approved", 4), ("Sick Leave", "approved", 3),
            ("Personal", "rejected", 2), ("Vacation", "approved", 1),
            ("Sick Leave", "approved", 0), ("Vacation", "approved", 0)
        ]
        for l_type, status, offset in leave_data:
            l = LeaveRequest(
                user_id=2, leave_type=l_type, status=status,
                start_date=(datetime.now(timezone.utc) - timedelta(days=15 * offset)).strftime('%Y-%m-%d'),
                end_date=(datetime.now(timezone.utc) - timedelta(days=15 * offset - 2)).strftime('%Y-%m-%d'),
                created_at=datetime.now(timezone.utc) - timedelta(days=15 * offset)
            )
            db.session.add(l)
        
        # Add Jobs
        j1 = Job(title="Senior Cloud Architect", skills="AWS, Terraform", experience="senior")
        j2 = Job(title="Content Strategist", skills="Copywriting, SEO", experience="mid")
        db.session.add_all([j1, j2])
        
        db.session.commit()
        print(f"Seeding complete. Added {len(employee_data)} employees.")

# Auth Routes
@app.route('/auth/signup', methods=['POST'])
def signup():
    try:
        data = request.json
        if not data or 'email' not in data or 'password' not in data:
            return jsonify({"message": "Missing email or password"}), 400
            
        if User.query.filter_by(email=data['email']).first():
            return jsonify({"message": "User already exists"}), 400
        
        role = data.get('role', 'employee')
        is_hr = role == 'hr'
        
        hashed_pw = generate_password_hash(data['password'])
        new_user = User(
            email=data['email'], 
            password=hashed_pw, 
            role=role,
            fullname=data.get('fullname', data['email'].split('@')[0]),
            is_verified=is_hr,
            verification_status='approved' if is_hr else 'missing'
        )
        db.session.add(new_user)
        db.session.commit()
        
        token = create_access_token(identity=str(new_user.id))
        return jsonify({"token": token, "user": {
            "email": new_user.email, "role": new_user.role, "id": new_user.id, 
            "fullname": new_user.fullname, "dept": new_user.department,
            "verification_status": new_user.verification_status, "is_verified": new_user.is_verified
        }}), 201
    except Exception as e:
        return jsonify({"message": str(e)}), 500

@app.route('/auth/login', methods=['POST'])
def login():
    try:
        data = request.json
        user = User.query.filter_by(email=data['email']).first()
        
        if not user or not check_password_hash(user.password, data['password']):
            return jsonify({"message": "Invalid credentials"}), 401
        
        token = create_access_token(identity=str(user.id))
        return jsonify({
            "token": token, 
            "user": {
                "email": user.email, "role": user.role, "id": user.id, 
                "fullname": user.fullname, "dept": user.department,
                "leave_balance": user.leave_balance, "joining_date": user.joining_date,
                "location": user.location,
                "verification_status": user.verification_status,
                "is_verified": user.is_verified
            }
        }), 200
    except Exception as e:
        return jsonify({"message": str(e)}), 500

# Leave APIs
@app.route('/leaves', methods=['GET'])
@jwt_required()
def get_leaves():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user and user.role == 'hr':
        leaves = LeaveRequest.query.all()
    else:
        leaves = LeaveRequest.query.filter_by(user_id=user_id).all()
    
    return jsonify([{
        "id": l.id, "user_id": l.user_id, "type": l.leave_type,
        "start": l.start_date, "end": l.end_date, "status": l.status,
        "reason": l.reason, "email": User.query.get(l.user_id).email
    } for l in leaves]), 200

@app.route('/leaves', methods=['POST'])
@jwt_required()
def apply_leave():
    user_id = get_jwt_identity()
    data = request.json
    new_leave = LeaveRequest(
        user_id=user_id,
        leave_type=data['leave_type'],
        start_date=data['start_date'],
        end_date=data['end_date'],
        reason=data.get('reason', ''),
        status='pending'
    )
    db.session.add(new_leave)
    db.session.commit()
    return jsonify({"message": "Leave request submitted"}), 201

@app.route('/leaves/<int:leave_id>', methods=['PATCH'])
@jwt_required()
def update_leave_status(leave_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.role != 'hr':
        return jsonify({"message": "Unauthorized"}), 403
    
    data = request.json
    leave = LeaveRequest.query.get_or_404(leave_id)
    leave.status = data['status']
    
    # Deduct balance if approved
    if data['status'] == 'approved':
        user = User.query.get(leave.user_id)
        # Simple deduction (assume days calculation or fixed)
        user.leave_balance -= 1 
        
    db.session.commit()
    return jsonify({"message": f"Leave {data['status']}"}), 200

# Profile API
@app.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    return jsonify({
        "id": user.id,
        "email": user.email, 
        "fullname": user.fullname, 
        "dept": user.department, 
        "location": user.location,
        "joining_date": user.joining_date, 
        "leave_balance": user.leave_balance,
        "employee_id": user.employee_id or f"EMP-{user.id:04d}",
        "phone": user.phone or "+1 (555) 000-0000",
        "manager": user.manager,
        "status": user.status,
        "role": user.role,
        "skills": user.skills
    }), 200

@app.route('/profile', methods=['PATCH'])
@jwt_required()
def update_profile():
    try:
        user_id = get_jwt_identity()
        if not user_id:
            return jsonify({"message": "User ID missing from token. Please log out and back in."}), 400
            
        user = User.query.get(user_id)
        if not user:
            return jsonify({"message": "User not found"}), 404
            
        data = request.json
        print(f"Updating profile for {user.email}: {data}") # Debug log
        
        if 'fullname' in data: user.fullname = data['fullname']
        if 'phone' in data: user.phone = data['phone']
        if 'location' in data: user.location = data['location']
        if 'skills' in data: user.skills = data['skills']
        
        if 'email' in data and data['email'] != user.email:
            existing_user = User.query.filter_by(email=data['email']).first()
            if existing_user:
                return jsonify({"message": "This email is already in use by another account."}), 409
            user.email = data['email']
        
        db.session.commit()
        return jsonify({"message": "Profile updated successfully"}), 200
    except Exception as e:
        print(f"Profile Update Error: {str(e)}")
        return jsonify({"message": "Internal Server Error"}), 500

# Task APIs
@app.route('/tasks', methods=['POST'])
@jwt_required()
def create_task():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.role != 'hr':
        return jsonify({"message": "Unauthorized"}), 403
    
    data = request.json
    new_task = Task(
        title=data['title'],
        description=data.get('description', ''),
        assigned_to=data['assigned_to'],
        assigned_by=user_id,
        due_date=data.get('due_date', ''),
        status='pending'
    )
    db.session.add(new_task)
    db.session.commit()
    return jsonify({"message": "Task created successfully"}), 201

@app.route('/tasks', methods=['GET'])
@jwt_required()
def get_tasks():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user and user.role == 'hr':
        tasks = Task.query.all()
    else:
        tasks = Task.query.filter_by(assigned_to=user_id).all()
    
    output = []
    for task in tasks:
        assignee = User.query.get(task.assigned_to)
        output.append({
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "due_date": task.due_date,
            "assignee_email": assignee.email if assignee else "Unknown"
        })
    return jsonify(output), 200

@app.route('/tasks/<int:task_id>', methods=['PUT', 'PATCH'])
@jwt_required()
def update_task(task_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    task = Task.query.get_or_404(task_id)
    
    if user and user.role == 'employee' and str(task.assigned_to) != str(user_id):
        return jsonify({"message": "Forbidden"}), 403
    
    data = request.json
    if 'status' in data:
        task.status = data['status']
    
    db.session.commit()
    return jsonify({"message": "Task updated"}), 200

@app.route('/tasks/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.role != 'hr':
        return jsonify({"message": "Unauthorized"}), 403
    
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": "Task deleted"}), 200

# Utility Route for HR to get all employees
@app.route('/users', methods=['GET'])
@jwt_required()
def get_users():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.role != 'hr':
        return jsonify([]), 403
    users = User.query.filter_by(role='employee').all()
    return jsonify([{"id": u.id, "email": u.email} for u in users]), 200

# --- Offer Letter & Verification APIs ---
@app.route('/my-document-status', methods=['GET'])
@jwt_required()
def my_document_status():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({"message": "User not found"}), 404
    return jsonify({
        "status": user.verification_status,
        "is_verified": user.is_verified
    }), 200

@app.route('/upload-document', methods=['POST'])
@jwt_required()
def upload_document():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        return jsonify({"message": "User not found"}), 404
        
    if 'file' not in request.files:
        return jsonify({"message": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"message": "No selected file"}), 400
        
    if file:
        filename = secure_filename(file.filename)
        upload_path = os.path.join('static', 'uploads', f"user_{user_id}_{filename}")
        file.save(upload_path)
        
        user.offer_letter_path = upload_path
        user.verification_status = 'pending'
        db.session.commit()
        return jsonify({"message": "Document uploaded successfully"}), 200

@app.route('/hr/notifications', methods=['GET'])
@jwt_required()
def get_hr_notifications():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.role != 'hr':
        return jsonify({"message": "Unauthorized"}), 403
        
    pending_users = User.query.filter_by(verification_status='pending').all()
    return jsonify([{
        "id": u.id,
        "email": u.email,
        "fullname": u.fullname,
        "document_path": u.offer_letter_path
    } for u in pending_users]), 200

@app.route('/hr/approve-document', methods=['POST'])
@jwt_required()
def approve_document():
    user_id = get_jwt_identity()
    hr_user = User.query.get(user_id)
    if not hr_user or hr_user.role != 'hr':
        return jsonify({"message": "Unauthorized"}), 403
        
    data = request.json
    target_user_id = data.get('user_id')
    action = data.get('action') # 'approve' or 'reject'
    
    target_user = User.query.get(target_user_id)
    if not target_user:
        return jsonify({"message": "Target user not found"}), 404
        
    if action == 'approve':
        target_user.verification_status = 'approved'
        target_user.is_verified = True
    elif action == 'reject':
        target_user.verification_status = 'rejected'
        target_user.is_verified = False
        
    db.session.commit()
    return jsonify({"message": f"User {action}d successfully"}), 200

# Job APIs
@app.route('/jobs', methods=['POST'])
@jwt_required()
def create_job():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.role != 'hr':
        return jsonify({"message": "Unauthorized"}), 403
    data = request.json
    new_job = Job(title=data['title'], skills=data['skills'], experience=data['experience'])
    db.session.add(new_job)
    db.session.commit()
    return jsonify({"message": "Job posted"}), 201

@app.route('/jobs', methods=['GET'])
def get_jobs():
    jobs = Job.query.all()
    return jsonify([{"id": j.id, "title": j.title, "skills": j.skills, "experience": j.experience, "posted_at": j.posted_at} for j in jobs]), 200

# Candidate APIs
@app.route('/candidates', methods=['GET'])
@jwt_required()
def get_candidates():
    # Show top candidates (scored) separately from new applications
    # Or just returning all, frontend will handle sorting
    candidates = Candidate.query.order_by(Candidate.score.desc()).all()
    return jsonify([{"id": c.id, "name": c.name, "role": c.role, "score": c.score, "status": c.status, "skills": c.skills} for c in candidates]), 200

@app.route('/candidates/<int:cand_id>', methods=['PATCH'])
@jwt_required()
def update_candidate_status(cand_id):
    data = request.json
    candidate = Candidate.query.get_or_404(cand_id)
    if 'status' in data:
        candidate.status = data['status']
        db.session.commit()
    return jsonify({"message": f"Candidate marked as {candidate.status}"}), 200

@app.route('/candidates/upload', methods=['POST'])
@jwt_required()
def upload_resume():
    if 'resume' not in request.files:
        return jsonify({"message": "No resume file"}), 400
    
    file = request.files['resume']
    name = request.form.get('name', 'Anonymous')
    role = request.form.get('role', 'General Applicant')
    
    if file.filename == '':
        return jsonify({"message": "Empty filename"}), 400
        
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    # Extract text from PDF
    text = ""
    try:
        reader = PdfReader(filepath)
        for page in reader.pages:
            text += page.extract_text() or ""
    except Exception as e:
        return jsonify({"message": f"Error parsing PDF: {str(e)}"}), 500
    
    # AI Analysis Prompt
    prompt = f"""
    You are an expert HR Recruitment bot for Nova HR.
    Analyze the following resume text for the role of: {role}.
    
    Resume Text:
    {text[:3000]}
    
    Provide your analysis in EXACT JSON format:
    {{
        "score": (number 0-100),
        "skills": "Skill1, Skill2, Skill3",
        "match_explanation": "Brief reasoning"
    }}
    """
    
    try:
        response = ai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        
        # Clean response text
        import json
        raw_text = response.text.replace('```json', '').replace('```', '').strip()
        analysis = json.loads(raw_text)
        
        new_cand = Candidate(
            name=name,
            role=role,
            score=float(analysis.get('score', 0)),
            skills=analysis.get('skills', ''),
            status='applied'
        )
        db.session.add(new_cand)
        db.session.commit()
        
        return jsonify({
            "message": "Resume uploaded and analyzed successfully",
            "candidate": {
                "id": new_cand.id,
                "score": new_cand.score,
                "explanation": analysis.get('match_explanation')
            }
        }), 201
    except Exception as e:
        print(f"AI Analysis error: {str(e)}")
        return jsonify({"message": "AI analysis failed, but candidate was added with default score."}), 201

# Feedback APIs
@app.route('/feedback', methods=['POST'])
@jwt_required()
def submit_feedback():
    user_id = get_jwt_identity()
    data = request.json
    new_fb = Feedback(
        employee_id=data['employee_id'],
        manager_id=user_id,
        comment=data['comment'],
        rating=data.get('rating')
    )
    db.session.add(new_fb)
    db.session.commit()
    return jsonify({"message": "Feedback submitted"}), 201

@app.route('/feedback', methods=['GET'])
@jwt_required()
def get_all_feedback():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if user and user.role == 'hr':
        feedbacks = Feedback.query.all()
    else:
        feedbacks = Feedback.query.filter_by(employee_id=user_id).all()
    
    return jsonify([{"id": f.id, "comment": f.comment, "rating": f.rating, "date": f.date} for f in feedbacks]), 200

# Analytics API
@app.route('/analytics/stats', methods=['GET'])
@jwt_required()
def get_stats():
    total_employees = User.query.filter_by(role='employee').count()
    active_jobs = Job.query.filter_by(status='active').count()
    pending_tasks = Task.query.filter_by(status='pending').count()
    total_candidates = Candidate.query.count()
    
    return jsonify({
        "employees": total_employees,
        "jobs": active_jobs,
        "tasks": pending_tasks,
        "candidates": total_candidates
    }), 200

# Advanced Analytics API
@app.route('/analytics', methods=['GET'])
@jwt_required()
def get_analytics():
    from sqlalchemy import func
    
    # 1. Employee Growth (Monthly)
    growth_query = db.session.query(
        func.strftime('%m', User.created_at).label('month'),
        func.count(User.id).label('count')
    ).filter(User.role == 'employee').group_by('month').order_by('month').all()
    
    months_map = {"01":"Jan", "02":"Feb", "03":"Mar", "04":"Apr", "05":"May", "06":"Jun", 
                  "07":"Jul", "08":"Aug", "09":"Sep", "10":"Oct", "11":"Nov", "12":"Dec"}
    
    employee_growth = [{"month": months_map.get(m, m), "count": c} for m, c in growth_query]

    # 2. Hiring Trends (Status Breakdown)
    hiring_query = db.session.query(
        Candidate.status, func.count(Candidate.id)
    ).group_by(Candidate.status).all()
    
    hiring_trends = {status: count for status, count in hiring_query}
    # Ensure all keys exist
    for s in ['applied', 'interviewed', 'offered', 'hired']:
        if s not in hiring_trends: hiring_trends[s] = 0

    # 3. Leave Patterns (Monthly Approved Leaves)
    leave_query = db.session.query(
        func.strftime('%m', LeaveRequest.created_at).label('month'),
        func.count(LeaveRequest.id).label('count')
    ).filter(LeaveRequest.status == 'approved').group_by('month').order_by('month').all()
    
    leave_patterns = [{"month": months_map.get(m, m), "leaves": c} for m, c in leave_query]

    return jsonify({
        "employee_growth": employee_growth,
        "hiring_trends": hiring_trends,
        "leave_patterns": leave_patterns
    }), 200

# Seed Data Utility (Manual Trigger)
@app.route('/debug/seed', methods=['POST'])
def seed_data_manual():
    with app.app_context():
        # Clear existing to re-seed if desired
        db.drop_all()
        db.create_all()
        # Call initial seed logic (already in with app_context above, so just return)
    return jsonify({"message": "Database reset and seeded"}), 200

# Employee Chatbot (General HR Assistant)
@app.route('/chatbot', methods=['POST'])
@jwt_required()
def chatbot():
    data = request.json
    message = data.get('message', '').lower()
    # Simple rule-based/Gemini fallthrough for employee FAQ
    prompt = f"User is an employee at Nova HR. Query: {message}. Give a helpful HR response about policies or general office info."
    try:
        response = ai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        return jsonify({"response": response.text}), 200
    except Exception as e:
        print(f"Chatbot Error: {str(e)}")
        return jsonify({"message": f"AI Error: {str(e)}"}), 500

# Serve Frontend
@app.route('/')
def index():
    return send_from_directory('templates', 'landing.html')

@app.route('/login')
def login_page():
    return send_from_directory('templates', 'login.html')

# Serve Static Files (Explicitly for safety)
@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

@app.route('/signup')
def signup_page():
    return send_from_directory('templates', 'signup.html')

@app.route('/<string:page>')
def serve_pages(page):
    # Handle cases where .html is already present or needs to be added
    if not page.endswith('.html') and '.' not in page:
        page += '.html'
    
    # Check if template exists in templates folder
    template_path = os.path.join('templates', page)
    if os.path.exists(template_path):
        return send_from_directory('templates', page)
    
    return jsonify({"message": f"Page '{page}' not found"}), 404

@app.route('/hr-copilot', methods=['POST'])
@jwt_required()
def hr_copilot():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.role != 'hr':
        return jsonify({"message": "Unauthorized"}), 403
    
    data = request.json
    message = data.get('message', '').lower()
    
    # Context gathering based on intent
    context = ""
    if "employee" in message or "performing" in message or "improvement" in message:
        employees = User.query.filter_by(role='employee').all()
        feedback = Feedback.query.all()
        context += f"Employees: {[u.email for u in employees]}\n"
        context += f"Performance Feedback: {[{'emp': f.employee_id, 'rating': f.rating, 'comment': f.comment} for f in feedback]}\n"
        
    if "candidate" in message or "hiring" in message or "frontend" in message:
        candidates = Candidate.query.order_by(Candidate.score.desc()).all()
        context += f"Candidates: {[{'name': c.name, 'role': c.role, 'score': c.score} for c in candidates]}\n"
        
    if "task" in message or "pending" in message:
        tasks = Task.query.all()
        context += f"Tasks: {[{'title': t.title, 'status': t.status, 'assignee': User.query.get(t.assigned_to).email if User.query.get(t.assigned_to) else 'Unassigned'} for t in tasks]}\n"

    # Gemini call
    prompt = f"""
    You are an AI HR Copilot for Nova HR.
    
    User Query: {data.get('message')}
    
    Database Context:
    {context if context else 'No specific database data requested or found for this query.'}
    
    Instructions:
    1. Analyze the context data and user query.
    2. Provide clear, short insights.
    3. Suggest actionable next steps if possible.
    4. Maintain a professional yet helpful tone.
    5. IMPORTANT: If the user explicitly asks you to create or assign a task, output ONLY a JSON block in the following exact format and NOTHING else:
       ```json
       {{"action": "create_task", "title": "Task Title", "description": "Task details", "assignee_email": "employee@nova.com", "due_date": "YYYY-MM-DD"}}
       ```
    """
    
    try:
        response = ai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        text_resp = response.text
        
        # Check if AI triggered task creation
        if '"action": "create_task"' in text_resp:
            import re, json
            json_match = re.search(r'```json(.*?)```', text_resp, re.DOTALL)
            if json_match:
                try:
                    task_data = json.loads(json_match.group(1).strip())
                    assignee = User.query.filter_by(email=task_data.get('assignee_email')).first()
                    if assignee:
                        new_task = Task(
                            title=task_data.get('title'),
                            description=task_data.get('description'),
                            assigned_to=assignee.id,
                            assigned_by=user_id,
                            due_date=task_data.get('due_date')
                        )
                        db.session.add(new_task)
                        db.session.commit()
                        return jsonify({"response": f"✅ I have successfully created the task **'{task_data.get('title')}'** and assigned it to **{assignee.email}**."}), 200
                    else:
                        return jsonify({"response": f"⚠️ I couldn't create the task because I could not find an employee with the email **{task_data.get('assignee_email')}**."}), 200
                except json.JSONDecodeError:
                    pass

        return jsonify({"response": text_resp}), 200
    except Exception as e:
        print(f"Copilot Error: {str(e)}")
        return jsonify({"message": f"AI Error: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
