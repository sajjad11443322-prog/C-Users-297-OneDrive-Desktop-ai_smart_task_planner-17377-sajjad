"""Flask web application for the AI Smart Task Planner project."""
from __future__ import annotations
import csv, io, os, sqlite3
from datetime import date, datetime, timedelta
from functools import wraps
from pathlib import Path
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for, Response
from werkzeug.security import generate_password_hash, check_password_hash

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get('SMART_PLANNER_DB', BASE / 'smart_planner.db'))
app = Flask(__name__, template_folder='web/templates', static_folder='web/static')
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY', 'change-this-secret-before-deployment'), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')

SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 title TEXT NOT NULL, description TEXT DEFAULT '', category TEXT NOT NULL DEFAULT 'Personal',
 priority TEXT NOT NULL DEFAULT 'medium' CHECK(priority IN ('low','medium','high','urgent')),
 importance INTEGER NOT NULL DEFAULT 3 CHECK(importance BETWEEN 1 AND 5), due_date TEXT,
 estimated_minutes INTEGER NOT NULL DEFAULT 60 CHECK(estimated_minutes BETWEEN 5 AND 1440),
 status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','in_progress','done')),
 created_at TEXT NOT NULL, completed_at TEXT);
CREATE INDEX IF NOT EXISTS idx_tasks_user_due ON tasks(user_id,due_date);
'''

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db

@app.teardown_appcontext
def close_db(_=None):
    conn = g.pop('db', None)
    if conn is not None: conn.close()

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute('PRAGMA foreign_keys=ON')
    conn.executescript(SCHEMA)
    conn.commit(); conn.close()

@app.before_request
def ensure_db(): init_db()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('user_id'):
            flash('Please log in to continue.', 'warning'); return redirect(url_for('login'))
        return fn(*args, **kwargs)
    return wrapped

def current_user():
    if session.get('user_id'):
        return db().execute('SELECT id,name,email FROM users WHERE id=?',(session['user_id'],)).fetchone()
    return None

def priority_advice(task, today=None):
    """Explainable score: base priority + importance + deadline urgency + effort adjustment."""
    today = today or date.today()
    base = {'low': 5, 'medium': 15, 'high': 30, 'urgent': 45}[task['priority']]
    importance = int(task['importance']) * 3
    due = task['due_date']
    urgency = 0
    if due:
        days = (date.fromisoformat(due) - today).days
        urgency = 30 if days < 0 else 25 if days == 0 else 20 if days <= 2 else 12 if days <= 7 else 4 if days <= 14 else 0
    effort = 5 if int(task['estimated_minutes']) <= 30 else 2 if int(task['estimated_minutes']) <= 60 else 0
    score = base + importance + urgency + effort
    reasons=[]
    if due:
        days=(date.fromisoformat(due)-today).days
        reasons.append('overdue' if days < 0 else 'due today' if days == 0 else f'due in {days} day(s)' if days <= 7 else 'deadline is not near')
    else: reasons.append('no deadline set')
    reasons.append(f'importance {task["importance"]}/5')
    reasons.append(f'{task["estimated_minutes"]} minute effort')
    level = 'urgent' if score >= 75 else 'high' if score >= 55 else 'medium' if score >= 30 else 'low'
    return score, level, ', '.join(reasons)

def fetch_tasks(where='1=1', params=()):
    rows=db().execute(f'SELECT * FROM tasks WHERE user_id=? AND {where} ORDER BY CASE status WHEN "done" THEN 2 ELSE 0 END, due_date IS NULL, due_date, created_at DESC', (session['user_id'],*params)).fetchall()
    out=[]
    for row in rows:
        t=dict(row); t['score'],t['suggested_priority'],t['reason']=priority_advice(t); t['overdue']=bool(t['due_date'] and date.fromisoformat(t['due_date']) < date.today() and t['status']!='done'); out.append(t)
    return out

@app.context_processor
def inject_user(): return {'logged_user': current_user(), 'today': date.today().isoformat()}

@app.route('/')
def index(): return redirect(url_for('dashboard') if session.get('user_id') else url_for('login'))

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method=='POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        if len(name)<2 or '@' not in email or len(password)<8:
            flash('Enter a valid name/email and a password of at least 8 characters.','danger')
        else:
            try:
                cur=db().execute('INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)',(name,email,generate_password_hash(password),datetime.now().isoformat(timespec='seconds')))
                db().commit(); session.clear(); session['user_id']=cur.lastrowid; flash('Account created successfully.','success'); return redirect(url_for('dashboard'))
            except sqlite3.IntegrityError: flash('This email is already registered. Please log in.','danger')
    return render_template('auth.html', mode='signup')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        user=db().execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if user and check_password_hash(user['password_hash'],password):
            session.clear(); session['user_id']=user['id']; flash('Welcome back!','success'); return redirect(url_for('dashboard'))
        flash('Incorrect email or password.','danger')
    return render_template('auth.html', mode='login')

@app.route('/logout', methods=['POST'])
def logout(): session.clear(); flash('You have been logged out.','success'); return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    tasks=fetch_tasks()
    active=[t for t in tasks if t['status']!='done']; done=[t for t in tasks if t['status']=='done']
    overdue=[t for t in active if t['overdue']]
    upcoming=[t for t in active if t['due_date'] and 0 <= (date.fromisoformat(t['due_date'])-date.today()).days <= 7]
    total=len(tasks); pct=round(len(done)*100/total) if total else 0
    return render_template('dashboard.html',tasks=tasks,active_count=len(active),done_count=len(done),overdue=overdue,upcoming=upcoming,progress=pct)

@app.route('/tasks/new', methods=['GET','POST'])
@app.route('/tasks/<int:task_id>/edit', methods=['GET','POST'])
@login_required
def task_form(task_id=None):
    task=None
    if task_id:
        task=db().execute('SELECT * FROM tasks WHERE id=? AND user_id=?',(task_id,session['user_id'])).fetchone()
        if not task: abort(404)
    if request.method=='POST':
        title=request.form.get('title','').strip(); description=request.form.get('description','').strip(); category=request.form.get('category','Personal').strip() or 'Personal'
        priority=request.form.get('priority','medium'); importance=request.form.get('importance','3'); due=request.form.get('due_date') or None; effort=request.form.get('estimated_minutes','60'); status=request.form.get('status','todo')
        try:
            importance=int(importance); effort=int(effort)
            if not title or len(title)>160 or priority not in ('low','medium','high','urgent') or status not in ('todo','in_progress','done') or not 1<=importance<=5 or not 5<=effort<=1440: raise ValueError()
            if due: date.fromisoformat(due)
        except ValueError: flash('Check the title, date, priority, importance (1–5), and effort (5–1440 minutes).','danger'); return render_template('task_form.html',task=request.form)
        duplicate=db().execute('SELECT id FROM tasks WHERE user_id=? AND lower(title)=lower(?) AND id<>?',(session['user_id'],title,task_id or -1)).fetchone()
        if duplicate:
            flash('A task with this title already exists in your account. Use a different title or edit the existing task.','danger')
            return render_template('task_form.html',task=request.form)
        completed=datetime.now().isoformat(timespec='seconds') if status=='done' else None
        if task_id:
            db().execute('UPDATE tasks SET title=?,description=?,category=?,priority=?,importance=?,due_date=?,estimated_minutes=?,status=?,completed_at=? WHERE id=? AND user_id=?',(title,description,category,priority,importance,due,effort,status,completed,task_id,session['user_id']))
            flash('Task updated.','success')
        else:
            db().execute('INSERT INTO tasks(user_id,title,description,category,priority,importance,due_date,estimated_minutes,status,created_at,completed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(session['user_id'],title,description,category,priority,importance,due,effort,status,datetime.now().isoformat(timespec='seconds'),completed))
            flash('Task added successfully.','success')
        db().commit(); return redirect(url_for('dashboard'))
    return render_template('task_form.html',task=dict(task) if task else None)

@app.post('/tasks/<int:task_id>/done')
@login_required
def complete_task(task_id):
    cur=db().execute("UPDATE tasks SET status='done',completed_at=? WHERE id=? AND user_id=?",(datetime.now().isoformat(timespec='seconds'),task_id,session['user_id']))
    if cur.rowcount==0: abort(404)
    db().commit(); flash('Task marked complete.','success'); return redirect(url_for('dashboard'))

@app.post('/tasks/<int:task_id>/reopen')
@login_required
def reopen_task(task_id):
    cur=db().execute("UPDATE tasks SET status='todo',completed_at=NULL WHERE id=? AND user_id=?",(task_id,session['user_id']))
    if cur.rowcount==0: abort(404)
    db().commit(); flash('Task moved back to To do.','success'); return redirect(url_for('dashboard'))

@app.post('/tasks/<int:task_id>/delete')
@login_required
def delete_task(task_id):
    cur=db().execute('DELETE FROM tasks WHERE id=? AND user_id=?',(task_id,session['user_id']))
    if cur.rowcount==0: abort(404)
    db().commit(); flash('Task deleted.','success'); return redirect(url_for('dashboard'))

@app.get('/export.csv')
@login_required
def export_csv():
    rows=fetch_tasks(); out=io.StringIO(); writer=csv.writer(out); writer.writerow(['Task ID','Title','Description','Category','Priority','Suggested Priority','Due Date','Estimated Minutes','Status','Score','Reason'])
    for t in rows: writer.writerow([t['id'],t['title'],t['description'],t['category'],t['priority'],t['suggested_priority'],t['due_date'] or '',t['estimated_minutes'],t['status'],t['score'],t['reason']])
    return Response('\ufeff'+out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=smart_task_planner_tasks.csv'})

@app.get('/health')
def health(): return {'status':'ok','application':'AI Smart Task Planner'}

if __name__=='__main__':
    init_db(); app.run(host='127.0.0.1',port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
