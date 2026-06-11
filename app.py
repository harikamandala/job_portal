from flask import Flask
from flask_login import LoginManager

from config import Config
from models import db
from models import User
from flask import render_template
from flask import request
from flask import redirect
from flask import url_for
from flask import flash

from flask_login import login_user
from flask_login import logout_user
from flask_login import login_required
from flask_login import current_user

from models import User
from models import Job
import os

from werkzeug.utils import secure_filename

from models import Application
from models import Job
from models import User
from models import Job
from models import Application

app = Flask(__name__)

app.config.from_object(Config)
os.makedirs(
    app.config["UPLOAD_FOLDER"],
    exist_ok=True
)

db.init_app(app)

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


@app.route("/")
def home():
    return render_template(
        "home.html"
    )
    
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]

        email = request.form["email"]

        password = request.form["password"]

        role = request.form["role"]

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            flash("Email already registered")

            return redirect(
                url_for("register")
            )

        user = User(
            name=name,
            email=email,
            role=role
        )

        user.set_password(password)

        db.session.add(user)

        db.session.commit()

        flash("Registration Successful")

        return redirect(
            url_for("login")
        )

    return render_template(
        "register.html"
    )
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]

        password = request.form["password"]

        user = User.query.filter_by(
            email=email
        ).first()

        if user and user.check_password(password):

            login_user(user)

            flash("Login Successful")

            return redirect(
                url_for("dashboard")
            )

        flash("Invalid Credentials")

    return render_template(
        "login.html"
    )

@app.route("/logout")
@login_required
def logout():

    logout_user()

    flash("Logged Out")

    return redirect(
        url_for("login")
    )

@app.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "admin":
        return redirect(
            url_for("admin_dashboard")
        )

    elif current_user.role == "employer":
        return render_template(
            "employer_dashboard.html"
        )

    return render_template(
        "jobseeker_dashboard.html"
    )

@app.route("/post-job", methods=["GET", "POST"])
@login_required
def post_job():

    if current_user.role != "employer":
        flash("Only employers can post jobs")
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        salary = request.form["salary"]
        location = request.form["location"]
        company = request.form["company"]
        category = request.form["category"]

        job = Job(
            title=title,
            description=description,
            salary=salary,
            location=location,
            company=company,
            category=category,
            employer_id=current_user.id
        )

        db.session.add(job)
        db.session.commit()

        flash("Job Posted Successfully")

        return redirect(
            url_for("my_jobs")
        )

    return render_template(
        "post_job.html"
    )

@app.route("/my-jobs")
@login_required
def my_jobs():

    jobs = Job.query.filter_by(
        employer_id=current_user.id
    ).all()

    return render_template(
        "my_jobs.html",
        jobs=jobs
    )

@app.route("/edit-job/<int:id>",
methods=["GET", "POST"])
@login_required
def edit_job(id):

    job = Job.query.get_or_404(id)

    if job.employer_id != current_user.id:
        flash("Unauthorized")
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        job.title = request.form["title"]

        job.description = request.form["description"]

        job.salary = request.form["salary"]

        job.location = request.form["location"]

        job.company = request.form["company"]

        job.category = request.form["category"]

        db.session.commit()

        flash("Job Updated")

        return redirect(
            url_for("my_jobs")
        )

    return render_template(
        "edit_job.html",
        job=job
    )

@app.route("/delete-job/<int:id>")
@login_required
def delete_job(id):

    job = Job.query.get_or_404(id)

    if job.employer_id != current_user.id:
        flash("Unauthorized")
        return redirect(url_for("dashboard"))

    db.session.delete(job)

    db.session.commit()

    flash("Job Deleted")

    return redirect(
        url_for("my_jobs")
    )

@app.route("/jobs")
def jobs():

    jobs = Job.query.all()

    return render_template(
        "jobs.html",
        jobs=jobs
    )

