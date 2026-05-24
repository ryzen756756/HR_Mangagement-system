import os
import json
from flask import Blueprint, request, redirect, render_template, session, url_for, abort, jsonify, current_app, send_from_directory
from models import db, Job, JobApplication, Applicant, Employee

jobs_bp = Blueprint('jobs_bp', __name__)

@jobs_bp.route('/jobs', methods=['GET'])
def list_jobs():
    jobs = Job.query.order_by(Job.created_at.desc()).all()
    if request.headers.get('Accept') == 'application/json':
        jobs_data = [{"id": j.id, "title": j.title, "location": j.location, "status": j.status} for j in jobs]
        return jsonify({"status": "success", "jobs": jobs_data})
    return render_template('jobs.html', jobs=jobs)

@jobs_bp.route('/admin/jobs', methods=['GET', 'POST'])
def admin_jobs():
    if session.get('role') != 'Admin': return redirect(url_for('auth.login'))
    if request.method == 'POST':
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
    job_statuses_dict = {j.id: j.status for j in all_jobs}
    
    html_content = render_template('admin_jobs.html', jobs=all_jobs)
    
    js_injection_jobs = f"""
    <script>
    const jobStatuses = {json.dumps(job_statuses_dict)};
    document.addEventListener('DOMContentLoaded', function() {{
        let actionButtons = document.querySelectorAll('.btn-action');
        actionButtons.forEach(btn => {{
            btn.style.display = 'inline-block';
            btn.style.visibility = 'visible';
            btn.style.opacity = '1';
            if(btn.parentElement) {{ btn.parentElement.style.display = 'flex'; }}
        }});

        setInterval(() => {{
            document.querySelectorAll('.alert, div[style*="background"], p, span').forEach(el => {{
                let text = el.innerText || el.textContent;
                if (el.children.length === 0 && (text.includes('بنجاح') || text.includes('تم إضافة') || text.includes('تم التعديل'))) {{
                    let alertBox = el.closest('.alert') || el.closest('div[style*="background"]') || el;
                    if (alertBox) {{
                        alertBox.style.setProperty('background-color', '#d4edda', 'important');
                        alertBox.style.setProperty('color', '#155724', 'important');
                        alertBox.style.setProperty('border', '1px solid #c3e6cb', 'important');
                        alertBox.style.setProperty('padding', '15px', 'important');
                        alertBox.style.setProperty('border-radius', '5px', 'important');
                    }}
                }}
            }});

            document.querySelectorAll('.job-card').forEach(card => {{
                let cardIdStr = card.getAttribute('id');
                if(!cardIdStr || !cardIdStr.includes('job-')) return;
                let jobId = cardIdStr.split('-')[1];
                let realStatus = jobStatuses[jobId]; 

                let badges = card.querySelectorAll('.status-badge, span, badge');
                badges.forEach(badge => {{
                    let bClass = badge.className || '';
                    let bText = badge.innerText || badge.textContent;
                    if (bClass.includes('status-badge') || bText.trim() === 'مفتوحة' || bText.trim() === 'مغلقة' || bText.trim() === 'Open' || bText.trim() === 'Closed') {{
                        if (realStatus === 'Closed') {{
                            badge.innerText = 'مغلقة';
                            badge.style.setProperty('background-color', '#dc3545', 'important');
                            badge.style.setProperty('color', 'white', 'important');
                        }} else {{
                            badge.innerText = 'مفتوحة';
                            badge.style.setProperty('background-color', '#28a745', 'important');
                            badge.style.setProperty('color', 'white', 'important');
                        }}
                    }}
                }});

                let btns = card.querySelectorAll('button, .btn-toggle');
                btns.forEach(btn => {{
                    let onClickAttr = btn.getAttribute('onclick') || '';
                    let btnText = btn.innerText || btn.textContent;
                    
                    if (onClickAttr.includes('toggleJob') || btnText.includes('إغلاق') || btnText.includes('فتح')) {{
                        if (realStatus === 'Closed') {{
                            btn.innerHTML = '🔓 فتح الوظيفة';
                            btn.style.setProperty('background-color', '#28a745', 'important');
                            btn.style.setProperty('border-color', '#28a745', 'important');
                            btn.style.setProperty('color', 'white', 'important');
                        }} else {{
                            btn.innerHTML = '🔒 إغلاق';
                            btn.style.setProperty('background-color', '#ffc107', 'important');
                            btn.style.setProperty('border-color', '#ffc107', 'important');
                            btn.style.setProperty('color', 'black', 'important');
                        }}

                        btn.removeAttribute('onclick');
                        btn.onclick = function(e) {{
                            e.preventDefault();
                            e.stopPropagation();
                            fetch('/admin/jobs/toggle/' + jobId, {{
                                method: 'POST',
                                headers: {{
                                    'Accept': 'application/json',
                                    'X-Requested-With': 'XMLHttpRequest'
                                }}
                            }}).then(res => res.json()).then(data => {{
                                if(data.status === 'success') window.location.reload();
                            }});
                        }};
                    }}
                }});
            }});
        }}, 300);
    }});
    </script>
    """
    if '</body>' in html_content:
        return html_content.replace('</body>', js_injection_jobs + '</body>')
    return html_content + js_injection_jobs

