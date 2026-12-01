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
    
    {% if students %}
    <p>Total students: {{ students|length }}</p>
    {% endif %}
</body>
</html>
'''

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
    
    return render_template_string(HTML_TEMPLATE, students=students)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
