from flask import Flask, render_template, request, jsonify, redirect, url_for, Response
import sqlite3, os, csv, io
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'team_tracker.db')
app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-this-for-production'

SEED = [
    ('Alex Rivers','Senior Developer','Engineering','alex.rivers@northstar.dev',1,'AR','#dbeafe'),
    ('Samantha Chen','UX Designer','Design','samantha.chen@northstar.dev',0,'SC','#fce7f3'),
    ('Jordan Taylor','Project Manager','Operations','jordan.taylor@northstar.dev',1,'JT','#ede9fe'),
    ('Maria Garcia','Marketing Lead','Marketing','maria.garcia@northstar.dev',0,'MG','#ffedd5'),
    ('Noah Williams','Backend Engineer','Engineering','noah.williams@northstar.dev',1,'NW','#dcfce7'),
    ('Priya Sharma','Data Analyst','Analytics','priya.sharma@northstar.dev',1,'PS','#fef3c7'),
    ('Ethan Brooks','Product Designer','Design','ethan.brooks@northstar.dev',0,'EB','#cffafe'),
    ('Olivia Martin','HR Specialist','People','olivia.martin@northstar.dev',1,'OM','#f3e8ff'),
]

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, role TEXT NOT NULL,
            department TEXT NOT NULL, email TEXT NOT NULL UNIQUE, available INTEGER NOT NULL DEFAULT 1,
            initials TEXT NOT NULL, color TEXT NOT NULL, updated_at TEXT NOT NULL)''')
        con.execute('''CREATE TABLE IF NOT EXISTS activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT, member_id INTEGER, member_name TEXT NOT NULL,
            action TEXT NOT NULL, created_at TEXT NOT NULL)''')
        if con.execute('SELECT COUNT(*) FROM members').fetchone()[0] == 0:
            now = datetime.now().isoformat(timespec='minutes')
            for name, role, dept, email, available, initials, color in SEED:
                cur = con.execute('INSERT INTO members(name,role,department,email,available,initials,color,updated_at) VALUES(?,?,?,?,?,?,?,?)',
                    (name,role,dept,email,available,initials,color,now))
                con.execute('INSERT INTO activity(member_id,member_name,action,created_at) VALUES(?,?,?,?)',
                    (cur.lastrowid,name,'joined the workspace',now))

def log_activity(con, member_id, name, action):
    con.execute('INSERT INTO activity(member_id,member_name,action,created_at) VALUES(?,?,?,?)',
                (member_id,name,action,datetime.now().isoformat(timespec='minutes')))

def member_dict(row):
    d = dict(row); d['available'] = bool(d['available']); return d

@app.route('/')
def index():
    with db() as con:
        members = [member_dict(r) for r in con.execute('SELECT * FROM members ORDER BY name')]
        activities = con.execute('SELECT * FROM activity ORDER BY id DESC LIMIT 8').fetchall()
        departments = [r['department'] for r in con.execute('SELECT DISTINCT department FROM members ORDER BY department')]
    available = sum(m['available'] for m in members)
    return render_template('index.html', members=members, activities=activities, departments=departments,
                           available=available, busy=len(members)-available, total=len(members), page='overview')

@app.route('/team')
def team():
    with db() as con:
        members = [member_dict(r) for r in con.execute('SELECT * FROM members ORDER BY name')]
        departments = [r['department'] for r in con.execute('SELECT DISTINCT department FROM members ORDER BY department')]
    return render_template('team.html', members=members, departments=departments, page='team')

@app.route('/activity')
def activity_page():
    with db() as con:
        activities = con.execute('SELECT * FROM activity ORDER BY id DESC LIMIT 100').fetchall()
    return render_template('activity.html', activities=activities, page='activity')

@app.post('/api/members')
def create_member():
    data = request.get_json(silent=True) or request.form
    name = str(data.get('name','')).strip(); role = str(data.get('role','')).strip()
    dept = str(data.get('department','')).strip(); email = str(data.get('email','')).strip().lower()
    if not all([name, role, dept, email]) or '@' not in email:
        return jsonify(error='Please provide a name, role, department and valid email.'), 400
    initials = ''.join(p[0] for p in name.split()[:2]).upper()
    palette = ['#dbeafe','#fce7f3','#ede9fe','#ffedd5','#dcfce7','#fef3c7','#cffafe']
    with db() as con:
        try:
            cur = con.execute('INSERT INTO members(name,role,department,email,available,initials,color,updated_at) VALUES(?,?,?,?,?,?,?,?)',
                (name,role,dept,email,1,initials,palette[len(name)%len(palette)],datetime.now().isoformat(timespec='minutes')))
            log_activity(con,cur.lastrowid,name,'was added to the team')
            row = con.execute('SELECT * FROM members WHERE id=?',(cur.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            return jsonify(error='That email address is already in the team.'), 409
    return jsonify(member=member_dict(row)), 201

@app.patch('/api/members/<int:member_id>/availability')
def update_availability(member_id):
    data = request.get_json(silent=True) or {}
    if 'available' not in data or not isinstance(data['available'], bool):
        return jsonify(error='available must be true or false.'), 400
    with db() as con:
        row = con.execute('SELECT * FROM members WHERE id=?',(member_id,)).fetchone()
        if not row: return jsonify(error='Team member not found.'), 404
        value = int(data['available'])
        con.execute('UPDATE members SET available=?, updated_at=? WHERE id=?',
                    (value,datetime.now().isoformat(timespec='minutes'),member_id))
        status = 'marked as available' if value else 'marked as busy'
        log_activity(con,member_id,row['name'],status)
        updated = con.execute('SELECT * FROM members WHERE id=?',(member_id,)).fetchone()
    return jsonify(member=member_dict(updated))

@app.route('/api/members/<int:member_id>', methods=['PUT','DELETE'])
def member_detail(member_id):
    data = request.get_json(silent=True) or {}
    with db() as con:
        row = con.execute('SELECT * FROM members WHERE id=?',(member_id,)).fetchone()
        if not row: return jsonify(error='Team member not found.'),404
        if request.method == 'DELETE':
            log_activity(con,member_id,row['name'],'was removed from the team')
            con.execute('DELETE FROM members WHERE id=?',(member_id,))
            return jsonify(success=True)
        name=str(data.get('name',row['name'])).strip(); role=str(data.get('role',row['role'])).strip()
        dept=str(data.get('department',row['department'])).strip(); email=str(data.get('email',row['email'])).strip().lower()
        if not all([name,role,dept,email]) or '@' not in email: return jsonify(error='Please complete all fields with a valid email.'),400
        initials=''.join(p[0] for p in name.split()[:2]).upper()
        try:
            con.execute('UPDATE members SET name=?,role=?,department=?,email=?,initials=?,updated_at=? WHERE id=?',
                        (name,role,dept,email,initials,datetime.now().isoformat(timespec='minutes'),member_id))
        except sqlite3.IntegrityError: return jsonify(error='That email address is already in use.'),409
        log_activity(con,member_id,name,'profile details were updated')
        updated=con.execute('SELECT * FROM members WHERE id=?',(member_id,)).fetchone()
    return jsonify(member=member_dict(updated))

@app.get('/api/stats')
def stats():
    with db() as con:
        total=con.execute('SELECT COUNT(*) FROM members').fetchone()[0]
        available=con.execute('SELECT COUNT(*) FROM members WHERE available=1').fetchone()[0]
        departments=con.execute('SELECT department,COUNT(*) AS total,SUM(available) AS available FROM members GROUP BY department ORDER BY department').fetchall()
    return jsonify(total=total,available=available,busy=total-available,departments=[dict(r) for r in departments])

@app.get('/export.csv')
def export_csv():
    with db() as con: rows=con.execute('SELECT name,role,department,email,CASE available WHEN 1 THEN "Available" ELSE "Busy" END AS status,updated_at FROM members ORDER BY name').fetchall()
    output=io.StringIO(); writer=csv.writer(output); writer.writerow(['Name','Role','Department','Email','Status','Last updated'])
    writer.writerows([tuple(r) for r in rows])
    return Response('\ufeff'+output.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=team-availability.csv'})

@app.route('/health')
def health(): return jsonify(status='ok',service='Team Availability Tracker')

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='127.0.0.1', port=5000)
