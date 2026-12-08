n = int(input(""))
i = 0
hits = 0
total = 0
while i < n:
    text = "task-" + str(i % 1000) + "-ready"
    if "7" in text:
        hits = hits + 1
    total = total + len(text)
    i = i + 1
print(hits)
print(total)
