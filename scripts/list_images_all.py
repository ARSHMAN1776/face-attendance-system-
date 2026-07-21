import os
from pathlib import Path

root = Path(__file__).resolve().parent.parent
exts = {'.png', '.jpg', '.jpeg', '.gif'}
count = 0
for dirpath, dirnames, filenames in os.walk(root):
    for f in filenames:
        if Path(f).suffix.lower() in exts:
            count += 1
            if count <= 500:
                print(os.path.join(dirpath, f))
print('TOTAL:', count)
