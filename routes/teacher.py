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

    # 🔥 NEW: dashboard stats
    total_classes = query_db("""
        SELECT COUNT(*) as c
        FROM class_offerings
        WHERE teacher_id = %s
    """, (teacher_id,), fetchone=True)['c']

    total_students = query_db("""
        SELECT COUNT(DISTINCT cs.student_id) as c
        FROM class_students cs
        JOIN class_offerings co ON cs.class_offering_id = co.id
        WHERE co.teacher_id = %s
    """, (teacher_id,), fetchone=True)['c']

    return render_template(
        'teacher/dashboard.html',
        classes=classes,
        total_classes=total_classes,
        total_students=total_students
    )

@teacher_bp.route('/classes')
@role_required('teacher')
def classes():

    teacher_id = session.get('user_id')

    data = query_db("""
        SELECT 
            co.id,
            c.code,
            c.name,
            s.name AS section,
            sy.name AS school_year
        FROM class_offerings co
        JOIN courses c ON co.course_id = c.id
        JOIN sections s ON co.section_id = s.id
        JOIN school_years sy ON co.school_year_id = sy.id
        WHERE co.teacher_id = %s
    """, (teacher_id,))

    return render_template('teacher/classes.html', classes=data)

@teacher_bp.route('/class/<int:id>')
@role_required('teacher')
def class_detail(id):

    teacher_id = session.get('user_id')

    # SECURITY: ensure teacher owns this class
    class_info = query_db("""
        SELECT 
            co.id,
            c.code,
            c.name,
            s.name AS section,
            sy.name AS school_year
        FROM class_offerings co
        JOIN courses c ON co.course_id = c.id
        JOIN sections s ON co.section_id = s.id
        JOIN school_years sy ON co.school_year_id = sy.id
        WHERE co.id = %s AND co.teacher_id = %s
    """, (id, teacher_id), fetchone=True)

    if not class_info:
        return "Class not found or unauthorized", 404

    students = query_db("""
        SELECT 
            u.id,
            u.full_name,
            u.username,
            u.email
        FROM class_students cs
        JOIN users u ON cs.student_id = u.id
        WHERE cs.class_offering_id = %s
    """, (id,))

    return render_template(
        'teacher/class_detail.html',
        class_info=class_info,
        students=students
    )