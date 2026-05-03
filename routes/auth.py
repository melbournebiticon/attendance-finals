from flask import Blueprint, render_template, request, redirect, session, flash
from werkzeug.security import check_password_hash
from db import query_db
from werkzeug.security import generate_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET','POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        # =========================
        # USERS ONLY (ALL ROLES)
        # =========================
        user = query_db(
            "SELECT * FROM users WHERE username=%s",
            (username,),
            fetchone=True
        )

        if user and check_password_hash(user['password_hash'], password):

            session['user_id'] = user['id']
            session['role'] = user['role']
            session['must_change_password'] = user.get('must_change_password', False)

            # FORCE PASSWORD CHANGE
            if session['must_change_password']:
                return redirect('/change-password')

            # ROUTE BY ROLE
            if user['role'] == 'admin':
                return redirect('/admin/dashboard')

            if user['role'] == 'teacher':
                return redirect('/teacher/dashboard')

            return redirect('/dashboard')

        flash("Invalid login")

    return render_template('login.html')

@auth_bp.route('/change-password', methods=['GET', 'POST'])
def change_password():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        new_password = request.form['new_password'].strip()
        confirm_password = request.form['confirm_password'].strip()

        if new_password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect('/change-password')

        hashed = generate_password_hash(new_password)

        query_db("""
            UPDATE users
            SET password_hash=%s,
                must_change_password=FALSE
            WHERE id=%s
        """, (hashed, session['user_id']))

        # logout after change
        session.clear()

        flash("Password changed successfully! Please login again.", "success")
        return redirect('/login')

    return render_template('change_password.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully", "success")
    return redirect('/login')