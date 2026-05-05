from flask import Blueprint, render_template, session, request, flash, redirect
from db import query_db
from routes.utils import role_required
from datetime import date

teacher_bp = Blueprint('teacher', __name__)


# =========================
# HELPER: GET ACTIVE SCHOOL YEAR
# =========================
def get_active_sy():
    return query_db("""
        SELECT id FROM school_years WHERE is_active = TRUE
    """, fetchone=True)


# =========================
# DASHBOARD
# =========================
@teacher_bp.route('/dashboard')
@role_required('teacher')
def dashboard():

    teacher_id = session.get('user_id')
    active_sy = get_active_sy()

    if not active_sy:
        flash("No active school year set!", "danger")
        return redirect('/')

    # CLASSES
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
        AND co.school_year_id = %s
    """, (teacher_id, active_sy['id']))

    # TOTAL CLASSES
    total_classes = query_db("""
        SELECT COUNT(*) as c
        FROM class_offerings
        WHERE teacher_id = %s
        AND school_year_id = %s
    """, (teacher_id, active_sy['id']), fetchone=True)['c']

    # TOTAL STUDENTS
    total_students = query_db("""
        SELECT COUNT(DISTINCT cs.student_id) as c
        FROM class_students cs
        JOIN class_offerings co ON cs.class_offering_id = co.id
        WHERE co.teacher_id = %s
        AND co.school_year_id = %s
    """, (teacher_id, active_sy['id']), fetchone=True)['c']

    # 🔥 ATTENDANCE TODAY
    today = date.today()

    attendance_stats = query_db("""
        SELECT 
            status,
            COUNT(*) as count
        FROM attendance a
        JOIN class_offerings co ON a.class_id = co.id
        WHERE co.teacher_id = %s
        AND co.school_year_id = %s
        AND a.date = %s
        GROUP BY status
    """, (teacher_id, active_sy['id'], today))

    stats = {
        'Present': 0,
        'Late': 0,
        'Absent': 0
    }

    for row in attendance_stats:
        stats[row['status']] = row['count']

    return render_template(
        'teacher/dashboard.html',
        classes=classes,
        total_classes=total_classes,
        total_students=total_students,
        stats=stats
    )


# =========================
# CLASSES
# =========================
@teacher_bp.route('/classes')
@role_required('teacher')
def classes():

    teacher_id = session.get('user_id')
    active_sy = get_active_sy()

    if not active_sy:
        flash("No active school year set!", "danger")
        return redirect('/teacher/dashboard')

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
        AND co.school_year_id = %s
    """, (teacher_id, active_sy['id']))

    return render_template('teacher/classes.html', classes=data)


# =========================
# CLASS DETAIL + ATTENDANCE
# =========================
@teacher_bp.route('/class/<int:id>')
@role_required('teacher')
def class_detail(id):

    teacher_id = session.get('user_id')
    active_sy = get_active_sy()
    selected_date = request.args.get('date')

    if not active_sy:
        flash("No active school year set!", "danger")
        return redirect('/teacher/dashboard')

    # 🔐 SECURE CLASS
    class_info = query_db("""
        SELECT 
            co.id,
            c.code,
            c.name,
            s.name AS section,
            p.name AS program,
            y.name AS year_level,
            sy.name AS school_year,
            u.full_name AS teacher
        FROM class_offerings co
        JOIN courses c ON co.course_id = c.id
        JOIN sections s ON co.section_id = s.id
        JOIN programs p ON s.program_id = p.id
        JOIN year_levels y ON s.year_level_id = y.id
        JOIN school_years sy ON co.school_year_id = sy.id
        JOIN users u ON co.teacher_id = u.id
        WHERE co.id = %s 
        AND co.teacher_id = %s
        AND co.school_year_id = %s
    """, (id, teacher_id, active_sy['id']), fetchone=True)

    if not class_info:
        flash("Class not found or unauthorized.", "danger")
        return redirect('/teacher/dashboard')

    # STUDENTS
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

    # 🔥 LOAD ATTENDANCE (PER DATE)
    attendance_map = {}
    if selected_date:
        attendance = query_db("""
            SELECT student_id, status
            FROM attendance
            WHERE class_id=%s AND date=%s
        """, (id, selected_date))

        attendance_map = {
            a['student_id']: a['status'] for a in attendance
        }

    # 🔥 ATTENDANCE PERCENTAGE
    student_stats = {}

    records = query_db("""
        SELECT student_id, status
        FROM attendance
        WHERE class_id = %s
    """, (id,))

    for r in records:
        sid = r['student_id']

        if sid not in student_stats:
            student_stats[sid] = {'total': 0, 'present': 0}

        student_stats[sid]['total'] += 1

        if r['status'] in ['Present', 'Late']:
            student_stats[sid]['present'] += 1

    for sid in student_stats:
        total = student_stats[sid]['total']
        present = student_stats[sid]['present']
        percent = (present / total * 100) if total > 0 else 0
        student_stats[sid]['percent'] = round(percent, 1)

    return render_template(
        'teacher/class_detail.html',
        class_info=class_info,
        students=students,
        attendance_map=attendance_map,
        selected_date=selected_date,
        student_stats=student_stats
    )


# =========================
# SAVE ATTENDANCE
# =========================
@teacher_bp.route('/attendance/save', methods=['POST'])
@role_required('teacher')
def save_attendance():

    class_id = request.form['class_id']
    attendance_date = request.form['date']

    students = query_db("""
        SELECT student_id
        FROM class_students
        WHERE class_offering_id=%s
    """, (class_id,))

    for s in students:
        student_id = s['student_id']

        # 🔥 AUTO ABSENT IF NOT SELECTED
        status = request.form.get(f'status_{student_id}') or 'Absent'

        query_db("""
            INSERT INTO attendance (student_id, class_id, date, status)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE status=%s
        """, (student_id, class_id, attendance_date, status, status))

    flash("Attendance saved!", "success")

    return redirect(f'/teacher/class/{class_id}?date={attendance_date}')