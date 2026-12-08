n = int(input(""))
a = []
i = n
while i > 0:
    a.append(i)
    i = i - 1
i = 1
while i < n:
    key = a[i]
    j = i - 1
    while j >= 0 and a[j] > key:
        a[j + 1] = a[j]
        j = j - 1
    a[j + 1] = key
    i = i + 1
valid = True
total = 0
i = 0
while i < n:
    if a[i] != i + 1:
        valid = False
    total = total + a[i]
    i = i + 1
print("true" if valid else "false")
print(total)
print(a[0])
print(a[n - 1])
