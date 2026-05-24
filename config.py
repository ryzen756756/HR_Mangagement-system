import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = "mahmoud_123_safe"
    
    # رابط الاتصال بقاعدة البيانات باستخدام مستخدم أودو
    SQLALCHEMY_DATABASE_URI = "postgresql://odoo17:odoo17@localhost:5432/hr_map_db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # إعدادات البريد الإلكتروني (Gmail SMTP)
    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "hr.system0100@gmail.com"
    MAIL_PASSWORD = "pdsoblzfjdoslrri"
    MAIL_DEFAULT_SENDER = "hr.system0100@gmail.com"

    # إعدادات رفع الملفات
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    UPLOAD_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}

    # إعدادات التوظيف
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    CV_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "cv_uploads")

    # إعدادات الـ Onboarding
    ONBOARDING_EMAIL_TEMPLATE = "Welcome to {company_name}!"
    DEFAULT_EMPLOYEE_PASSWORD_LENGTH = 12