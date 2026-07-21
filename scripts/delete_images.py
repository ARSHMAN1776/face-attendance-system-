import os
import shutil

ROOTS = [
    "Documentation",
    "Screenshots",
    os.path.join("Attendance-System-Using-Face-Recognition", "recognition", "static", "recognition", "img", "attendance_graphs"),
]

EXTS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}


def remove_files_under(path):
    removed = []
    if not os.path.exists(path):
        return removed
    for dirpath, dirnames, filenames in os.walk(path, topdown=False):
        for fname in filenames:
            _, ext = os.path.splitext(fname.lower())
            if ext in EXTS:
                full = os.path.join(dirpath, fname)
                try:
                    os.remove(full)
                    removed.append(full)
                except Exception as e:
                    print(f"Failed to remove {full}: {e}")
        # try to remove empty dirs
        try:
            if not os.listdir(dirpath):
                os.rmdir(dirpath)
        except Exception:
            pass
    return removed


def main():
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    all_removed = []
    for rel in ROOTS:
        path = os.path.join(workspace_root, rel)
        removed = remove_files_under(path)
        all_removed.extend(removed)
    print(f"Removed {len(all_removed)} image files.")
    for p in all_removed[:500]:
        print(p)


if __name__ == "__main__":
    main()
