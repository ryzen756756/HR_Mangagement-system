import os
from flask import Blueprint, request, redirect, render_template, session, url_for, abort, jsonify, current_app, send_from_directory
# 🚀 التعديل 1: ضفنا استيراد جدول الموظفين (Employee)
from models import db, Job, JobApplication, Applicant, Employee

# تعريف الـ Blueprint
jobs_bp = Blueprint('jobs_bp', __name__)

# 1. مسار الوظائف للعامة (Careers)
@jobs_bp.route('/jobs', methods=['GET'])
def list_jobs():
    jobs = Job.query.order_by(Job.created_at.desc()).all()
    # إذا كان الطلب AJAX يتوقع JSON (مفيد لو الـ Frontend بيقرأ البيانات ديناميكياً)
    if request.headers.get('Accept') == 'application/json':
        jobs_data = [{"id": j.id, "title": j.title, "location": j.location, "status": j.status} for j in jobs]
        return jsonify({"status": "success", "jobs": jobs_data})
        
    return render_template('jobs.html', jobs=jobs)

# 2. مسار إضافة الوظائف وعرضها (Admin)
@jobs_bp.route('/admin/jobs', methods=['GET', 'POST'])
def admin_jobs():
    if session.get('role') != 'Admin': 
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        # التحقق مما إذا كان الطلب قادم كـ JSON (عن طريق Fetch/AJAX)
        if request.is_json:
            data = request.get_json()
            new_job = Job(
                title=data.get('title'),
                department=data.get('department'),
                experience_level=data.get('experience_level', 'Mid-Level'),
                salary_range=data.get('salary_range'),
                location=data.get('location'),
                description=data.get('description'),
                required_skills=data.get('required_skills'),
                status="Open"
            )
            db.session.add(new_job)
            db.session.commit()
            return jsonify({"status": "success", "message": "تم إضافة الوظيفة بنجاح!"})
            
        # لو الطلب قادم من Form HTML عادية
        else:
            new_job = Job(
                title=request.form.get('title'),
                department=request.form.get('department'),
                experience_level=request.form.get('experience_level', 'Mid-Level'),
                salary_range=request.form.get('salary_range'),
                location=request.form.get('location'),
                description=request.form.get('description'),
                required_skills=request.form.get('required_skills'),
                status="Open"
            )
            db.session.add(new_job)
            db.session.commit()
            return redirect('/admin/jobs')

    all_jobs = Job.query.order_by(Job.created_at.desc()).all()
    return render_template('admin_jobs.html', jobs=all_jobs)

# 3. مسار تغيير حالة الوظيفة
@jobs_bp.route('/admin/jobs/toggle/<int:job_id>', methods=['GET', 'POST'])
def toggle_job_status(job_id):
    if session.get('role') != 'Admin': abort(403)
    
    job = db.session.get(Job, job_id)
    if job:
        job.status = "Closed" if job.status == "Open" else "Open"
        db.session.commit()
        
        # لو الـ Frontend بيعمل Toggle بـ AJAX
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
            return jsonify({"status": "success", "new_status": job.status})
            
    return redirect('/admin/jobs')

# مسار إضافي مخصص لجلب البيانات كـ API (في حال كان الـ Frontend يطلب هذا المسار تحديداً)
@jobs_bp.route('/api/jobs', methods=['GET'])
def api_get_jobs():
    jobs = Job.query.order_by(Job.created_at.desc()).all()
    jobs_data = [{
        "id": j.id, 
        "title": j.title, 
        "department": j.department, 
        "status": j.status
    } for j in jobs]
    return jsonify({"status": "success", "jobs": jobs_data})

