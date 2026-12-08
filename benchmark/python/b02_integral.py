n = int(input(""))
step = 1.0 / n
total = 0.0
i = 0
while i < n:
    x = (i + 0.5) * step
    total = total + 4.0 / (1.0 + x * x)
    i = i + 1
print(total * step)
