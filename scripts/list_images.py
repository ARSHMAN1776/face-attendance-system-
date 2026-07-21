import os
from pathlib import Path

root = Path(__file__).resolve().parent.parent
exts = {'.png', '.jpg', '.jpeg', '.gif'}
matches = []
for dirpath, dirnames, filenames in os.walk(root):
    # skip face dataset and virtualenv
    if 'face_recognition_data' in dirpath or '.venv' in dirpath:
        continue
    for f in filenames:
        if Path(f).suffix.lower() in exts:
            matches.append(str(Path(dirpath) / f))

print(len(matches))
for p in matches[:500]:
    print(p)
