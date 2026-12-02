import pytest
from grades import calculate_average, get_highest_grade, is_valid_grade, get_status


class TestCalculateAverage:
    def test_average_with_multiple_grades(self):
        grades = [80, 90, 100]
        assert calculate_average(grades) == 90.0

    def test_average_with_empty_list(self):
        grades = []
        assert calculate_average(grades) == 0

    def test_average_with_single_grade(self):
        grades = [85]
        assert calculate_average(grades) == 85.0

    def test_average_with_two_grades(self):
        grades = [70, 90]
        assert calculate_average(grades) == 80.0


class TestGetHighestGrade:
    def test_highest_grade_with_multiple_grades(self):
        grades = [80, 90, 100]
        assert get_highest_grade(grades) == 100

    def test_highest_grade_with_empty_list(self):
        grades = []
        assert get_highest_grade(grades) == 0

    def test_highest_grade_with_single_grade(self):
        grades = [85]
        assert get_highest_grade(grades) == 85

    def test_highest_grade_with_all_same_grades(self):
        grades = [75, 75, 75]
        assert get_highest_grade(grades) == 75


class TestIsValidGrade:
    def test_valid_grade_zero(self):
        assert is_valid_grade(0) is True

    def test_valid_grade_hundred(self):
        assert is_valid_grade(100) is True

    def test_valid_grade_middle_value(self):
        assert is_valid_grade(50) is True

    def test_invalid_grade_negative(self):
        assert is_valid_grade(-1) is False

    def test_invalid_grade_above_hundred(self):
        assert is_valid_grade(101) is False

    def test_invalid_grade_bool_true(self):
        assert is_valid_grade(True) is False

    def test_invalid_grade_bool_false(self):
        assert is_valid_grade(False) is False


class TestGetStatus:
    def test_status_passed_high_grade(self):
        grade = 85
        assert get_status(grade) == "Passed"

    def test_status_passed_boundary_60(self):
        grade = 60
        assert get_status(grade) == "Passed"

    def test_status_failed_below_60(self):
        grade = 59
        assert get_status(grade) == "Failed"

    def test_status_failed_zero(self):
        grade = 0
        assert get_status(grade) == "Failed"

    def test_status_passed_boundary_100(self):
        grade = 100
        assert get_status(grade) == "Passed"
