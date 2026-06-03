with open("app.py", "r") as f:
    lines = f.readlines()
# The 'else:' block starts around line 760. Everything after 'with tabs[0]:' (line 775) down to the end needs an extra 4 spaces.
start_idx = 0
for i, line in enumerate(lines):
    if "with tabs[0]:" in line:
        start_idx = i + 1
        break

for i in range(start_idx, len(lines)):
    if lines[i].strip(): # if not empty
        lines[i] = "    " + lines[i]

with open("app.py", "w") as f:
    f.writelines(lines)
