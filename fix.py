with open("app.py", "r") as f:
    lines = f.readlines()
for i in range(775, len(lines)):
    if lines[i].strip() and not lines[i].startswith("        ") and lines[i].startswith("    "):
        lines[i] = "    " + lines[i]
with open("app.py", "w") as f:
    f.writelines(lines)
