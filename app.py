from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import smtplib
from email.mime.text import MIMEText

app = Flask(__name__)
app.secret_key = "admission_secret_key"

# MySQL configuration
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://devuser:Dev%401235@localhost:3306/student_admission_db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# -----------------------------
# Database Model
# -----------------------------
class AdmissionApplication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    dob = db.Column(db.String(20), nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    course = db.Column(db.String(100), nullable=False)
    qualification = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default="Pending")
    applied_on = db.Column(db.DateTime, default=datetime.utcnow)


# -----------------------------
# Helper functions
# -----------------------------
def send_email_notification(to_email, student_name, status):
    """
    Basic email function.
    This will only work if you put your own sender email and app password.
    If not configured, it will simply print message in terminal.
    """
    sender_email = "nivashini392@gmail.com"          
    sender_password = "cskltguaorojuiji"          

    subject = "Admission Application Status"
    body = f"""
Hello {student_name},

Your admission application status is now: {status}

Thank you,
Admissions Team
"""

    try:
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = to_email

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, to_email, msg.as_string())
        server.quit()

        print("Email sent successfully.")
    except Exception as e:
        print("Email not sent. Reason:", e)
        print(f"[DEMO EMAIL] To: {to_email} | Student: {student_name} | Status: {status}")




# -----------------------------
# Student routes
# -----------------------------
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form["full_name"]
        email = request.form["email"]
        phone = request.form["phone"]
        dob = request.form["dob"]
        gender = request.form["gender"]
        address = request.form["address"]
        course = request.form["course"]
        qualification = request.form["qualification"]

        new_application = AdmissionApplication(
            full_name=full_name,
            email=email,
            phone=phone,
            dob=dob,
            gender=gender,
            address=address,
            course=course,
            qualification=qualification
        )

        db.session.add(new_application)
        db.session.commit()

        flash("Application submitted successfully! Your application is pending admin approval.", "success")
        return redirect(url_for("register"))

    return render_template("register.html")


# -----------------------------
# Admin Authentication
# -----------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    # If admin already logged in, redirect to dashboard
    if session.get("admin_logged_in"):
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["admin_logged_in"] = True
            flash("Admin login successful.", "success")
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Invalid admin credentials.", "danger")

    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


# -----------------------------
# Admin Panel
# -----------------------------
@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin_logged_in"):
        flash("Please login as admin first.", "danger")
        return redirect(url_for("admin_login"))

    applications = AdmissionApplication.query.order_by(AdmissionApplication.id.desc()).all()
    return render_template("admin_dashboard.html", applications=applications)


@app.route("/admin/application/<int:app_id>")
def application_detail(app_id):
    if not session.get("admin_logged_in"):
        flash("Please login as admin first.", "danger")
        return redirect(url_for("admin_login"))

    application = AdmissionApplication.query.get_or_404(app_id)
    return render_template("application_detail.html", application=application)


@app.route("/admin/update_status/<int:app_id>/<string:new_status>")
def update_status(app_id, new_status):
    if not session.get("admin_logged_in"):
        flash("Please login as admin first.", "danger")
        return redirect(url_for("admin_login"))

    application = AdmissionApplication.query.get_or_404(app_id)

    if new_status not in ["Approved", "Rejected", "Pending"]:
        flash("Invalid status.", "danger")
        return redirect(url_for("admin_dashboard"))

    application.status = new_status
    db.session.commit()

    # Send notifications
    send_email_notification(application.email, application.full_name, new_status)
    

    flash(f"Application status updated to {new_status}. Notification triggered.", "success")
    return redirect(url_for("admin_dashboard"))


# -----------------------------
# Run app
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)