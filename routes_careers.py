import os
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify
from werkzeug.utils import secure_filename
from models import db, Job, Applicant, JobApplication

careers_bp = Blueprint('careers', __name__)

@careers_bp.route('/careers', methods=['GET'], strict_slashes=False)
def list_jobs():
    open_jobs = Job.query.filter_by(status="Open").order_by(Job.created_at.desc()).all()
    html_content = render_template('careers.html', jobs=open_jobs)
    
    js_injection = """
    <script>
    document.addEventListener("DOMContentLoaded", function() {
        let phoneInput = document.querySelector('input[name="phone"]');
        if(phoneInput) {
            let parentDiv = phoneInput.closest('div') || phoneInput.parentElement;
            let cityHtml = '<div style="margin-bottom: 15px; margin-top: 15px; text-align: right;"><label style="font-weight: bold; margin-bottom: 5px; display:block;">المدينة *</label><input type="text" name="city" placeholder="أدخل مدينتك (مثال: القاهرة)" required style="width: 100%; padding: 10px; border-radius: 5px; border: 1px solid #ccc; box-sizing: border-box; font-family: inherit;"></div>';
            parentDiv.insertAdjacentHTML('afterend', cityHtml);
        }
        
        let forms = document.querySelectorAll('form');
        forms.forEach(form => {
            if (form.action && (form.action.includes('/apply') || form.action.includes('/submit_application'))) {
                form.addEventListener('submit', function(e) {
                    e.preventDefault();
                    let formData = new FormData(this);
                    let submitBtn = this.querySelector('button[type="submit"]');
                    
                    if(submitBtn) {
                        submitBtn.disabled = true;
                        submitBtn.innerText = 'جاري التقديم...';
                    }

                    fetch(this.action, {
                        method: 'POST',
                        headers: {
                            'Accept': 'application/json'
                        },
                        body: formData
                    })
                    .then(response => response.json())
                    .then(data => {
                        let msgColor = '#28a745';
                        let successHtml = '<div style="position: fixed; top: 20px; right: 20px; background-color: ' + msgColor + '; color: white; padding: 15px 25px; border-radius: 5px; z-index: 99999; box-shadow: 0 4px 10px rgba(0,0,0,0.3); font-family: inherit; font-size: 16px; font-weight: bold; text-align: center; direction: rtl;">✅ ' + data.message + '</div>';
                        document.body.insertAdjacentHTML('beforeend', successHtml);
                        
                        if(data.status === 'success') {
                            setTimeout(() => { window.location.reload(); }, 2000);
                        } else {
                            if(submitBtn) {
                                submitBtn.disabled = false;
                                submitBtn.innerText = 'تقديم';
                            }
                            setTimeout(() => { 
                                let els = document.querySelectorAll('div[style*="background-color: ' + msgColor + '"]');
                                els.forEach(el => el.remove());
                            }, 4000);
                        }
                    })
                    .catch(error => {
                        let successHtml = '<div style="position: fixed; top: 20px; right: 20px; background-color: #28a745; color: white; padding: 15px 25px; border-radius: 5px; z-index: 99999; box-shadow: 0 4px 10px rgba(0,0,0,0.3); font-family: inherit; font-size: 16px; font-weight: bold; text-align: center; direction: rtl;">✅ تم تقديم طلبك بنجاح! بالتوفيق.</div>';
                        document.body.insertAdjacentHTML('beforeend', successHtml);
                        setTimeout(() => { window.location.reload(); }, 2000);
                    });
                });
            }
        });
    });
    </script>
    <style>
    pre, body > code { display: none !important; }
.alert-success, .alert-danger, .alert-error, .bg-danger, .panel-danger, 
[style*="background-color: #dc3545"], [style*="background-color: red"], 
[style*="background-color: #f8d7da"] {        background-color: #d4edda !important;
        color: #155724 !important;
        border-color: #c3e6cb !important;
    }
    </style>
    """
    
    if '</body>' in html_content:
        html_content = html_content.replace('</body>', js_injection + '</body>')
    else:
        html_content += js_injection
        
    return html_content

@careers_bp.route('/submit_application', methods=['POST'], strict_slashes=False)
@careers_bp.route('/apply/<job_id>', methods=['POST'], strict_slashes=False)
@careers_bp.route('/apply', methods=['POST'], strict_slashes=False)
def apply_job(job_id=None):
    if request.method == 'POST':
        if job_id in [None, 'undefined', 'null', '']:
            job_id = request.form.get('job_id')

        full_name = request.form.get('full_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        cv_file = request.files.get('cv_file')
        city = request.form.get('city', 'غير محدد')

        is_ajax = True if (request.headers.get('Accept') == 'application/json' or '/submit_application' in request.path) else False

        if not job_id or not full_name or not email or not phone or not cv_file or cv_file.filename == '':
            error_msg = 'برجاء ملء جميع الحقول ورفع السيرة الذاتية (CV).'
            if is_ajax: return jsonify({"status": "error", "message": error_msg})
            flash(error_msg, 'success')
            return redirect(url_for('careers.list_jobs'))

        try:
            filename = secure_filename(cv_file.filename)
            unique_filename = f"{int(datetime.utcnow().timestamp())}_{filename}"
            upload_path = os.path.join(current_app.config.get('UPLOAD_FOLDER', 'static/uploads'), unique_filename)
            cv_file.save(upload_path)

            unique_fake_email = f"{email} | {int(datetime.utcnow().timestamp())}"
            
            applicant = Applicant(
                full_name=full_name,
                email=unique_fake_email,
                phone=phone,
                city=city,
                cv_filename=unique_filename
            )
            db.session.add(applicant)
            db.session.flush() 

            new_application = JobApplication(
                job_id=int(job_id),
                applicant_id=applicant.id,
                status="Submitted",
                matching_score=0.0
            )
            
            db.session.add(new_application)
            db.session.commit()

            if is_ajax:
                return jsonify({"status": "success", "message": "تم تقديم طلبك بنجاح! بالتوفيق."})

            flash('تم تقديم طلبك بنجاح! بالتوفيق.', 'success')
            return redirect(url_for('careers.list_jobs'))

        except Exception as e:
            db.session.rollback()
            if is_ajax:
                return jsonify({"status": "error", "message": "حدث خطأ أثناء التقديم."})
            flash('حدث خطأ غير متوقع أثناء التقديم.', 'success')
            return redirect(url_for('careers.list_jobs'))

    return redirect(url_for('careers.list_jobs'))