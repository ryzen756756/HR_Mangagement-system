from flask import Flask, redirect, session, render_template, request, jsonify
from config import Config
from models import db, Settings, Employee, Attendance, Announcement, AnnouncementComment, LeaveRequest, PayrollHistory, Job, JobApplication
import os
from datetime import timedelta

from routes_auth import auth_bp 
from jobs_routes import jobs_bp
from routes_careers import careers_bp
from routes_admin import setup_admin_routes
from routes_employee import setup_employee_routes

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config.from_object(Config)

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/hr_db'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)
app.secret_key = 'your_secret_key_here'

db.init_app(app)

UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.register_blueprint(auth_bp)
app.register_blueprint(jobs_bp)
app.register_blueprint(careers_bp)

setup_admin_routes(app, db, Employee, Attendance, Settings, LeaveRequest, PayrollHistory, Announcement, AnnouncementComment, UPLOAD_FOLDER, Job, JobApplication)
setup_employee_routes(app, db, Employee, Attendance, Settings, LeaveRequest, PayrollHistory, Announcement, AnnouncementComment, UPLOAD_FOLDER)

@app.context_processor
def inject_user():
    return dict(session=session)

@app.errorhandler(404)
def page_not_found(e):
    is_ajax = request.headers.get('Accept') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.path.startswith('/api')
    if is_ajax:
        return jsonify({"status": "error", "message": f"المسار ده مش موجود في الباك إيند: {request.path}"}), 404
        
    return "صفحة غير موجودة - 404", 404

@app.errorhandler(500)
def server_error(e):
    return "حدث خطأ في الخادم - 500", 500

@app.route('/')
def index():
    if session.get('logged_in'):
        if session.get('role') == 'Admin':
            return redirect('/dashboard')
        return redirect('/emp_dashboard')
    return redirect('/login')

def init_db():
    with app.app_context():
        db.create_all()
        
        if db.session.get(Settings, 1) is None:
            db.session.add(Settings(id=1, lat=30.0444, lng=31.2357, radius=20000))
        if Employee.query.filter_by(username="admin").first() is None:
            admin_user = Employee(username="admin", password="123", name="المدير العام", role="Admin", dept="عام")
            db.session.add(admin_user)
        db.session.commit()

init_db()

if __name__ == '__main__':
    app.run(debug=True, port=5050)