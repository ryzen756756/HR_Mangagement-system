from datetime import datetime
import os
from flask import (
    Blueprint,
    redirect,
    render_template,
    render_template_string,
    request,
    session,
    url_for,
)

# 1. تعريف الـ Blueprint باسم 'auth'
auth_bp = Blueprint("auth", __name__)

# نترك المجموعة هنا لتسجيل طلبات إعادة التعيين
RESET_REQUESTS = set()


# 2. مسار تسجيل الدخول
@auth_bp.route("/", methods=["GET", "POST"])
def login():
    from models import Employee

    error_html = ""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = Employee.query.filter_by(
            username=username, password=password
        ).first()

        if user:
            session.update({
                "logged_in": True,
                "user_id": user.id,
                "user_name": user.name,
                "role": user.role,
            })

            # التوجيه للـ Routes اللي في ملف app.py الرئيسي مباشرة
            if user.role == "Admin":
                return redirect(url_for("dashboard"))
            else:
                return redirect(url_for("employee_dashboard"))

        error_html = '<div style="color: #721c24; background-color: #f8d7da; border: 1px solid #f5c6cb; padding: 10px; margin-bottom: 15px; border-radius: 5px; text-align: center; font-weight: bold; font-family: Arial;">❌ خطأ في البيانات!</div>'

    original_html = render_template("login.html")

    # استخدام 'auth.forgot_password' المطبقة لاسم البلوبرنت صح
    magic_button = f"""<div style="text-align: center; margin-top: 10px;">
        <a href="{url_for('auth.forgot_password')}" style="color: #666; font-size: 0.85em; text-decoration: none; font-family: Arial;">نسيت كلمة المرور؟ 🔐</a>
    </div>"""

    if error_html and "<form" in original_html:
        original_html = original_html.replace("<form", error_html + "<form")

    if "</form>" in original_html:
        return original_html.replace("</form>", magic_button + "</form>")

    return original_html + magic_button


# 3. مسار نسيت كلمة المرور
@auth_bp.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    from models import Employee

    if request.method == "POST":
        username = request.form.get("username")
        user = Employee.query.filter_by(username=username).first()

        if user:
            RESET_REQUESTS.add(username)
            return f'<script>alert("✅ تم إرسال طلب للإدارة"); window.location.href="{url_for("auth.login")}";</script>'
        else:
            return '<script>alert("❌ حساب غير مسجل!"); window.history.back();</script>'

    html_content = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head><meta charset="UTF-8"><title>استرجاع كلمة المرور</title></head>
    <body style="font-family: Arial; text-align: center; margin-top: 50px; background-color: #f4f4f4;">
        <div style="background: white; width: 420px; margin: auto; padding: 30px; border-radius: 10px; box-shadow: 0px 0px 15px #ccc;">
            <h2 style="color: #6f42c1;">🛠️ طلب استعادة كلمة المرور</h2>
            <form method="POST" action="{url_for('auth.forgot_password')}">
                <input type="text" name="username" placeholder="اسم المستخدم (Username)" required style="width: 85%; margin-bottom: 20px; padding: 10px; border-radius: 5px; border: 1px solid #ccc;"><br>
                <button type="submit" style="width: 90%; padding: 12px; background: #6f42c1; color: white; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; font-weight: bold;">📩 إرسال الطلب</button>
            </form>
            <br><a href="{url_for('auth.login')}" style="display: inline-block; padding: 10px 20px; background: #6c757d; color: white; text-decoration: none; border-radius: 5px; font-size: 0.85em;">🔙 رجوع لتسجيل الدخول</a>
        </div>
    </body>
    </html>
    """
    return render_template_string(html_content)


# 4. تسجيل الخروج
@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))