from flask import Flask, session, redirect
from config import Config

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


if __name__ == "__main__":
    app.run(debug=True)