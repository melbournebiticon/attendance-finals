from flask import Blueprint, render_template
from routes.utils import role_required

teacher_bp = Blueprint('teacher', __name__)

@teacher_bp.route('/dashboard')
@role_required('teacher')
def dashboard():
    return render_template('dashboard.html', role='Teacher')