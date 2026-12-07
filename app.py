from flask import Flask, request, render_template_string, redirect, jsonify
from grades import calculate_average, get_highest_grade, is_valid_grade, get_status

app = Flask(__name__)

# Store student records in a list of dictionaries
students = []
student_id_counter = 0

# HTML template for the web interface
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Student Grades</title>
</head>
<body>
    <h1>Student Grade Management</h1>
    
    {% if error_message %}
    <div style="color: red;">{{ error_message }}</div><br><br>
    {% endif %}
    
    <form method="POST">
        <label for="name">Student Name:</label><br>
        <input type="text" id="name" name="name"><br><br>
        
        <label for="grade">Grade:</label><br>
        <input type="number" id="grade" name="grade"><br><br>
        
        <button type="submit">Add Student</button>
    </form>
    
    <h2>All Student Records</h2>
    <table border="1">
        <tr>
            <th>ID</th>
            <th>Name</th>
            <th>Grade</th>
            <th>Status</th>
            <th>Action</th>
        </tr>
        {% for student in students %}
        <tr>
            <td>{{ student['id'] }}</td>
            <td>{{ student['name'] }}</td>
            <td>{{ student['grade'] }}</td>
            <td>{{ get_status(student['grade']) }}</td>
            <td><a href="/delete/{{ student['id'] }}" style="color: red;">Delete</a></td>
        </tr>
        {% endfor %}
    </table>
    
    <h2>Statistics</h2>
    {% if students %}
    <p>Total students: {{ total_students }}</p>
    <p>Average grade: {{ average_grade }}</p>
    <p>Highest grade student: {{ highest_student_name }} (Grade: {{ highest_student_grade }})</p>
    <p>Passed students: {{ passed_count }}</p>
    <p>Failed students: {{ failed_count }}</p>
    {% else %}
    <p>No students registered yet.</p>
    {% endif %}
</body>
</html>
'''

def count_students(students_list):
    """Count the number of registered students."""
    return len(students_list)

def calculate_average_grade(students_list):
    """Calculate the average grade of all students using grades.py function."""
    if not students_list:
        return 0.0
    grades = [student['grade'] for student in students_list]
    return round(calculate_average(grades), 2)

def find_highest_grade_student(students_list):
    """Find the student with the highest grade using grades.py function."""
    if not students_list:
        return None, None
    grades = [student['grade'] for student in students_list]
    highest_grade_value = get_highest_grade(grades)
    highest_student = next((s for s in students_list if s['grade'] == highest_grade_value), None)
    return highest_student['name'], highest_grade_value

@app.route('/', methods=['GET', 'POST'])
def index():
    error_message = None
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        grade_str = request.form.get('grade', '')
        
        # Validate inputs using is_valid_grade function
        if not name:
            error_message = "Student name cannot be empty."
        else:
            try:
                grade = int(grade_str)
                
                # Use is_valid_grade to validate the grade
                if not is_valid_grade(grade):
                    error_message = "Grade must be an integer between 0 and 100."
                else:
                    global student_id_counter
                    student_id_counter += 1
                    students.append({'id': student_id_counter, 'name': name, 'grade': grade})
            except ValueError:
                error_message = "Grade must be an integer."
    
    # Calculate statistics
    total_students = count_students(students)
    average_grade = calculate_average_grade(students)
    highest_student_name, highest_student_grade = find_highest_grade_student(students)
    
    # Count passed and failed students using get_status
    passed_count = sum(1 for student in students if get_status(student['grade']) == "Passed")
    failed_count = sum(1 for student in students if get_status(student['grade']) == "Failed")
    
    return render_template_string(HTML_TEMPLATE, students=students, 
                                   total_students=total_students,
                                   average_grade=average_grade,
                                   highest_student_name=highest_student_name,
                                   highest_student_grade=highest_student_grade,
                                   passed_count=passed_count,
                                   failed_count=failed_count,
                                   error_message=error_message)

@app.route('/api/students', methods=['GET'])
def api_students():
    """Return all registered students in JSON format."""
    return jsonify(students)

@app.route('/delete/<int:student_id>', methods=['GET', 'POST'])
def delete_student(student_id):
    """Delete a student by their ID."""
    global students
    
    # Find and remove the student with matching ID
    students = [s for s in students if s['id'] != student_id]
    
    # Redirect back to main page
    return redirect('/')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