@jobs_bp.route('/admin/jobs/delete/<int:job_id>', methods=['POST', 'GET'])
def delete_job(job_id):
    if session.get('role') != 'Admin': return jsonify({"status": "error"}), 403
    job = db.session.get(Job, job_id)
    if job:
        db.session.delete(job)
        db.session.commit()
        return jsonify({"status": "success", "message": "تم حذف الوظيفة بنجاح"})
    return redirect('/admin/jobs')

@jobs_bp.route('/admin/jobs/edit/<int:job_id>', methods=['POST'])
def edit_job(job_id):
    if session.get('role') != 'Admin': return jsonify({"status": "error"}), 403
    job = db.session.get(Job, job_id)
    if job:
        data = request.get_json(silent=True) or request.form
        if data.get('title'): job.title = data.get('title')
        if data.get('department'): job.department = data.get('department')
        if data.get('salary_range'): job.salary_range = data.get('salary_range')
        if data.get('location'): job.location = data.get('location')
        if data.get('description'): job.description = data.get('description')
        if data.get('required_skills'): job.required_skills = data.get('required_skills')
        db.session.commit()
        return jsonify({"status": "success", "message": "تم التعديل بنجاح"})
    return redirect('/admin/jobs')

@jobs_bp.route('/admin/jobs/toggle/<int:job_id>', methods=['GET', 'POST'])
def toggle_job_status(job_id):
    if session.get('role') != 'Admin': abort(403)
    job = db.session.get(Job, job_id)
    if job:
        job.status = "Closed" if job.status == "Open" else "Open"
        db.session.commit()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.is_json:
            return jsonify({"status": "success", "new_status": job.status})
    return redirect('/admin/jobs')

@jobs_bp.route('/api/jobs', methods=['GET'])
def api_get_jobs():
    jobs = Job.query.order_by(Job.created_at.desc()).all()
    jobs_data = [{"id": j.id, "title": j.title, "department": j.department, "status": j.status} for j in jobs]
    return jsonify({"status": "success", "jobs": jobs_data})

