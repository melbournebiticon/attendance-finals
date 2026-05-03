from flask import Blueprint, render_template, session
from db import query_db
from routes.utils import role_required

teacher_bp = Blueprint('teacher', __name__)

@teacher_bp.route('/dashboard')
@role_required('teacher')
def dashboard():

    teacher_id = session.get('user_id')

    classes = query_db("""
        SELECT 
            co.id,
            c.code AS course_code,
            c.name AS course_name,
            s.name AS section,
            sy.name AS school_year
        FROM class_offerings co
        JOIN courses c ON co.course_id = c.id
        JOIN sections s ON co.section_id = s.id
        JOIN school_years sy ON co.school_year_id = sy.id
        WHERE co.teacher_id = %s
    """, (teacher_id,))

    return render_template(
        'teacher/dashboard.html',
        classes=classes
    )