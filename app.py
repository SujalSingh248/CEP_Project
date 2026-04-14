from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime, date
import os

app = Flask(__name__)
DATABASE = 'database.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            product_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            deadline DATE NOT NULL,
            status TEXT DEFAULT 'Received',
            paper_cost REAL DEFAULT 0,
            ink_cost REAL DEFAULT 0,
            labor_hours REAL DEFAULT 0,
            labor_rate REAL DEFAULT 50,
            total_cost REAL DEFAULT 0,
            selling_price REAL DEFAULT 0,
            notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def dashboard():
    conn = get_db()
    today = date.today().isoformat()
    
    total_jobs = conn.execute('SELECT COUNT(*) as count FROM jobs').fetchone()['count']
    today_jobs = conn.execute('SELECT COUNT(*) as count FROM jobs WHERE date(created_at) = ?', (today,)).fetchone()['count']
    pending_jobs = conn.execute("SELECT COUNT(*) as count FROM jobs WHERE status IN ('Received','Printing','Cutting')").fetchone()['count']
    completed_jobs = conn.execute("SELECT COUNT(*) as count FROM jobs WHERE status IN ('Finished','Delivered')").fetchone()['count']
    
    urgent = conn.execute(
        "SELECT * FROM jobs WHERE deadline <= date('now', '+3 days') AND status NOT IN ('Finished','Delivered') ORDER BY deadline ASC LIMIT 5"
    ).fetchall()
    
    recent = conn.execute(
        "SELECT * FROM jobs ORDER BY created_at DESC LIMIT 8"
    ).fetchall()
    
    status_counts = conn.execute(
        "SELECT status, COUNT(*) as count FROM jobs GROUP BY status"
    ).fetchall()
    
    conn.close()
    return render_template('dashboard.html', 
        total_jobs=total_jobs, today_jobs=today_jobs,
        pending_jobs=pending_jobs, completed_jobs=completed_jobs,
        urgent=urgent, recent=recent, status_counts=status_counts)

