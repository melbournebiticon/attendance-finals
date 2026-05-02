from flask import session, redirect

def role_required(role):
    def wrapper(f):
        def decorated(*args, **kwargs):
            if 'role' not in session or session['role'] != role:
                return redirect('/')
            return f(*args, **kwargs)
        decorated.__name__ = f.__name__
        return decorated
    return wrapper