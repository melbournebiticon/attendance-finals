from flask import Flask, session, redirect
from config import Config
from db import query_db

app = Flask(__name__)
app.config.from_object(Config)

# Blueprints
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.teacher import teacher_bp
from routes.student import student_bp

app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp, url_prefix='/admin')
app.register_blueprint(teacher_bp, url_prefix='/teacher')
app.register_blueprint(student_bp, url_prefix='/student')


@app.route('/dashboard')
def dashboard():
    if 'role' not in session:
        return redirect('/')
    
    role = session['role']

    if role == 'admin':
        return redirect('/admin/dashboard')
    elif role == 'teacher':
        return redirect('/teacher/dashboard')
    else:
        return redirect('/student/dashboard')
    

@app.context_processor
def inject_teacher_classes():
    if session.get('role') == 'teacher':
        teacher_id = session.get('user_id')

        classes = query_db("""
            SELECT 
                co.id,
                c.code,
                s.name AS section,
                p.code AS program,
                y.name AS year_level
            FROM class_offerings co
            JOIN courses c ON co.course_id = c.id
            JOIN sections s ON co.section_id = s.id
            JOIN programs p ON s.program_id = p.id
            JOIN year_levels y ON s.year_level_id = y.id
            JOIN school_years sy ON co.school_year_id = sy.id
            WHERE co.teacher_id = %s
            AND sy.is_active = TRUE   -- 🔥 IMPORTANT
        """, (teacher_id,))

        return dict(sidebar_classes=classes)

    return dict(sidebar_classes=[])


if __name__ == "__main__":
    app.run(debug=True)