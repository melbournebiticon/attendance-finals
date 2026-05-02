from flask import Blueprint, render_template, request, redirect, flash, session
from routes.utils import role_required
from db import query_db
from functools import wraps

admin_bp = Blueprint('admin', __name__)

# =========================
# LOGIN PROTECTION
# =========================
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please login first", "danger")
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated


# =========================
# NO CACHE (PREVENT BACK BUTTON BYPASS)
# =========================
def no_cache(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# =========================
# DASHBOARD
# =========================
@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():

    programs_count = query_db("SELECT COUNT(*) as c FROM programs", fetchone=True)['c']
    sections_count = query_db("SELECT COUNT(*) as c FROM sections", fetchone=True)['c']
    students_count = query_db("SELECT COUNT(*) as c FROM students", fetchone=True)['c']
    teachers_count = query_db("SELECT COUNT(*) as c FROM teachers", fetchone=True)['c']

    response = render_template(
        'admin/dashboard.html',
        programs_count=programs_count,
        sections_count=sections_count,
        students_count=students_count,
        teachers_count=teachers_count
    )

    return no_cache(response)


# =========================
# PROGRAM LIST
# =========================
@admin_bp.route('/programs')
@login_required
@role_required('admin')
def program_list():
    data = query_db("SELECT * FROM programs ORDER BY id DESC")
    return render_template('admin/programs.html', programs=data)


# =========================
# CREATE PROGRAM (WITH DUP CHECK)
# =========================
@admin_bp.route('/program/create', methods=['POST'])
@login_required
@role_required('admin')
def program_create():

    code = request.form['code'].strip().upper()
    name = request.form['name'].strip()

    # DUPLICATE CHECK (code OR name)
    existing = query_db(
        "SELECT id FROM programs WHERE code = %s OR name = %s",
        (code, name),
        fetchone=True
    )

    if existing:
        flash("Program code or name already exists!", "danger")
        return redirect('/admin/programs')

    query_db(
        "INSERT INTO programs (code, name) VALUES (%s, %s)",
        (code, name)
    )

    flash("Program created successfully!", "success")
    return redirect('/admin/programs')


# =========================
# UPDATE PROGRAM (WITH DUP CHECK)
# =========================
@admin_bp.route('/program/update', methods=['POST'])
@login_required
@role_required('admin')
def program_update():

    program_id = request.form['id']
    code = request.form['code'].strip().upper()
    name = request.form['name'].strip()

    # DUPLICATE CHECK (exclude current record)
    existing = query_db(
        "SELECT id FROM programs WHERE (code = %s OR name = %s) AND id != %s",
        (code, name, program_id),
        fetchone=True
    )

    if existing:
        flash("Program code or name already exists!", "danger")
        return redirect('/admin/programs')

    query_db(
        "UPDATE programs SET code=%s, name=%s WHERE id=%s",
        (code, name, program_id)
    )

    flash("Program updated successfully!", "success")
    return redirect('/admin/programs')

# =========================
# DELETE PROGRAM
# =========================
@admin_bp.route('/program/delete/<int:id>')
@login_required
@role_required('admin')
def program_delete(id):
    query_db("DELETE FROM programs WHERE id=%s", (id,))
    flash("Program deleted!", "warning")
    return redirect('/admin/programs')


# =========================
# SECTIONS LIST
# =========================
@admin_bp.route('/sections')
@login_required
@role_required('admin')
def sections():

    data = query_db("""
        SELECT 
            sections.id,
            sections.name,
            programs.code AS program,
            year_levels.name AS year_level
        FROM sections
        JOIN programs ON sections.program_id = programs.id
        JOIN year_levels ON sections.year_level_id = year_levels.id
        ORDER BY sections.id DESC
    """)

    programs = query_db("SELECT * FROM programs")
    year_levels = query_db("SELECT * FROM year_levels")

    return render_template(
        'admin/sections.html',
        sections=data,
        programs=programs,
        year_levels=year_levels
    )


# =========================
# CREATE SECTION (WITH DUP CHECK)
# =========================
@admin_bp.route('/section/create', methods=['POST'])
@login_required
@role_required('admin')
def section_create():

    program_id = request.form['program_id']
    year_level_id = request.form['year_level_id']
    name = request.form['name'].strip().upper()

    existing = query_db("""
        SELECT id FROM sections 
        WHERE program_id=%s AND year_level_id=%s AND name=%s
    """, (program_id, year_level_id, name), fetchone=True)

    if existing:
        flash("Section already exists!", "danger")
        return redirect('/admin/sections')

    query_db("""
        INSERT INTO sections (program_id, year_level_id, name)
        VALUES (%s, %s, %s)
    """, (program_id, year_level_id, name))

    flash("Section created successfully!", "success")
    return redirect('/admin/sections')


# =========================
# UPDATE SECTION
# =========================
@admin_bp.route('/section/update', methods=['POST'])
@login_required
@role_required('admin')
def section_update():

    section_id = request.form['id']
    program_id = request.form['program_id']
    year_level_id = request.form['year_level_id']
    name = request.form['name'].strip().upper()

    # DUPLICATE CHECK (exclude current section)
    existing = query_db("""
        SELECT id FROM sections 
        WHERE program_id=%s 
        AND year_level_id=%s 
        AND name=%s
        AND id != %s
    """, (program_id, year_level_id, name, section_id), fetchone=True)

    if existing:
        flash("Section already exists!", "danger")
        return redirect('/admin/sections')

    query_db("""
        UPDATE sections
        SET program_id=%s, year_level_id=%s, name=%s
        WHERE id=%s
    """, (program_id, year_level_id, name, section_id))

    flash("Section updated!", "success")
    return redirect('/admin/sections')


# =========================
# DELETE SECTION
# =========================
@admin_bp.route('/section/delete/<int:id>')
@login_required
@role_required('admin')
def section_delete(id):

    query_db("DELETE FROM sections WHERE id=%s", (id,))
    flash("Section deleted!", "warning")
    return redirect('/admin/sections')

# =========================
# COURSE LIST
# =========================
@admin_bp.route('/courses')
@login_required
@role_required('admin')
def courses():

    data = query_db("""
        SELECT 
            c.id,
            c.code,
            c.name,
            p.code AS program,
            y.name AS year_level,
            c.program_id,
            c.year_level_id
        FROM courses c
        JOIN programs p ON c.program_id = p.id
        JOIN year_levels y ON c.year_level_id = y.id
        ORDER BY c.id DESC
    """)

    programs = query_db("SELECT * FROM programs")
    year_levels = query_db("SELECT * FROM year_levels")  # ✅ ADD THIS

    return render_template(
        'admin/courses.html',
        courses=data,
        programs=programs,
        year_levels=year_levels  # ✅ ADD THIS
    )


# =========================
# CREATE COURSE
# =========================
@admin_bp.route('/course/create', methods=['POST'])
@login_required
@role_required('admin')
def course_create():

    code = request.form['course_code'].strip().upper()
    name = request.form['course_name'].strip()
    program_id = request.form['program_id']
    year_level_id = request.form['year_level_id']

    # DUPLICATE CHECK (correct)
    existing = query_db("""
        SELECT id FROM courses 
        WHERE (code = %s OR name = %s)
        AND program_id = %s 
        AND year_level_id = %s
    """, (code, name, program_id, year_level_id), fetchone=True)

    if existing:
        flash("Course already exists in this program & year level!", "danger")
        return redirect('/admin/courses')

    # FIX: include year_level_id
    query_db("""
        INSERT INTO courses (code, name, program_id, year_level_id)
        VALUES (%s, %s, %s, %s)
    """, (code, name, program_id, year_level_id))

    flash("Course created successfully!", "success")
    return redirect('/admin/courses')
# =========================
# UPDATE COURSE
# =========================
@admin_bp.route('/course/update', methods=['POST'])
@login_required
@role_required('admin')
def course_update():

    course_id = request.form['id']
    code = request.form['course_code'].strip().upper()
    name = request.form['course_name'].strip()
    program_id = request.form['program_id']
    year_level_id = request.form['year_level_id']

    # DUPLICATE CHECK
    existing = query_db("""
        SELECT id FROM courses 
        WHERE (code = %s OR name = %s)
        AND program_id = %s
        AND year_level_id = %s
        AND id != %s
    """, (code, name, program_id, year_level_id, course_id), fetchone=True)

    if existing:
        flash("Course already exists in this program & year level!", "danger")
        return redirect('/admin/courses')

    # FIX: include year_level_id
    query_db("""
        UPDATE courses
        SET code=%s,
            name=%s,
            program_id=%s,
            year_level_id=%s
        WHERE id=%s
    """, (code, name, program_id, year_level_id, course_id))

    flash("Course updated successfully!", "success")
    return redirect('/admin/courses')

# =========================
# DELETE COURSE
# =========================
@admin_bp.route('/course/delete/<int:id>')
@login_required
@role_required('admin')
def course_delete(id):

    query_db("DELETE FROM courses WHERE id=%s", (id,))
    flash("Course deleted!", "warning")
    return redirect('/admin/courses')

# =========================
# CLASS OFFERINGS
# =========================
@admin_bp.route('/class-offerings')
@login_required
@role_required('admin')
def class_offerings():

    data = query_db("""
        SELECT 
            co.id,
            c.code AS course,
            c.name AS course_name,
            s.name AS section,
            p.code AS program,
            t.full_name AS teacher
        FROM class_offerings co
        JOIN courses c ON co.course_id = c.id
        JOIN sections s ON co.section_id = s.id
        JOIN programs p ON s.program_id = p.id
        JOIN teachers t ON co.teacher_id = t.id
        ORDER BY co.id DESC
    """)

    courses = query_db("SELECT * FROM courses")
    sections = query_db("""
SELECT 
    s.id,
    s.name,
    s.program_id,
    y.name AS year_level,
    p.code AS program
FROM sections s
JOIN programs p ON s.program_id = p.id
JOIN year_levels y ON s.year_level_id = y.id
""")
    teachers = query_db("SELECT * FROM teachers")

    return render_template(
        'admin/class_offerings.html',
        offerings=data,
        courses=courses,
        sections=sections,
        teachers=teachers
    )


# =========================
# CREATE CLASS OFFERING
# =========================
@admin_bp.route('/class-offering/create', methods=['POST'])
@login_required
@role_required('admin')
def class_offering_create():

    section_id = request.form['section_id']
    course_id = request.form['course_id']
    teacher_id = request.form['teacher_id']

    existing = query_db("""
        SELECT id FROM class_offerings
        WHERE section_id=%s AND course_id=%s AND teacher_id=%s
    """, (section_id, course_id, teacher_id), fetchone=True)

    if existing:
        flash("Class offering already exists!", "danger")
        return redirect('/admin/class-offerings')

    query_db("""
        INSERT INTO class_offerings (section_id, course_id, teacher_id)
        VALUES (%s, %s, %s)
    """, (section_id, course_id, teacher_id))

    flash("Class offering created!", "success")
    return redirect('/admin/class-offerings')


# =========================
# UPDATE CLASS OFFERING
# =========================
@admin_bp.route('/class-offering/update', methods=['POST'])
@login_required
@role_required('admin')
def class_offering_update():

    offering_id = request.form['id']
    section_id = request.form['section_id']
    course_id = request.form['course_id']
    teacher_id = request.form['teacher_id']

    existing = query_db("""
        SELECT id FROM class_offerings
        WHERE section_id=%s AND course_id=%s AND teacher_id=%s
        AND id != %s
    """, (section_id, course_id, teacher_id, offering_id), fetchone=True)

    if existing:
        flash("Class offering already exists!", "danger")
        return redirect('/admin/class-offerings')

    query_db("""
        UPDATE class_offerings
        SET section_id=%s,
            course_id=%s,
            teacher_id=%s
        WHERE id=%s
    """, (section_id, course_id, teacher_id, offering_id))

    flash("Class offering updated!", "success")
    return redirect('/admin/class-offerings')


# =========================
# DELETE CLASS OFFERING
# =========================
@admin_bp.route('/class-offering/delete/<int:id>')
@login_required
@role_required('admin')
def class_offering_delete(id):

    query_db("DELETE FROM class_offerings WHERE id=%s", (id,))
    flash("Class offering deleted!", "warning")
    return redirect('/admin/class-offerings')


@admin_bp.route('/get-courses/<int:section_id>')
def get_courses_by_section(section_id):

    section = query_db("""
        SELECT program_id, year_level_id
        FROM sections
        WHERE id=%s
    """, (section_id,), fetchone=True)

    if not section:
        return {"courses": []}

    courses = query_db("""
        SELECT id, code, name
        FROM courses
        WHERE program_id=%s
        AND year_level_id=%s
        ORDER BY code ASC
    """, (section['program_id'], section['year_level_id']))

    return {"courses": courses}

# =========================
# LOGOUT
# =========================
@admin_bp.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect('/login')