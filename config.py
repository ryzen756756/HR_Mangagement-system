import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = "mahmoud_123_safe"
    
    SQLALCHEMY_DATABASE_URI = "postgresql://odoo17:odoo17@localhost:5432/hr_map_db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MAIL_SERVER = "smtp.gmail.com"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "hr.system0100@gmail.com"
    MAIL_PASSWORD = "pdsoblzfjdoslrri"
    MAIL_DEFAULT_SENDER = "hr.system0100@gmail.com"

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    UPLOAD_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}

    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    CV_UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "cv_uploads")

    ONBOARDING_EMAIL_TEMPLATE = "Welcome to {company_name}!"
    DEFAULT_EMPLOYEE_PASSWORD_LENGTH = 12