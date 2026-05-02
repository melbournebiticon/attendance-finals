from flask import Blueprint, render_template, request, redirect, session, flash
from werkzeug.security import check_password_hash
from db import query_db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = query_db(
            "SELECT * FROM users WHERE username=%s",
            (username,),
            fetchone=True
        )

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['role'] = user['role']
            return redirect('/dashboard')
        else:
            flash("Invalid login")

    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect('/')