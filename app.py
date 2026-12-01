from flask import Flask, request, render_template_string

app = Flask(__name__)

# Store student records in a list of dictionaries
students = []

# HTML template for the web interface
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Student Grades</title>
</head>
<body>
    <h1>Student Grade Management</h1>
    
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
            <th>Name</th>
            <th>Grade</th>
        </tr>
        {% for student in students %}
        <tr>
            <td>{{ student['name'] }}</td>
            <td>{{ student['grade'] }}</td>
        </tr>
        {% endfor %}
    </table>
    
    <h2>Statistics</h2>
    {% if students %}
    <p>Total students: {{ total_students }}</p>
    <p>Average grade: {{ average_grade }}</p>
    <p>Highest grade student: {{ highest_student_name }} (Grade: {{ highest_student_grade }})</p>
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
    """Calculate the average grade of all students."""
    if not students_list:
        return 0.0
    total = sum(student['grade'] for student in students_list)
    return round(total / len(students_list), 2)

def find_highest_grade_student(students_list):
    """Find the student with the highest grade."""
    if not students_list:
        return None, None
    highest_student = max(students_list, key=lambda s: s['grade'])
    return highest_student['name'], highest_student['grade']

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        grade_str = request.form.get('grade', '')
        
        # Validate inputs
        if name:
            try:
                grade = int(grade_str)
                students.append({'name': name, 'grade': grade})
            except ValueError:
                pass
    
    # Calculate statistics
    total_students = count_students(students)
    average_grade = calculate_average_grade(students)
    highest_student_name, highest_student_grade = find_highest_grade_student(students)
    
    return render_template_string(HTML_TEMPLATE, students=students, 
                                   total_students=total_students,
                                   average_grade=average_grade,
                                   highest_student_name=highest_student_name,
                                   highest_student_grade=highest_student_grade)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
