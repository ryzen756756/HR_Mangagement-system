from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
 
db = SQLAlchemy()
 
 
class TemplateAccessMixin:
    def __getitem__(self, key):
        value = getattr(self, key)
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return value
 
 
class Settings(TemplateAccessMixin, db.Model):
    __tablename__ = "settings"
 
    id = db.Column(db.Integer, primary_key=True, default=1)
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)
    radius = db.Column(db.Integer)
 
 
class Employee(TemplateAccessMixin, db.Model):
    __tablename__ = "employees"
 
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(150), nullable=False)
    username = db.Column(db.Unicode(80), unique=True, nullable=False, index=True)
    password = db.Column(db.Unicode(255), nullable=False)
    dept = db.Column(db.Unicode(100))
    role = db.Column(db.Unicode(20), nullable=False, default="Employee")
    photo = db.Column(db.Unicode(255))
    face_encoding = db.Column(db.UnicodeText)
    hourly_rate = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
 
    attendance_records = db.relationship(
        "Attendance",
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    leave_requests = db.relationship(
        "LeaveRequest",
        back_populates="employee",
        cascade="all, delete-orphan",
    )
    payroll_history = db.relationship(
        "PayrollHistory",
        back_populates="employee",
        cascade="all, delete-orphan",
    )
 
    @property
    def department(self):
        return self.dept
 
 
class Attendance(TemplateAccessMixin, db.Model):
    __tablename__ = "attendance"
 
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("employees.id", ondelete="CASCADE"))
    date = db.Column(db.Date, nullable=False, index=True)
    time = db.Column(db.Time)
    check_out_time = db.Column(db.Time)
    work_hours = db.Column(db.Float, nullable=False, default=0.0)
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)
    status = db.Column(db.Unicode(100))
    photo = db.Column(db.Unicode(255))
 
    employee = db.relationship("Employee", back_populates="attendance_records")
 
 
class LeaveRequest(TemplateAccessMixin, db.Model):
    __tablename__ = "leave_requests"
 
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("employees.id", ondelete="CASCADE"))
    leave_type = db.Column(db.Unicode(100))
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    reason = db.Column(db.UnicodeText)
    status = db.Column(db.Unicode(20), nullable=False, default="Pending")
    request_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
 
    employee = db.relationship("Employee", back_populates="leave_requests")
 
 
class PayrollHistory(TemplateAccessMixin, db.Model):
    __tablename__ = "payroll_history"
 
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("employees.id", ondelete="CASCADE"))
    month = db.Column(db.Unicode(7), nullable=False, index=True)
    total_hours = db.Column(db.Float, nullable=False, default=0.0)
    hourly_rate = db.Column(db.Float, nullable=False, default=0.0)
    basic_salary = db.Column(db.Float, nullable=False, default=0.0)
    bonus = db.Column(db.Float, nullable=False, default=0.0)
    deduction = db.Column(db.Float, nullable=False, default=0.0)
    net_salary = db.Column(db.Float, nullable=False, default=0.0)
    issue_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
 
    employee = db.relationship("Employee", back_populates="payroll_history")
 
 
class Announcement(TemplateAccessMixin, db.Model):
    __tablename__ = "announcements"
 
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Unicode(200), nullable=False)
    message = db.Column(db.UnicodeText, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
 
    comments = db.relationship(
        "AnnouncementComment",
        back_populates="announcement",
        cascade="all, delete-orphan",
    )
 
 
class AnnouncementComment(TemplateAccessMixin, db.Model):
    __tablename__ = "announcement_comments"
 
    id = db.Column(db.Integer, primary_key=True)
    announcement_id = db.Column(
        db.Integer,
        db.ForeignKey("announcements.id", ondelete="CASCADE"),
    )
    user_name = db.Column(db.Unicode(150))
    comment = db.Column(db.UnicodeText, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
 
    announcement = db.relationship("Announcement", back_populates="comments")
 
 
class Job(TemplateAccessMixin, db.Model):
    __tablename__ = "jobs"
 
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Unicode(200), nullable=False)
    description = db.Column(db.UnicodeText, nullable=False)
    department = db.Column(db.Unicode(100), nullable=False)
    required_skills = db.Column(db.UnicodeText, nullable=False)
    experience_level = db.Column(db.Unicode(50), default="Mid-Level")
    salary_range = db.Column(db.Unicode(100))
    location = db.Column(db.Unicode(200))
    status = db.Column(db.Unicode(20), default="Open")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
 
    applications = db.relationship(
        "JobApplication",
        back_populates="job",
        cascade="all, delete-orphan",
    )
 
 
class Applicant(TemplateAccessMixin, db.Model):
    __tablename__ = "applicants"
 
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.Unicode(200), nullable=False)
    email = db.Column(db.Unicode(120), nullable=False, unique=True, index=True)
    phone = db.Column(db.Unicode(20), nullable=False)
    city = db.Column(db.Unicode(100), default='غير محدد')  # 🚀 إضافة خانة المدينة هنا لإنهاء الخطأ
    cv_filename = db.Column(db.Unicode(255), nullable=False)
    cv_text = db.Column(db.UnicodeText)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
 
    applications = db.relationship(
        "JobApplication",
        back_populates="applicant",
        cascade="all, delete-orphan",
    )
 
 
class JobApplication(TemplateAccessMixin, db.Model):
    __tablename__ = "job_applications"
 
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    applicant_id = db.Column(db.Integer, db.ForeignKey("applicants.id", ondelete="CASCADE"), nullable=False)
    status = db.Column(db.Unicode(50), default="Submitted")
    matching_score = db.Column(db.Float, default=0.0)
    ai_feedback = db.Column(db.UnicodeText)
    extracted_keywords = db.Column(db.UnicodeText)
    applied_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    reviewed_by = db.Column(db.Integer, db.ForeignKey("employees.id"))
    notes = db.Column(db.UnicodeText)
 
    job = db.relationship("Job", back_populates="applications")
    applicant = db.relationship("Applicant", back_populates="applications")
    reviewer = db.relationship("Employee", foreign_keys=[reviewed_by])