@jobs_bp.route('/admin/applications')
def admin_applications():
    if session.get('role') != 'Admin': return redirect(url_for('auth.login'))
    
    all_apps = JobApplication.query.order_by(JobApplication.applied_at.desc()).all()
    apps_cities = {}
    
    for app in all_apps:
        job = db.session.get(Job, app.job_id)
        applicant = db.session.get(Applicant, app.applicant_id)
        
        candidate_name = applicant.full_name if applicant else "غير معروف"
        cv_filename = applicant.cv_filename if applicant else ""
        city = applicant.city if applicant and hasattr(applicant, 'city') else "غير محدد"
        email = applicant.email.split(' | ')[0] if applicant and applicant.email else ""
        phone = applicant.phone if applicant else ""
                
        app.job_title = job.title if job else "وظيفة غير معروفة"
        app.candidate_name = candidate_name  
        app.cv_filename = cv_filename        
        app.city = city
        app.clean_email = email
        app.phone = phone
        
        apps_cities[app.id] = city
        
    html_content = render_template('admin_applications.html', applications=all_apps)

    js_injection_apps = f"""
    <style>
        .matching-score {{
            display: none !important;
            visibility: hidden !important;
            opacity: 0 !important;
        }}
    </style>
    <script>
    const appsCities = {json.dumps(apps_cities)};
    document.addEventListener('DOMContentLoaded', function() {{
        setInterval(() => {{
            document.querySelectorAll('.application-card').forEach(card => {{
                let cardIdStr = card.getAttribute('id');
                if(!cardIdStr || !cardIdStr.includes('app-')) return;
                let appId = cardIdStr.split('-')[1];
                let city = appsCities[appId] || 'غير محدد';

                let contactDiv = card.querySelector('.applicant-contact');
                if (contactDiv && !contactDiv.innerHTML.includes('fa-location-dot')) {{
                    let cityHtml = ` &nbsp;|&nbsp; <span style="color:#666;"><i class="fa-solid fa-location-dot" style="color:var(--primary-color);"></i> ${{city}}</span>`;
                    contactDiv.insertAdjacentHTML('beforeend', cityHtml);
                }}
                
                let onboardBtns = card.querySelectorAll('.btn-onboard');
                onboardBtns.forEach(btn => {{
                    let onClickAttr = btn.getAttribute('onclick') || '';
                    if (onClickAttr.includes('onboardApplicant')) {{
                        btn.removeAttribute('onclick');
                        btn.onclick = function(e) {{
                            e.preventDefault();
                            if (!confirm('هل تريد تعيين هذا المتقدم كموظف جديد وإضافته لقائمة الموظفين؟')) return;
                            fetch('/admin/applications/onboard/' + appId, {{ method: 'POST' }})
                            .then(r => r.json())
                            .then(data => {{
                                let alertBox = document.getElementById('alertMsg');
                                if(alertBox) {{
                                    alertBox.className = 'alert alert-' + (data.status === 'success' ? 'success' : 'danger');
                                    alertBox.innerText = data.message;
                                    alertBox.style.display = 'block';
                                }} else {{
                                    alert(data.message);
                                }}
                                if(data.status === 'success') setTimeout(() => window.location.reload(), 1500);
                            }});
                        }};
                    }}
                }});
            }});
        }}, 300);
    }});
    </script>
    """
    if '</body>' in html_content:
        return html_content.replace('</body>', js_injection_apps + '</body>')
    return html_content + js_injection_apps

@jobs_bp.route('/admin/applications/cv/<int:app_id>', methods=['GET'])
def download_cv(app_id):
    if session.get('role') != 'Admin': abort(403)
    application = db.session.get(JobApplication, app_id)
    if not application: abort(404)
    applicant = db.session.get(Applicant, application.applicant_id)
    if not applicant or not applicant.cv_filename:
        return "ملف السيرة الذاتية غير موجود", 404
    uploads_dir = os.path.join(current_app.static_folder, 'uploads')
    return send_from_directory(uploads_dir, applicant.cv_filename)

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
        application.status = new_status
        db.session.commit()
        return jsonify({"status": "success", "message": "تم تحديث حالة الطلب بنجاح"})
        
    return jsonify({"status": "error", "message": "لم يتم إرسال حالة جديدة"}), 400

@jobs_bp.route('/admin/applications/onboard/<int:app_id>', methods=['POST'])
def onboard_application(app_id):
    if session.get('role') != 'Admin': 
        return jsonify({"status": "error", "message": "غير مصرح لك"}), 403
        
    application = db.session.get(JobApplication, app_id)
    if not application:
        return jsonify({"status": "error", "message": "الطلب غير موجود"}), 404

    if application.status == 'Onboarded':
         return jsonify({"status": "error", "message": "تم تعيين هذا الموظف مسبقاً!"}), 400

    applicant = db.session.get(Applicant, application.applicant_id)
    job = db.session.get(Job, application.job_id)

    if applicant:
        clean_email = applicant.email.split(' | ')[0] if applicant.email else ""
        base_username = clean_email.split('@')[0] if clean_email else f"user_{applicant.id}"
        
        existing_user = Employee.query.filter_by(username=base_username).first()
        if existing_user:
            base_username = f"{base_username}_{applicant.id}" 
        
        new_employee = Employee(
            name=applicant.full_name,
            username=base_username,
            password="123",            
            role="Employee",           
            dept=job.department if job else "عام", 
            hourly_rate=100.0,         
            photo="",                  
            face_encoding=""           
        )
        db.session.add(new_employee)

        application.status = 'Onboarded'
        db.session.commit()
        return jsonify({"status": "success", "message": "تم تعيين الموظف وإضافته لقائمة الموظفين بنجاح!"})

    return jsonify({"status": "error", "message": "حدث خطأ في بيانات المتقدم"}), 400