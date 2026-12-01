# Step 1: Import necessary libraries and modules
from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

# Step 2: Import forms and models
from forms import RegisterForm, LoginForm, ProfileForm
from models import db, User

import os

# Step 3: Initialize Flask app with instance-relative config
app = Flask(__name__, instance_relative_config=True)

# Step 4: Configuration settings for secret key, database URI and uploads
app.config['SECRET_KEY'] = 'my-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads')   # /static/uploads
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024                         # 2 MB limit
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Allowed file extensions and the MIME type each one must have
ALLOWED_TYPES = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png'}

# Step 5: Initialize database, CSRF protection and login manager
db.init_app(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'  # redirect to login if unauthorized

# Step 6: User loader function required by Flask-Login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Step 7: Helper function to validate an uploaded image
# Returns a secure filename if the extension and MIME type are valid, otherwise None
def validate_image(file):
    safe_name = secure_filename(file.filename)        # secure filename
    if '.' not in safe_name:
        return None
    extension = safe_name.rsplit('.', 1)[1].lower()   # file extension check
    if extension not in ALLOWED_TYPES:
        return None
    if file.mimetype != ALLOWED_TYPES[extension]:     # MIME type check
        return None
    return safe_name

# Step 8: Define app routes

# Home route
@app.route('/')
def home():
    return render_template('home.html')

# Register new user
@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Email already registered.")
            return redirect(url_for('register'))
        hashed_pw = generate_password_hash(form.password.data)
        user = User(email=email, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash("Registration successful!")
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

# Login existing user
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password.")
    return render_template('login.html', form=form)

# Logout user
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('home'))

# Dashboard: shows the display name and profile picture
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', user=current_user)

# Profile: update display name and upload a profile picture
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    user = User.query.get(current_user.id)   # users can only update their own profile
    form = ProfileForm(display_name=user.display_name)
    if form.validate_on_submit():
        file = form.picture.data
        if file:
            safe_name = validate_image(file)
            if safe_name is None:
                flash("Invalid file. Only .jpg, .jpeg, and .png images are allowed.")
                return render_template('profile.html', form=form, user=user)
            new_filename = f"user_{user.id}_{safe_name}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], new_filename))
            old_filename = user.image_filename
            if old_filename and old_filename != new_filename:
                old_path = os.path.join(app.config['UPLOAD_FOLDER'], old_filename)
                if os.path.exists(old_path):
                    os.remove(old_path)
            user.image_filename = new_filename
        user.display_name = form.display_name.data.strip()
        db.session.commit()
        flash("Profile updated successfully.")
        return redirect(url_for('dashboard'))
    return render_template('profile.html', form=form, user=user)

# Show a message when an uploaded file is too large
@app.errorhandler(413)
def file_too_large(e):
    return "File too large. The maximum size is 2 MB.", 413

# Step 9: Run the application and create the database if not yet created
if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=True)