@app.route('/add_job', methods=['GET', 'POST'])
def add_job():
    if request.method == 'POST':
        customer_name = request.form['customer_name']
        product_type = request.form['product_type']
        quantity = int(request.form['quantity'])
        deadline = request.form['deadline']
        paper_cost = float(request.form.get('paper_cost', 0))
        ink_cost = float(request.form.get('ink_cost', 0))
        labor_hours = float(request.form.get('labor_hours', 0))
        labor_rate = float(request.form.get('labor_rate', 50))
        notes = request.form.get('notes', '')
        
        total_cost = paper_cost + ink_cost + (labor_hours * labor_rate)
        selling_price = total_cost * 1.3  # 30% margin
        
        conn = get_db()
        conn.execute('''
            INSERT INTO jobs (customer_name, product_type, quantity, deadline, 
                paper_cost, ink_cost, labor_hours, labor_rate, total_cost, selling_price, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (customer_name, product_type, quantity, deadline, 
              paper_cost, ink_cost, labor_hours, labor_rate, total_cost, selling_price, notes))
        conn.commit()
        conn.close()
        return redirect(url_for('jobs'))
    return render_template('add_job.html')

@app.route('/jobs')
def jobs():
    search = request.args.get('search', '')
    status_filter = request.args.get('status', '')
    sort = request.args.get('sort', 'deadline')
    
    query = 'SELECT * FROM jobs WHERE 1=1'
    params = []
    
    if search:
        query += ' AND customer_name LIKE ?'
        params.append(f'%{search}%')
    if status_filter:
        query += ' AND status = ?'
        params.append(status_filter)
    
    sort_map = {
        'deadline': 'deadline ASC',
        'created': 'created_at DESC',
        'customer': 'customer_name ASC',
        'status': 'status ASC'
    }
    query += f" ORDER BY {sort_map.get(sort, 'deadline ASC')}"
    
    conn = get_db()
    all_jobs = conn.execute(query, params).fetchall()
    conn.close()
    return render_template('jobs.html', jobs=all_jobs, search=search, 
                         status_filter=status_filter, sort=sort)

@app.route('/edit_job/<int:job_id>', methods=['GET', 'POST'])
def edit_job(job_id):
    conn = get_db()
    if request.method == 'POST':
        customer_name = request.form['customer_name']
        product_type = request.form['product_type']
        quantity = int(request.form['quantity'])
        deadline = request.form['deadline']
        status = request.form['status']
        paper_cost = float(request.form.get('paper_cost', 0))
        ink_cost = float(request.form.get('ink_cost', 0))
        labor_hours = float(request.form.get('labor_hours', 0))
        labor_rate = float(request.form.get('labor_rate', 50))
        notes = request.form.get('notes', '')
        
        total_cost = paper_cost + ink_cost + (labor_hours * labor_rate)
        selling_price = total_cost * 1.3
        
        conn.execute('''
            UPDATE jobs SET customer_name=?, product_type=?, quantity=?, deadline=?, status=?,
                paper_cost=?, ink_cost=?, labor_hours=?, labor_rate=?, total_cost=?, selling_price=?, notes=?
            WHERE id=?
        ''', (customer_name, product_type, quantity, deadline, status,
              paper_cost, ink_cost, labor_hours, labor_rate, total_cost, selling_price, notes, job_id))
        conn.commit()
        conn.close()
        return redirect(url_for('jobs'))
    
    job = conn.execute('SELECT * FROM jobs WHERE id = ?', (job_id,)).fetchone()
    conn.close()
    return render_template('edit_job.html', job=job)

@app.route('/update_status/<int:job_id>', methods=['POST'])
def update_status(job_id):
    status = request.form['status']
    conn = get_db()
    conn.execute('UPDATE jobs SET status = ? WHERE id = ?', (status, job_id))
    conn.commit()
    conn.close()
    return redirect(url_for('jobs'))

@app.route('/delete_job/<int:job_id>', methods=['POST'])
def delete_job(job_id):
    conn = get_db()
    conn.execute('DELETE FROM jobs WHERE id = ?', (job_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('jobs'))

@app.route('/calculator')
def calculator():
    return render_template('calculator.html')

@app.route('/api/calculate', methods=['POST'])
def api_calculate():
    data = request.json
    paper = float(data.get('paper', 0))
    ink = float(data.get('ink', 0))
    labor_hours = float(data.get('labor_hours', 0))
    labor_rate = float(data.get('labor_rate', 50))
    margin = float(data.get('margin', 30))
    
    total_cost = paper + ink + (labor_hours * labor_rate)
    selling_price = total_cost * (1 + margin/100)
    profit = selling_price - total_cost
    
    return jsonify({
        'total_cost': round(total_cost, 2),
        'selling_price': round(selling_price, 2),
        'profit': round(profit, 2)
    })

@app.route('/api/job_status_update', methods=['POST'])
def api_job_status_update():
    data = request.json
    job_id = data.get('job_id')
    status = data.get('status')
    conn = get_db()
    conn.execute('UPDATE jobs SET status = ? WHERE id = ?', (status, job_id))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

if __name__ == '__main__':
    init_db()
    # Add sample data if empty
    conn = get_db()
    count = conn.execute('SELECT COUNT(*) as c FROM jobs').fetchone()['c']
    if count == 0:
        samples = [
            ('Ramesh Sharma', 'Poster', 100, '2026-04-06', 'Received', 200, 150, 3, 50, 500, 650, 'Festival posters'),
            ('Sunita Devi', 'Business Card', 500, '2026-04-08', 'Printing', 100, 80, 2, 50, 280, 364, '2-sided cards'),
            ('Mohan Das', 'Banner', 10, '2026-04-05', 'Cutting', 500, 300, 5, 50, 1050, 1365, 'Vinyl banner'),
            ('Priya Kumar', 'Brochure', 200, '2026-04-10', 'Received', 300, 200, 4, 50, 700, 910, 'Tri-fold'),
            ('Anandwan Press', 'Flyer', 1000, '2026-04-12', 'Finished', 150, 100, 2, 50, 350, 455, 'Event flyers'),
        ]
        for s in samples:
            conn.execute('''INSERT INTO jobs (customer_name, product_type, quantity, deadline, status,
                paper_cost, ink_cost, labor_hours, labor_rate, total_cost, selling_price, notes)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''', s)
        conn.commit()
    conn.close()
    app.run(debug=True, host='0.0.0.0', port=5000)
