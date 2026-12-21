
from datetime import date
from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import os

app = Flask(__name__)

# Database location
os.makedirs(app.instance_path, exist_ok=True)

DATABASE = os.path.join(app.instance_path, "students.db")


# Database connection
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Create database tables
def create_table():

    conn = get_db()

    # Students table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            usn TEXT UNIQUE NOT NULL,
            department TEXT NOT NULL,
            email TEXT NOT NULL,
            year TEXT NOT NULL
        )
    """)

    # Attendance table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL,
            UNIQUE(student_id, attendance_date),
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    # Marks table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            marks INTEGER NOT NULL,
            total INTEGER NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id)
        )
    """)

    conn.commit()
    conn.close()


# --------------------------------------------------
# HOME PAGE / STUDENT DASHBOARD
# --------------------------------------------------

@app.route('/')
def index():

    conn = get_db()

    search = request.args.get('search', '').strip()

    # Student search by name or USN
    if search:
        students = conn.execute("""
            SELECT * FROM students
            WHERE name LIKE ? OR usn LIKE ?
            ORDER BY id DESC
        """, (f'%{search}%', f'%{search}%')).fetchall()

    else:
        students = conn.execute("""
            SELECT * FROM students
            ORDER BY id DESC
        """).fetchall()

    # Total students
    total = conn.execute("""
        SELECT COUNT(*) FROM students
    """).fetchone()[0]

    # Total attendance records
    attendance_total = conn.execute("""
        SELECT COUNT(*) FROM attendance
    """).fetchone()[0]

    # Average marks
    average_marks = conn.execute("""
        SELECT ROUND(
            100.0 * SUM(marks) / NULLIF(SUM(total), 0), 1
        )
        FROM marks
    """).fetchone()[0]

    if average_marks is None:
        average_marks = 0

    conn.close()

    return render_template(
        'index.html',
        students=students,
        total=total,
        attendance_total=attendance_total,
        average_marks=average_marks,
        search=search
    )


# --------------------------------------------------
# ADD STUDENT
# --------------------------------------------------

@app.route('/add', methods=['GET', 'POST'])
def add_student():

    if request.method == 'POST':

        name = request.form['name'].strip()
        usn = request.form['usn'].strip()
        department = request.form['department']
        email = request.form['email'].strip()
        year = request.form['year']

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO students
                (name, usn, department, email, year)
                VALUES (?, ?, ?, ?, ?)
            """, (name, usn, department, email, year))

            conn.commit()

        except sqlite3.IntegrityError:
            conn.close()
            return "USN already exists. Please use a unique USN.", 400

        conn.close()

        return redirect(url_for('index'))

    return render_template('add_student.html')


# --------------------------------------------------
# EDIT STUDENT
# --------------------------------------------------

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_student(id):

    conn = get_db()

    student = conn.execute("""
        SELECT * FROM students WHERE id = ?
    """, (id,)).fetchone()

    if student is None:
        conn.close()
        return "Student not found", 404

    if request.method == 'POST':

        try:
            conn.execute("""
                UPDATE students
                SET name = ?, usn = ?, department = ?,
                    email = ?, year = ?
                WHERE id = ?
            """, (
                request.form['name'].strip(),
                request.form['usn'].strip(),
                request.form['department'],
                request.form['email'].strip(),
                request.form['year'],
                id
            ))

            conn.commit()

        except sqlite3.IntegrityError:
            conn.close()
            return "USN already exists. Please use a unique USN.", 400

        conn.close()

        return redirect(url_for('index'))

    conn.close()

    return render_template(
        'edit_student.html',
        student=student
    )


# --------------------------------------------------
# DELETE STUDENT
# --------------------------------------------------

@app.route('/delete/<int:id>', methods=['POST'])
def delete_student(id):

    conn = get_db()

    # Delete related attendance and marks first
    conn.execute("""
        DELETE FROM attendance WHERE student_id = ?
    """, (id,))

    conn.execute("""
        DELETE FROM marks WHERE student_id = ?
    """, (id,))

    # Delete student
    conn.execute("""
        DELETE FROM students WHERE id = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect(url_for('index'))


# --------------------------------------------------
# ATTENDANCE MANAGEMENT
# --------------------------------------------------

