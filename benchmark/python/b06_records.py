def make_student(i):
    return {"id": i, "name": "student-" + str(i), "score": (i * 17 + 23) % 101}
n = int(input(""))
students = []
i = 0
while i < n:
    students.append(make_student(i))
    i = i + 1
passed = 0
excellent = 0
total = 0
highest = -1
i = 0
while i < len(students):
    score = students[i]["score"]
    if score >= 60:
        passed = passed + 1
    if score >= 90:
        excellent = excellent + 1
    if score > highest:
        highest = score
    total = total + score
    i = i + 1
print(passed)
print(highest)
print(total / n)
print(excellent / n * 100.0)