# 4. مسار طلبات التقديم (Applications)
@jobs_bp.route('/admin/applications')
def admin_applications():
    if session.get('role') != 'Admin': return redirect(url_for('auth.login'))
    
    all_apps = JobApplication.query.all()
    processed_applications = []
    
    for app in all_apps:
        match_score = 0
        job = db.session.get(Job, app.job_id)
        
        applicant = db.session.get(Applicant, app.applicant_id)
        candidate_name = applicant.full_name if applicant else "غير معروف"
        cv_filename = applicant.cv_filename if applicant else ""
        
        if job and job.required_skills:
            req_skills = [s.strip().lower() for s in job.required_skills.split(',') if s.strip()]
            if req_skills:
                cand_text = f"{candidate_name} {getattr(app, 'skills_text', '')} {cv_filename}".lower()
                matched_count = sum(1 for skill in req_skills if skill in cand_text)
                match_score = int((matched_count / len(req_skills)) * 100)
                
        app.match_score = match_score
        app.job_title = job.title if job else "وظيفة غير معروفة"
        app.candidate_name = candidate_name  
        app.cv_filename = cv_filename        
        
        processed_applications.append(app)
        
    processed_applications.sort(key=lambda x: x.match_score, reverse=True)
    return render_template('admin_applications.html', applications=processed_applications)


# -------------------------------------------------------------
# مسارات زراير صفحة الطلبات (تحميل الـ CV وتغيير الحالة)
# -------------------------------------------------------------

# 5. مسار تحميل وعرض الـ CV
@jobs_bp.route('/admin/applications/cv/<int:app_id>', methods=['GET'])
def download_cv(app_id):
    if session.get('role') != 'Admin': 
        abort(403)
        
    application = db.session.get(JobApplication, app_id)
    if not application:
        abort(404)
        
    applicant = db.session.get(Applicant, application.applicant_id)
    if not applicant or not applicant.cv_filename:
        return "ملف السيرة الذاتية غير موجود", 404
        
    # تحديد مسار الفولدر اللي فيه الملفات المرفوعة
    uploads_dir = os.path.join(current_app.static_folder, 'uploads')
    return send_from_directory(uploads_dir, applicant.cv_filename)

# 6. مسار تحديث حالة الطلب (قبول، رفض، الخ) وإضافة الموظف تلقائياً
@jobs_bp.route('/admin/applications/update/<int:app_id>', methods=['POST'])
def update_application_status(app_id):
    if session.get('role') != 'Admin': 
        return jsonify({"status": "error", "message": "غير مصرح لك"}), 403
        
    application = db.session.get(JobApplication, app_id)
    if not application:
        return jsonify({"status": "error", "message": "الطلب غير موجود"}), 404
        
    data = request.get_json(silent=True) or request.form
    new_status = data.get('status')
    
    if new_status:
        # 🚀 التعديل 2: اللوجيك الذكي لنقل المتقدم لجدول الموظفين عند القبول
        # نتأكد إن الحالة الجديدة هي قبول، وإننا مقبلناهوش قبل كده عشان ميتكررش
        if new_status in ['Accepted', 'Approved', 'قبول', 'مقبول'] and application.status not in ['Accepted', 'Approved', 'قبول', 'مقبول']:
            applicant = db.session.get(Applicant, application.applicant_id)
            job = db.session.get(Job, application.job_id)
            
            if applicant:
                # استنتاج اسم المستخدم من الإيميل (مثال: ahmed@gmail.com -> ahmed)
                base_username = applicant.email.split('@')[0] if applicant.email else f"user_{applicant.id}"
                
                # التأكد إن اليوزرنيم مش متسجل لموظف تاني
                existing_user = Employee.query.filter_by(username=base_username).first()
                if existing_user:
                    base_username = f"{base_username}_{applicant.id}" # إضافة رقم المتقدم لضمان عدم التكرار
                
                # إنشاء حساب الموظف الجديد
                new_employee = Employee(
                    name=applicant.full_name,
                    username=base_username,
                    password="123",            # باسورد افتراضي
                    role="Employee",           # صلاحية موظف عادي
                    dept=job.department if job else "عام",
                    hourly_rate=100.0,         # مرتب للساعة افتراضي (ممكن يتعدل من الإدارة)
                    photo="",                  # لسه متصورش
                    face_encoding=""           # لسه مفيش بصمة وجه
                )
                db.session.add(new_employee)

        # تحديث حالة الطلب أياً كانت
        application.status = new_status
        db.session.commit()
        return jsonify({"status": "success", "message": "تم تحديث حالة الطلب بنجاح"})
        
    return jsonify({"status": "error", "message": "لم يتم إرسال حالة جديدة"}), 400