@app.route('/attendance', methods=['GET', 'POST'])
def attendance():

    conn = get_db()

    if request.method == 'POST':

        student_id = request.form.get('student_id')
        attendance_date = request.form.get('attendance_date')
        status = request.form.get('status')

        # Validate student ID
        if not student_id or not student_id.isdigit():
            conn.close()
            return "Please select a valid student.", 400

        # Validate attendance date
        try:
            selected_date = date.fromisoformat(attendance_date)
        except (ValueError, TypeError):
            conn.close()
            return "Invalid attendance date.", 400

        if selected_date > date.today():
            conn.close()
            return "Future attendance dates are not allowed.", 400

        # Validate attendance status
        if status not in ['Present', 'Absent']:
            conn.close()
            return "Invalid attendance status.", 400

        # Insert or update attendance
        try:
            conn.execute("""
                INSERT INTO attendance
                (student_id, attendance_date, status)
                VALUES (?, ?, ?)

                ON CONFLICT(student_id, attendance_date)
                DO UPDATE SET status = excluded.status
            """, (int(student_id), attendance_date, status))

            conn.commit()

        except sqlite3.IntegrityError:
            conn.close()
            return "Selected student does not exist.", 400

        conn.close()

        return redirect(url_for('attendance'))

    # Get all registered students
    students = conn.execute("""
        SELECT * FROM students
        ORDER BY name
    """).fetchall()

    # Get attendance history
    records = conn.execute("""
        SELECT
            attendance.id,
            students.name,
            students.usn,
            attendance.attendance_date,
            attendance.status

        FROM attendance

        JOIN students
        ON students.id = attendance.student_id

        ORDER BY attendance.attendance_date DESC,
                 attendance.id DESC
    """).fetchall()

    # Calculate attendance summary
    summary = conn.execute("""
        SELECT
            students.name,
            students.usn,

            COUNT(attendance.id) AS total_days,

            COALESCE(
                SUM(
                    CASE
                        WHEN attendance.status = 'Present'
                        THEN 1 ELSE 0
                    END
                ), 0
            ) AS present_days,

            COALESCE(
                SUM(
                    CASE
                        WHEN attendance.status = 'Absent'
                        THEN 1 ELSE 0
                    END
                ), 0
            ) AS absent_days,

            COALESCE(
                ROUND(
                    100.0 * SUM(
                        CASE
                            WHEN attendance.status = 'Present'
                            THEN 1 ELSE 0
                        END
                    ) / NULLIF(COUNT(attendance.id), 0),
                    1
                ), 0
            ) AS percentage

        FROM students

        LEFT JOIN attendance
        ON students.id = attendance.student_id

        GROUP BY students.id

        ORDER BY students.name
    """).fetchall()

    conn.close()

    return render_template(
        'attendance.html',
        students=students,
        records=records,
        summary=summary,
        today=date.today().isoformat()
    )


# --------------------------------------------------
# MARKS MANAGEMENT
# --------------------------------------------------

@app.route('/marks', methods=['GET', 'POST'])
def marks():

    conn = get_db()

    if request.method == 'POST':

        student_id = request.form.get('student_id')
        subject = request.form.get('subject', '').strip()

        try:
            marks_obtained = int(request.form['marks'])
            total = int(request.form['total'])
        except (ValueError, TypeError):
            conn.close()
            return "Please enter valid marks.", 400

        if not student_id or not student_id.isdigit():
            conn.close()
            return "Please select a valid student.", 400

        if not subject:
            conn.close()
            return "Please enter a subject name.", 400

        if total <= 0 or marks_obtained < 0 or marks_obtained > total:
            conn.close()
            return "Invalid marks entered.", 400

        try:
            conn.execute("""
                INSERT INTO marks
                (student_id, subject, marks, total)
                VALUES (?, ?, ?, ?)
            """, (
                int(student_id),
                subject,
                marks_obtained,
                total
            ))

            conn.commit()

        except sqlite3.IntegrityError:
            conn.close()
            return "Selected student does not exist.", 400

        conn.close()

        return redirect(url_for('marks'))

    # Get all students for dropdown
    students = conn.execute("""
        SELECT id, name, usn
        FROM students
        ORDER BY name
    """).fetchall()

    # Get marks records
    records = conn.execute("""
        SELECT student_id, subject, marks, total
        FROM marks
        ORDER BY student_id, subject
    """).fetchall()

    # Calculate individual student average
    averages = conn.execute("""
        SELECT
            students.id,
            students.name,
            students.usn,

            ROUND(
                100.0 * SUM(marks.marks) /
                NULLIF(SUM(marks.total), 0),
                2
            ) AS average_percentage

        FROM students

        JOIN marks
        ON students.id = marks.student_id

        GROUP BY students.id

        ORDER BY students.name
    """).fetchall()

    conn.close()

    return render_template(
        'marks.html',
        marks=records,
        averages=averages,
        students=students
    )


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == '__main__':

    create_table()

    app.run(debug=True)
