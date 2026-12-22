
import re
import pytest
import app as app_module


@pytest.fixture
def test_client(tmp_path, monkeypatch):

    # Create a separate temporary database
    test_database = tmp_path / "test_students.db"
    monkeypatch.setattr(app_module, "DATABASE", str(test_database))

    # Create database tables
    app_module.create_table()

    # Create a test student
    conn = app_module.get_db()

    cursor = conn.execute("""
        INSERT INTO students
        (name, usn, department, email, year)
        VALUES (?, ?, ?, ?, ?)
    """, (
        "Test Student",
        "TEST001",
        "CSE",
        "test@example.com",
        "3"
    ))

    student_id = cursor.lastrowid
    conn.commit()
    conn.close()

    app_module.app.config['TESTING'] = True

    client = app_module.app.test_client()

    return client, student_id


# Test 1: Home page

def test_home_page(test_client):

    client, student_id = test_client

    response = client.get('/')

    assert response.status_code == 200


# Test 2: Marks functionality
def test_marks_functionality(test_client):

    client, student_id = test_client

    response = client.post('/marks', data={
        'student_id': str(student_id),
        'subject': 'DBMS',
        'marks': '85',
        'total': '100'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'DBMS' in response.data
    assert b'85' in response.data

    # Verify marks were saved in database
    conn = app_module.get_db()

    record = conn.execute(
        "SELECT * FROM marks WHERE student_id = ?",
        (student_id,)
    ).fetchone()

    conn.close()

    assert record is not None
    assert record['marks'] == 85
    assert record['total'] == 100


# Test 3: Percentage and grade calculation
def test_percentage_and_grade(test_client):

    client, student_id = test_client

    response = client.post('/marks', data={
        'student_id': str(student_id),
        'subject': 'Python',
        'marks': '75',
        'total': '100'
    }, follow_redirects=True)

    assert response.status_code == 200

    # Check percentage
    assert b'75.0%' in response.data

    # Check grade B
    assert re.search(rb'>\s*B\s*<', response.data)
