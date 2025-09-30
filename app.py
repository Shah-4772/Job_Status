from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)

# SQLite Database config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///jobs.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

from datetime import datetime

def calculate_days(start, end):
    try:
        if start and end:
            d1 = datetime.strptime(start, "%Y-%m-%d")
            d2 = datetime.strptime(end, "%Y-%m-%d")
            return (d2 - d1).days
    except Exception:
        return None
    return None


# ----------------------
# Database Models
# ----------------------
class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    area = db.Column(db.String(50))
    job_type = db.Column(db.String(50))
    description = db.Column(db.String(200))
    planned_start = db.Column(db.String(20))
    planned_end = db.Column(db.String(20))
    actual_start = db.Column(db.String(20))
    actual_end = db.Column(db.String(20))
    crm = db.Column(db.String(50))
    log_text = db.Column(db.String(200))
    priority = db.Column(db.String(20))
    status = db.Column(db.String(20))
    planned_days = db.Column(db.Integer)   # NEW
    actual_days = db.Column(db.Integer)    # NEW

    logs = db.relationship("Log", backref="job", cascade="all, delete-orphan")



class Log(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('job.id'))
    log_date = db.Column(db.String(20))
    work_done = db.Column(db.String(200))
    manpower = db.Column(db.Integer)
    remarks = db.Column(db.String(200))


# ----------------------
# Routes
# ----------------------
# Date format


# Example for saving job



@app.template_filter('date_display')
def date_display(value):
    if not value:
        return ""
    try:
        # If already a date object
        return value.strftime("%d/%m/%Y")
    except AttributeError:
        # If it's a string from DB
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y")


# Show only active jobs
@app.route('/')
def index():
    jobs = Job.query.filter(Job.status != "Completed") \
                    .order_by(
                        db.case(
                            (Job.priority == 'High', 1),
                            (Job.priority == 'Medium', 2),
                            (Job.priority == 'Low', 3),
                        )
                    ).all()
    return render_template('index.html', jobs=jobs)

# Show completed jobs separately
@app.route('/past_jobs')
def past_jobs():
    jobs = Job.query.filter_by(status="Completed").all()
    return render_template('past_jobs.html', jobs=jobs)



@app.route('/add', methods=['POST'])
def add_job():
    planned_days = calculate_days(request.form.get('planned_start'), request.form.get('planned_end'))
    actual_days = calculate_days(request.form.get('actual_start'), request.form.get('actual_end'))

    job = Job(
        area=request.form['area'],
        job_type=request.form['job_type'],
        description=request.form['description'],
        planned_start=request.form.get('planned_start'),
        planned_end=request.form.get('planned_end'),
        actual_start=request.form.get('actual_start'),
        actual_end=request.form.get('actual_end'),
        crm=request.form.get('crm'),
        log_text=request.form.get('log_text'),
        priority=request.form['priority'],
        status=request.form['status'],
        planned_days=planned_days,
        actual_days=actual_days
    )
    db.session.add(job)
    db.session.commit()
    return redirect(url_for('index'))



@app.route('/edit/<int:job_id>', methods=['GET', 'POST'])
def edit_job(job_id):
    job = Job.query.get_or_404(job_id)

    if request.method == 'POST':
        job.area = request.form['area']
        job.job_type = request.form['job_type']
        job.description = request.form['description']
        job.planned_start = request.form['planned_start']
        job.planned_end = request.form['planned_end']
        job.actual_start = request.form['actual_start']
        job.actual_end = request.form['actual_end']
        job.crm = request.form['crm']
        job.log_text = request.form['log_text']
        job.priority = request.form['priority']
        job.status = request.form['status']

        # 🔄 Recalculate planned_days
        if job.planned_start and job.planned_end:
            job.planned_days = (
                datetime.strptime(job.planned_end, "%Y-%m-%d") -
                datetime.strptime(job.planned_start, "%Y-%m-%d")
            ).days
        else:
            job.planned_days = None

        # 🔄 Recalculate actual_days
        if job.actual_start and job.actual_end:
            job.actual_days = (
                datetime.strptime(job.actual_end, "%Y-%m-%d") -
                datetime.strptime(job.actual_start, "%Y-%m-%d")
            ).days
        else:
            job.actual_days = None

        db.session.commit()
        return redirect(url_for('index'))

    return render_template('edit_job.html', job=job)



@app.route('/job/<int:job_id>')
def job_detail(job_id):
    job = Job.query.get_or_404(job_id)
    return render_template("job_detail.html", job=job, logs=job.logs)


@app.route('/job/<int:job_id>/add_log', methods=['POST'])
def add_log(job_id):
    job = Job.query.get_or_404(job_id)

    log_entry = Log(
        job_id=job.id,
        log_date=request.form['date'],
        work_done=request.form['work_done'],
        manpower=request.form.get('manpower', 0),
        remarks=request.form.get('remarks', "")
    )
    db.session.add(log_entry)
    db.session.commit()
    return redirect(url_for('job_detail', job_id=job.id))


# ----------------------
# Main Entry
# ----------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()  # ✅ Creates tables if not exist
    app.run(debug=True)
