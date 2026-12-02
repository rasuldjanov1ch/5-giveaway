def calculate_average(grades):
    if not grades:
        return 0
    return sum(grades) / len(grades)


def get_highest_grade(grades):
    if not grades:
        return 0
    return max(grades)


def is_valid_grade(grade):
    return isinstance(grade, int) and not isinstance(grade, bool) and 0 <= grade <= 100


def get_status(grade):
    if grade >= 60:
        return "Passed"
    else:
        return "Failed"
