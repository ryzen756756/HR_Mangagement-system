import os
from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, jsonify
from werkzeug.utils import secure_filename
from models import db, Job, Applicant, JobApplication

careers_bp = Blueprint('careers', __name__)

# -------------------------------------------------------------
# 1. راوت عرض كل الوظائف المتاحة (مع حقن خانة المدينة من الباك إيند)
# -------------------------------------------------------------
@careers_bp.route('/careers', methods=['GET'], strict_slashes=False)
def list_jobs():
    open_jobs = Job.query.filter_by(status="Open").order_by(Job.created_at.desc()).all()
    html_content = render_template('careers.html', jobs=open_jobs)
    
    # 🚀 خدعة الباك إيند: حقن كود JS يرسم خانة المدينة تحت التليفون بدون لمس الـ HTML
    js_injection = """
    <script>
    document.addEventListener("DOMContentLoaded", function() {
        // ندور على الخانة بتاعة رقم التليفون
        let phoneInput = document.querySelector('input[name="phone"]');
        if(phoneInput) {
            // نجيب الحاوية (الـ div) اللي فيها التليفون
            let parentDiv = phoneInput.closest('div') || phoneInput.parentElement;
            
            // نرسم الخانة الجديدة بتاعة المدينة
            let cityHtml = '<div style="margin-bottom: 15px; margin-top: 15px; text-align: right;"><label style="font-weight: bold; margin-bottom: 5px; display:block;">المدينة *</label><input type="text" name="city" placeholder="أدخل مدينتك (مثال: القاهرة)" required style="width: 100%; padding: 10px; border-radius: 5px; border: 1px solid #ccc; box-sizing: border-box; font-family: inherit;"></div>';
            
           // نحطها تحت التليفون مباشرة
        parentDiv.insertAdjacentHTML('afterend', cityHtml);
    }
    
    // التعديل الرابع: تحويل رسالة "تم تقديم طلبك بنجاح" للون الأخضر
    setInterval(() => {
        document.querySelectorAll('.alert, div, p, span').forEach(el => {
            if(el.textContent.includes('تم تقديم طلبك بنجاح') || el.textContent.includes('بالتوفيق')) {
                let alertBox = el.closest('.alert') || el.closest('div[style*="color"]') || el;
                alertBox.style.backgroundColor = '#d4edda';
                alertBox.style.color = '#155724';
                alertBox.style.borderColor = '#c3e6cb';
                alertBox.style.padding = '10px';
                alertBox.style.borderRadius = '5px';
            }
        });
    }, 500);
});
</script>
    """
    
    # دمج الكود مع الصفحة قبل ما تتبعت لليوزر
    if '</body>' in html_content:
        html_content = html_content.replace('</body>', js_injection + '</body>')
    else:
        html_content += js_injection
        
    return html_content


# -------------------------------------------------------------
# 2. راوت استقبال طلب التقديم 
# -------------------------------------------------------------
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
            flash(error_msg, 'danger')
            return redirect(url_for('careers.list_jobs'))

        try:
            filename = secure_filename(cv_file.filename)
            unique_filename = f"{int(datetime.utcnow().timestamp())}_{filename}"
            upload_path = os.path.join(current_app.config.get('UPLOAD_FOLDER', 'static/uploads'), unique_filename)
            cv_file.save(upload_path)

            # 🚀 إضافة الـ Timestamp للإيميل لتوليد متقدم جديد كلياً وتجاوز مشكلة التكرار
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
                return jsonify({"status": "success", "message": "تم تقديم طلبك بنجاح!"})

            flash('تم تقديم طلبك بنجاح! بالتوفيق.', 'success')
            return redirect(url_for('careers.list_jobs'))

        except Exception as e:
            db.session.rollback()
            print(f"Error during job application: {e}")
            if is_ajax:
                return jsonify({"status": "error", "message": "حدث خطأ أثناء التقديم."})
            flash('حدث خطأ غير متوقع أثناء التقديم.', 'danger')
            return redirect(url_for('careers.list_jobs'))

    return redirect(url_for('careers.list_jobs'))