@app.route("/search")
def search():

    keyword = request.args.get("keyword")

    jobs = Job.query.filter(
        Job.title.contains(keyword)
    ).all()

    return render_template(
        "jobs.html",
        jobs=jobs
    )
@app.route("/job/<int:id>")
def job_details(id):

    job = Job.query.get_or_404(id)

    return render_template(
        "job_details.html",
        job=job
    )

@app.route("/apply/<int:id>", methods=["GET", "POST"])
@login_required
def apply_job(id):

    if current_user.role != "jobseeker":
        flash("Only Job Seekers can apply")
        return redirect(url_for("dashboard"))

    job = Job.query.get_or_404(id)

    if request.method == "POST":

        existing = Application.query.filter_by(
            user_id=current_user.id,
            job_id=job.id
        ).first()

        if existing:
            flash("Already Applied")
            return redirect(url_for("jobs"))

        resume = request.files.get("resume")

        if not resume:
            flash("Please upload a resume")
            return redirect(request.url)

        filename = secure_filename(resume.filename)

        if filename == "":
            flash("Please select a file")
            return redirect(request.url)

        if not filename.lower().endswith(".pdf"):
            flash("Only PDF files allowed")
            return redirect(request.url)

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            filename
        )

        resume.save(filepath)

        application = Application(
            user_id=current_user.id,
            job_id=job.id,
            resume=filename
        )

        db.session.add(application)
        db.session.commit()

        flash("Application Submitted Successfully")

        return redirect(url_for("my_applications"))

    return render_template(
        "apply_job.html",
        job=job
    )

@app.route("/my-applications")
@login_required
def my_applications():

    applications = Application.query.filter_by(
        user_id=current_user.id
    ).all()

    return render_template(
        "my_applications.html",
        applications=applications
    )


@app.route("/admin")
@login_required
def admin_dashboard():

    if current_user.role != "admin":

        flash("Access Denied")

        return redirect(
            url_for("dashboard")
        )

    total_users = User.query.count()

    total_jobs = Job.query.count()

    total_applications = \
        Application.query.count()

    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_jobs=total_jobs,
        total_applications=total_applications
    )

@app.route("/admin/users")
@login_required
def all_users():

    if current_user.role != "admin":

        flash("Access Denied")

        return redirect(
            url_for("dashboard")
        )

    users = User.query.all()

    return render_template(
        "all_users.html",
        users=users
    )

@app.route("/delete-user/<int:id>")
@login_required
def delete_user(id):

    if current_user.role != "admin":

        flash("Access Denied")

        return redirect(
            url_for("dashboard")
        )

    user = User.query.get_or_404(id)

    db.session.delete(user)

    db.session.commit()

    flash("User Deleted")

    return redirect(
        url_for("all_users")
    )

@app.route("/admin/jobs")
@login_required
def all_jobs():

    if current_user.role != "admin":

        flash("Access Denied")

        return redirect(
            url_for("dashboard")
        )

    jobs = Job.query.all()

    return render_template(
        "all_jobs.html",
        jobs=jobs
    )

@app.route("/admin/delete-job/<int:id>")
@login_required
def admin_delete_job(id):

    if current_user.role != "admin":

        flash("Access Denied")

        return redirect(
            url_for("dashboard")
        )

    job = Job.query.get_or_404(id)

    db.session.delete(job)

    db.session.commit()

    flash("Job Deleted")

    return redirect(
        url_for("all_jobs")
    )

@app.route("/admin/applications")
@login_required
def all_applications():

    if current_user.role != "admin":

        flash("Access Denied")

        return redirect(
            url_for("dashboard")
        )

    applications = Application.query.all()

    return render_template(
        "all_applications.html",
        applications=applications
    )
@app.errorhandler(404)
def not_found(error):

    return render_template(
        "404.html"
    ),404
@app.errorhandler(403)
def forbidden(error):

    return render_template(
        "403.html"
    ),403
if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)