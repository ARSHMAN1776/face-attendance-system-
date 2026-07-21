"""
recognition/views.py
Clean, secure, DRY implementation of all attendance views.
"""

import base64
import datetime
import json
import logging
import math
import os
import pickle
import shutil
import threading

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from django.conf import settings as django_settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.csrf import csrf_exempt
from django_pandas.io import read_frame
from matplotlib import rcParams
from pandas.plotting import register_matplotlib_converters
from sklearn.manifold import TSNE
from sklearn.preprocessing import LabelEncoder
from sklearn.svm import SVC
from users.models import Present, Time, AttendanceOverride, LeaveRequest

from .forms import DateForm, DateForm_2, UsernameAndDateForm, usernameForm, MonthForm, LeaveApplyForm

mpl.use("Agg")
logger = logging.getLogger(__name__)

# Helper functions for AES-256 biometric encryption at rest
import base64
import hashlib
import io
from cryptography.fernet import Fernet

# Derive a deterministic, server-unique encryption key from Django's SECRET_KEY
_key_material = hashlib.sha256(django_settings.SECRET_KEY.encode()).digest()
_FERNET_KEY = base64.urlsafe_b64encode(_key_material)
_cipher = Fernet(_FERNET_KEY)

def _save_encrypted_vector(path, numpy_array):
    """Serialize, encrypt via AES-256, and save numpy array to disk."""
    buf = io.BytesIO()
    np.save(buf, numpy_array)
    raw_bytes = buf.getvalue()
    encrypted_bytes = _cipher.encrypt(raw_bytes)
    with open(path, "wb") as f:
        f.write(encrypted_bytes)

def _load_decrypted_vector(path):
    """Load numpy array, decrypting if encrypted; falls back to plain NumPy if legacy."""
    with open(path, "rb") as f:
        header = f.read(6)
        f.seek(0)
        data_bytes = f.read()

    if header == b'\x93NUMPY':
        # Plain legacy NumPy format
        return np.load(io.BytesIO(data_bytes))
    else:
        # Encrypted format
        decrypted_bytes = _cipher.decrypt(data_bytes)
        return np.load(io.BytesIO(decrypted_bytes))

# ── Global background training state ─────────────────────────────────────────
_training_lock = threading.Lock()
_training_status = {
    "state": "idle",      # idle | running | done | error
    "progress": 0,        # 0-100
    "processed": 0,
    "total": 0,
    "message": "",
    "result": "",
}


# ── LAZY CV IMPORT ────────────────────────────────────────────────────────────


def _import_cv_libs():
    """Lazy-import heavy CV libs so the dev server starts without them."""
    import cv2
    import dlib
    import face_recognition as _face_recognition
    import imutils as _imutils
    from face_recognition.face_recognition_cli import image_files_in_folder
    from imutils import face_utils
    from imutils.face_utils import FaceAligner
    from imutils.video import VideoStream

    return (
        cv2,
        dlib,
        _imutils,
        face_utils,
        VideoStream,
        FaceAligner,
        _face_recognition,
        image_files_in_folder,
    )


# ── HELPERS ───────────────────────────────────────────────────────────────────


def _ensure_dirs():
    """Create all required data directories if they do not exist."""
    dirs = [
        django_settings.FACE_DATA_DIR,
        django_settings.TRAINING_DATASET_DIR,
        django_settings.EMBEDDINGS_DIR,
        django_settings.GRAPH_DIR / "hours_vs_date",
        django_settings.GRAPH_DIR / "hours_vs_employee",
        django_settings.GRAPH_DIR / "last_week",
        django_settings.GRAPH_DIR / "this_week",
        django_settings.GRAPH_DIR / "employee_login",
    ]
    for d in dirs:
        os.makedirs(d, exist_ok=True)


def _is_admin(user):
    return user.is_staff or user.username == "admin"


def username_present(username):
    return User.objects.filter(username=username).exists()


def convert_hours_to_hours_mins(hours):
    h = int(hours)
    m = math.ceil((hours - h) * 60)
    return f"{h} hrs {m} mins"


# ── FACE DATASET CAPTURE ──────────────────────────────────────────────────────


def create_dataset(username):
    (
        cv2,
        dlib,
        imutils,
        face_utils,
        VideoStream,
        FaceAligner,
        face_recognition,
        _,
    ) = _import_cv_libs()
    import face_recognition_models

    save_dir = django_settings.TRAINING_DATASET_DIR / username
    os.makedirs(save_dir, exist_ok=True)

    logger.info("[INFO] Loading facial detector")
    detector = dlib.get_frontal_face_detector()
    predictor = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )
    fa = FaceAligner(predictor, desiredFaceWidth=96)

    logger.info("[INFO] Initialising video stream")
    vs = VideoStream(src=0).start()

    sample_num = 0
    no_face_frames = 0
    try:
        while True:
            frame = vs.read()
            if frame is None:
                logger.warning("Camera frame was not captured")
                no_face_frames += 1
                if no_face_frames > 100:
                    raise RuntimeError(
                        "Unable to read from the camera. Please check your webcam and try again."
                    )
                continue

            frame = imutils.resize(frame, width=800)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector(gray, 0)

            if len(faces) == 0:
                no_face_frames += 1
            else:
                no_face_frames = 0

            for face in faces:
                (x, y, w, h) = face_utils.rect_to_bb(face)
                try:
                    face_aligned = fa.align(frame, gray, face)
                except Exception as exc:
                    logger.warning("Face alignment failed: %s", exc)
                    continue

                if face_aligned is None:
                    continue

                sample_num += 1
                cv2.imwrite(str(save_dir / f"{sample_num}.jpg"), face_aligned)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 1)
                cv2.putText(
                    frame,
                    f"{sample_num}/300",
                    (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    1,
                )

            cv2.imshow(
                "Capturing Face Dataset — press Q or Esc to stop early",
                frame,
            )
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27) or sample_num >= 300:
                break

            if no_face_frames > 500:
                raise RuntimeError(
                    "No face was detected for a long time. Please reposition the employee and try again."
                )
    finally:
        vs.stop()
        cv2.destroyAllWindows()


# ── FACE PREDICTION ───────────────────────────────────────────────────────────


def predict(face_aligned, svc, threshold=0.7):
    _, _, _, _, _, _, face_recognition, _ = _import_cv_libs()
    try:
        locations = face_recognition.face_locations(face_aligned)
        if not locations:
            locations = [(0, face_aligned.shape[1], face_aligned.shape[0], 0)]
        encodings = face_recognition.face_encodings(
            face_aligned, known_face_locations=locations
        )
        if not encodings:
            return [-1], [0]
    except Exception:
        return [-1], [0]

    prob = svc.predict_proba(encodings)
    result = np.where(prob[0] == np.amax(prob[0]))
    if prob[0][result[0]] <= threshold:
        return [-1], prob[0][result[0]]
    return result[0], prob[0][result[0]]


# ── VISUALISATION ─────────────────────────────────────────────────────────────


def visualize_data(embedded, targets):
    X_embedded = TSNE(n_components=2).fit_transform(embedded)
    for t in set(targets):
        idx = targets == t
        plt.scatter(X_embedded[idx, 0], X_embedded[idx, 1], label=t)
    plt.legend(bbox_to_anchor=(1, 1))
    rcParams.update({"figure.autolayout": True})
    plt.tight_layout()
    plt.savefig(str(django_settings.TSNE_IMG_PATH))
    plt.close()


# ── ATTENDANCE DB HELPERS ─────────────────────────────────────────────────────


def update_attendance_in_db_in(present):
    today = datetime.date.today()
    now = datetime.datetime.now()
    for username, is_present in present.items():
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            continue
        qs = Present.objects.filter(user=user, date=today).first()
        if qs is None:
            Present.objects.create(user=user, date=today, present=is_present)
        elif is_present:
            qs.present = True
            qs.save(update_fields=["present"])
        if is_present:
            Time.objects.create(user=user, date=today, time=now, out=False)


def update_attendance_in_db_out(present):
    today = datetime.date.today()
    now = datetime.datetime.now()
    for username, is_present in present.items():
        if not is_present:
            continue
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            continue
        Time.objects.create(user=user, date=today, time=now, out=True)


# ── TIME VALIDITY ─────────────────────────────────────────────────────────────


def check_validity_times(times_all):
    if not times_all.exists():
        return False, 0

    times_in = times_all.filter(out=False)
    times_out = times_all.filter(out=True)
    if times_in.count() != times_out.count():
        return False, 0

    break_hours = 0
    prev_out = True
    prev_time = None

    for obj in times_all:
        if obj.out == prev_out:
            return False, 0
        if not obj.out:  # this is a time-in after a time-out
            if prev_time is not None:
                delta = (obj.time - prev_time).total_seconds() / 3600
                break_hours += delta
        else:
            prev_time = obj.time
        prev_out = obj.out

    return True, break_hours


# ── CHART GENERATORS ──────────────────────────────────────────────────────────


def hours_vs_date_given_employee(present_qs, time_qs, admin=True):
    register_matplotlib_converters()
    df_hours, df_break_hours = [], []

    if present_qs.exists():
        user = present_qs.first().user
        dates = [obj.date for obj in present_qs]
        min_date = min(dates)
        max_date = max(dates)
        leave_dates = _get_approved_leave_dates(user, min_date, max_date)
    else:
        leave_dates = set()

    for obj in present_qs:
        date = obj.date
        obj.is_on_leave = date in leave_dates
        times_in = time_qs.filter(date=date, out=False).order_by("time")
        times_out = time_qs.filter(date=date, out=True).order_by("time")
        times_all = time_qs.filter(date=date).order_by("time")

        obj.time_in = times_in.first().time if times_in.exists() else None
        obj.time_out = times_out.last().time if times_out.exists() else None

        if obj.time_in and obj.time_out:
            hours = (obj.time_out - obj.time_in).total_seconds() / 3600
        else:
            hours = 0
        obj.hours = hours

        valid, break_h = check_validity_times(times_all)
        obj.break_hours = break_h if valid else 0

        df_hours.append(obj.hours)
        df_break_hours.append(obj.break_hours)
        obj.hours = convert_hours_to_hours_mins(obj.hours)
        obj.break_hours = convert_hours_to_hours_mins(obj.break_hours)

    df = read_frame(present_qs)
    df["hours"] = df_hours
    df["break_hours"] = df_break_hours

    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor("#0d1225")
    ax.set_facecolor("#0d1225")
    sns.barplot(data=df, x="date", y="hours", ax=ax, color="#6366f1")
    ax.tick_params(colors="#94a3b8", rotation=45)
    ax.set_xlabel("Date", color="#94a3b8")
    ax.set_ylabel("Hours", color="#94a3b8")
    ax.spines[:].set_color("#1e2035")
    plt.tight_layout()

    if admin:
        out_path = django_settings.GRAPH_DIR / "hours_vs_date" / "1.png"
    else:
        out_path = django_settings.GRAPH_DIR / "employee_login" / "1.png"
    plt.savefig(str(out_path), facecolor="#0d1225")
    plt.close()
    return present_qs


def hours_vs_employee_given_date(present_qs, time_qs):
    register_matplotlib_converters()
    df_hours, df_break_hours, df_usernames = [], [], []

    for obj in present_qs:
        user = obj.user
        obj.is_on_leave = LeaveRequest.objects.filter(
            user=user,
            status="approved",
            start_date__lte=obj.date,
            end_date__gte=obj.date
        ).exists()
        times_in = time_qs.filter(user=user, out=False).order_by("time")
        times_out = time_qs.filter(user=user, out=True).order_by("time")
        times_all = time_qs.filter(user=user).order_by("time")

        obj.time_in = times_in.first().time if times_in.exists() else None
        obj.time_out = times_out.last().time if times_out.exists() else None

        if obj.time_in and obj.time_out:
            hours = (obj.time_out - obj.time_in).total_seconds() / 3600
        else:
            hours = 0
        obj.hours = hours

        valid, break_h = check_validity_times(times_all)
        obj.break_hours = break_h if valid else 0

        df_hours.append(obj.hours)
        df_usernames.append(user.username)
        df_break_hours.append(obj.break_hours)
        obj.hours = convert_hours_to_hours_mins(obj.hours)
        obj.break_hours = convert_hours_to_hours_mins(obj.break_hours)

    df = read_frame(present_qs)
    df["hours"] = df_hours
    df["username"] = df_usernames
    df["break_hours"] = df_break_hours

    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor("#0d1225")
    ax.set_facecolor("#0d1225")
    sns.barplot(data=df, x="username", y="hours", ax=ax, color="#22d3ee")
    ax.tick_params(colors="#94a3b8", rotation=45)
    ax.set_xlabel("Employee", color="#94a3b8")
    ax.set_ylabel("Hours", color="#94a3b8")
    ax.spines[:].set_color("#1e2035")
    plt.tight_layout()

    out_path = django_settings.GRAPH_DIR / "hours_vs_employee" / "1.png"
    plt.savefig(str(out_path), facecolor="#0d1225")
    plt.close()
    return present_qs


def _week_chart(monday, label, out_path):
    str_dates, emp_counts = [], []
    for i in range(5):
        day = monday + datetime.timedelta(days=i)
        str_dates.append(str(day))
        count = Present.objects.filter(date=day, present=True).count()
        emp_counts.append(count)

    df = pd.DataFrame({"date": str_dates, "Employees Present": emp_counts})
    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor("#0d1225")
    ax.set_facecolor("#0d1225")
    sns.lineplot(
        data=df,
        x="date",
        y="Employees Present",
        ax=ax,
        color="#6366f1",
        linewidth=2.5,
        marker="o",
        markersize=7,
    )
    ax.fill_between(df["date"], df["Employees Present"], alpha=0.15, color="#6366f1")
    ax.tick_params(colors="#94a3b8", rotation=30)
    ax.set_xlabel("Date", color="#94a3b8")
    ax.set_ylabel("Employees Present", color="#94a3b8")
    ax.spines[:].set_color("#1e2035")
    plt.tight_layout()
    plt.savefig(str(out_path), facecolor="#0d1225")
    plt.close()


def this_week_emp_count_vs_date():
    today = datetime.date.today()
    monday = today - datetime.timedelta(days=today.weekday())
    _week_chart(monday, "This Week", django_settings.GRAPH_DIR / "this_week" / "1.png")


def last_week_emp_count_vs_date():
    today = datetime.date.today()
    monday_this = today - datetime.timedelta(days=today.weekday())
    monday_last = monday_this - datetime.timedelta(weeks=1)
    _week_chart(
        monday_last, "Last Week", django_settings.GRAPH_DIR / "last_week" / "1.png"
    )


def total_number_employees():
    return User.objects.filter(is_staff=False).count()


def employees_present_today():
    return Present.objects.filter(date=datetime.date.today(), present=True).count()


# ── WEBCAM ATTENDANCE (shared logic) ─────────────────────────────────────────


def _run_attendance_scan(mode="in", username=None):
    """
    Open webcam, detect faces using EMBEDDING DISTANCE (not SVC).
    Only marks attendance for `username`. Any other face is rejected.
    mode: 'in' or 'out'
    Returns dict: {username: True/False}
    """
    import time as _time
    import face_recognition as _fr

    (
        cv2,
        dlib,
        imutils,
        face_utils,
        VideoStream,
        FaceAligner,
        _,
        __,
    ) = _import_cv_libs()
    import face_recognition_models

    if not username:
        raise ValueError("username is required for attendance scan.")

    user_emb_path = django_settings.EMBEDDINGS_DIR / f"{username}.npy"
    if not user_emb_path.exists():
        raise FileNotFoundError(
            f"No face data found for '{username}'. Please capture face photos first."
        )

    # Load all user embeddings (with global cache + encryption support)
    embeddings_dir = django_settings.EMBEDDINGS_DIR
    emb_files = list(embeddings_dir.glob("*.npy"))
    current_hash = _get_embeddings_hash(emb_files)
    global _embeddings_cache

    if _embeddings_cache["last_hash"] == current_hash and _embeddings_cache["vectors_np"] is not None:
        known_names  = _embeddings_cache["names"]
        known_vectors = _embeddings_cache["vectors_np"]
    else:
        known_names_list = []
        known_vectors_list = []
        for emb_file in emb_files:
            uname = emb_file.stem
            try:
                data = _load_decrypted_vector(str(emb_file))   # supports encrypted .npy
                for vec in data:
                    known_names_list.append(uname)
                    known_vectors_list.append(vec)
            except Exception as exc:
                logger.warning("Could not load embeddings for %s: %s", uname, exc)

        if not known_vectors_list:
            raise FileNotFoundError("Embeddings are empty or corrupt. Re-capture face photos.")

        known_vectors_np = np.array(known_vectors_list)
        _embeddings_cache["names"]      = known_names_list
        _embeddings_cache["vectors"]    = known_vectors_list
        _embeddings_cache["vectors_np"] = known_vectors_np
        _embeddings_cache["last_hash"]  = current_hash
        known_names  = known_names_list
        known_vectors = known_vectors_np

    if known_vectors is None or len(known_vectors) == 0:
        raise FileNotFoundError("Embeddings are empty or corrupt. Re-capture face photos.")
    THRESHOLD = 0.45   # distance must be below this to accept

    present = {username: False}
    count   = 0
    start   = None

    detector  = dlib.get_frontal_face_detector()
    predictor = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )
    fa = FaceAligner(predictor, desiredFaceWidth=96)

    vs = VideoStream(src=0).start()
    action_text  = "Time IN" if mode == "in" else "Time OUT"
    window_title = f"{username} — {action_text} — Press Q to finish"

    try:
        while True:
            frame = vs.read()
            if frame is None:
                continue
            frame = imutils.resize(frame, width=800)
            gray  = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detector(gray, 0)

            for face in faces:
                (x, y, w, h) = face_utils.rect_to_bb(face)
                face_aligned  = fa.align(frame, gray, face)
                if face_aligned is None:
                    continue
                frame_rgb     = cv2.cvtColor(face_aligned, cv2.COLOR_BGR2RGB)

                locations = [(0, 96, 96, 0)]
                encodings = _fr.face_encodings(frame_rgb, known_face_locations=locations)

                if not encodings:
                    continue

                incoming  = encodings[0]
                distances = _fr.face_distance(known_vectors, incoming)
                min_idx = np.argmin(distances)
                min_dist = distances[min_idx]
                matched_name = known_names[min_idx]

                if min_dist < THRESHOLD:
                    if matched_name == username:
                        # Correct user detected
                        if start is None:
                            start = _time.time()
                        count += 1
                        confidence = int((1 - min_dist) * 100)
                        label = f"{username} ({confidence}%)"
                        color = (0, 255, 100)
                        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

                        if count >= 3:
                            present[username] = True
                            # Draw final green verified state
                            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                            cv2.putText(
                                frame, "VERIFIED! Recording...",
                                (x + 6, y + h - 6),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 100), 2,
                            )
                            cv2.imshow(window_title, frame)
                            cv2.waitKey(600)  # Brief pause to let user see success feedback
                            break
                    else:
                        # Another user's face detected — reject attendance
                        label = f"Access Denied: {matched_name} detected"
                        color = (0, 0, 255)
                        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 0, 255), 2)
                        count = 0
                        start = None
                else:
                    # No face matches confidently
                    label = "Unknown user"
                    color = (0, 60, 255)
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 60, 255), 2)
                    count = 0
                    start = None

                cv2.putText(
                    frame, label,
                    (x + 6, y + h - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2,
                )

            cv2.imshow(window_title, frame)
            if cv2.waitKey(50) & 0xFF == ord("q"):
                break
    finally:
        vs.stop()
        cv2.destroyAllWindows()

    return present


# ── VIEWS ─────────────────────────────────────────────────────────────────────


def home(request):
    return render(request, "recognition/home.html")


@login_required
def dashboard(request):
    if _is_admin(request.user):
        # Admin: pass live KPI snapshot so the dashboard card counts are accurate
        total_emp    = total_number_employees()
        present_today = employees_present_today()
        context = {
            "total_num_of_emp":  total_emp,
            "emp_present_today": present_today,
            "absent_today":      total_emp - present_today,
            "rate_today":        round((present_today / max(total_emp, 1)) * 100, 1),
            "recent_activity":   _get_recent_activity(5),
        }
        return render(request, "recognition/admin_dashboard.html", context)
    # Employee: compute personal monthly stats
    personal_stats = _get_monthly_stats(request.user)
    today = datetime.date.today()
    last_time = Time.objects.filter(user=request.user, date=today).order_by("-time").first()
    is_timed_in = last_time and not last_time.out
    return render(
        request,
        "recognition/employee_dashboard.html",
        {"personal_stats": personal_stats, "is_timed_in": is_timed_in},
    )


@login_required
def add_photos(request):
    if not _is_admin(request.user):
        return redirect("not-authorised")

    if request.method == "POST":
        form = usernameForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data["username"]
            if username_present(username):
                try:
                    _ensure_dirs()
                    create_dataset(username)
                    messages.success(
                        request,
                        (
                            f'Face dataset created for "{username}". '
                            "You can now train the model."
                        ),
                    )
                except Exception as exc:
                    logger.exception("Dataset creation failed")
                    messages.error(request, f"Error capturing dataset: {exc}")
                return redirect("add-photos")
            else:
                messages.warning(
                    request,
                    "No such username found. Please register the employee first.",
                )
                return redirect("dashboard")
    else:
        form = usernameForm()

    return render(request, "recognition/add_photos.html", {"form": form})


@login_required
def mark_your_attendance(request):
    today = datetime.date.today()
    today_in  = Time.objects.filter(user=request.user, date=today, out=False).exists()
    today_out = Time.objects.filter(user=request.user, date=today, out=True).exists()

    pending_override = None
    if today_in or today_out:
        override = AttendanceOverride.objects.filter(user=request.user, date=today, used=False).first()
        if not override:
            if today_out:
                messages.warning(request, "You have already completed your attendance for today. Contact admin for emergency access.")
            else:
                messages.warning(request, "You have already marked Time In today. Please Time Out first.")
            return redirect("dashboard")
        pending_override = override

    try:
        present = _run_attendance_scan(mode="in", username=request.user.username)
        update_attendance_in_db_in(present)
        marked = [name for name, val in present.items() if val]
        if marked:
            if pending_override:
                pending_override.used = True
                pending_override.used_at = datetime.datetime.now()
                pending_override.save()
            messages.success(request, f'Time-In recorded for: {", ".join(marked)}')
        else:
            messages.warning(request, "Your face was not recognised. Please try again.")
    except FileNotFoundError as exc:
        messages.error(request, str(exc))
    except Exception as exc:
        logger.exception("Attendance scan failed")
        messages.error(request, f"Scan error: {exc}")
    return redirect("dashboard")


@login_required
def mark_your_attendance_out(request):
    today = datetime.date.today()
    count_in  = Time.objects.filter(user=request.user, date=today, out=False).count()
    count_out = Time.objects.filter(user=request.user, date=today, out=True).count()

    if count_in == 0:
        messages.warning(request, "You haven't marked Time In today.")
        return redirect("dashboard")

    pending_override = None
    if count_out >= count_in:
        override = AttendanceOverride.objects.filter(user=request.user, date=today, used=False).first()
        if not override:
            messages.warning(request, "You have already marked Time Out for today. Contact admin for emergency access.")
            return redirect("dashboard")
        pending_override = override

    try:
        present = _run_attendance_scan(mode="out", username=request.user.username)
        update_attendance_in_db_out(present)
        marked = [name for name, val in present.items() if val]
        if marked:
            if pending_override:
                pending_override.used = True
                pending_override.used_at = datetime.datetime.now()
                pending_override.save()
            messages.success(request, f'Time-Out recorded for: {", ".join(marked)}')
        else:
            messages.warning(request, "Your face was not recognised. Please try again.")
    except FileNotFoundError as exc:
        messages.error(request, str(exc))
    except Exception as exc:
        logger.exception("Attendance scan failed")
        messages.error(request, f"Scan error: {exc}")
    return redirect("dashboard")


@login_required
def grant_attendance_override(request):
    """Admin-only: grant or revoke an emergency attendance override for an employee."""
    if not _is_admin(request.user):
        return redirect("not-authorised")

    today = datetime.date.today()

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "grant":
            username = request.POST.get("username", "").strip()
            if not username:
                messages.warning(request, "Please select an employee.")
                return redirect("grant-override")
            try:
                employee = User.objects.get(username=username)
            except User.DoesNotExist:
                messages.warning(request, f"Employee '{username}' not found.")
                return redirect("grant-override")
            if _is_admin(employee):
                messages.warning(request, "Cannot grant override to admin accounts.")
                return redirect("grant-override")
            _, created = AttendanceOverride.objects.get_or_create(
                user=employee, date=today,
                defaults={"granted_by": request.user},
            )
            if created:
                messages.success(
                    request,
                    f"Emergency override granted to {employee.username}. "
                    f"They can now perform one additional attendance action today."
                )
            else:
                messages.warning(
                    request,
                    f"{employee.username} already has an active override for today."
                )
            return redirect("grant-override")

        elif action == "revoke":
            override_id = request.POST.get("override_id")
            try:
                override = AttendanceOverride.objects.get(id=override_id, used=False)
                emp_name = override.user.username
                override.delete()
                messages.success(request, f"Override for {emp_name} has been revoked.")
            except AttendanceOverride.DoesNotExist:
                messages.warning(request, "Override not found or already used.")
            return redirect("grant-override")

    active_overrides = (
        AttendanceOverride.objects
        .filter(date=today, used=False)
        .select_related("user", "granted_by")
        .order_by("-id")
    )
    employees = (
        User.objects
        .filter(is_staff=False)
        .exclude(username="admin")
        .order_by("username")
    )
    return render(request, "recognition/grant_override.html", {
        "active_overrides": active_overrides,
        "employees": employees,
        "today": today,
    })


@login_required
def train(request):
    """
    Kick off training in a background thread and return immediately.
    The browser polls /api/train_status/ for progress updates.
    """
    if not _is_admin(request.user):
        return redirect("not-authorised")

    if request.method == "POST":
        with _training_lock:
            if _training_status["state"] == "running":
                return JsonResponse({"started": False, "message": "Training already in progress."})
            _training_status.update({
                "state": "running",
                "progress": 0,
                "processed": 0,
                "total": 0,
                "message": "Counting images…",
                "result": "",
            })

        t = threading.Thread(target=_run_training_background, daemon=True)
        t.start()
        return JsonResponse({"started": True, "message": "Training started in background."})

    return render(request, "recognition/train.html")


def _run_training_background():
    """
    Hybrid training: loads pre-computed embeddings (new fast system) PLUS
    falls back to encoding raw images from training_dataset/ for any person
    who hasn't been re-captured yet (e.g. old 'nevil' data).
    Once everyone is re-captured, training is < 2 seconds every time.
    """
    import face_recognition as _fr
    from PIL import Image as _PILImage

    embeddings_dir  = django_settings.EMBEDDINGS_DIR
    training_dir    = django_settings.TRAINING_DATASET_DIR
    SUPPORTED       = (".jpg", ".jpeg", ".png", ".bmp")

    _ensure_dirs()

    # ── Step 1: Load pre-computed .npy embeddings (new system) ─────────────
    with _training_lock:
        _training_status["message"] = "Loading pre-computed embeddings…"
        _training_status["progress"] = 5

    X, y = [], []
    covered_users = set()   # persons already handled by .npy files

    emb_files = list(embeddings_dir.glob("*.npy"))
    total_emb = len(emb_files)

    for idx, emb_file in enumerate(emb_files, 1):
        username = emb_file.stem
        try:
            data = _load_decrypted_vector(str(emb_file))  # (N, 128)
            for vec in data:
                X.append(vec)
                y.append(username)
            covered_users.add(username)
            logger.info("Loaded %d pre-computed embeddings for %s", len(data), username)
        except Exception as exc:
            logger.warning("Skipping corrupt embeddings for %s: %s", username, exc)

        with _training_lock:
            _training_status["processed"] = idx
            _training_status["total"] = total_emb
            _training_status["progress"] = 5 + int((idx / max(total_emb, 1)) * 30)
            _training_status["message"] = f"Loaded embeddings: {username} ({idx}/{total_emb})"

    # ── Step 2: Fallback — encode raw images for persons NOT yet re-captured ─
    legacy_persons = []
    if training_dir.exists():
        for person_name in os.listdir(str(training_dir)):
            person_dir = training_dir / person_name
            if not person_dir.is_dir():
                continue
            if person_name in covered_users:
                continue  # already have fast embeddings for this person
            imgs = [f for f in os.listdir(str(person_dir)) if f.lower().endswith(SUPPORTED)]
            if imgs:
                legacy_persons.append((person_name, person_dir, imgs))

    if legacy_persons:
        with _training_lock:
            _training_status["message"] = f"Encoding legacy images for {len(legacy_persons)} person(s)…"

        # Count total legacy images
        total_legacy = sum(len(imgs) for _, _, imgs in legacy_persons)
        processed_legacy = 0

        for person_name, person_dir, imgs in legacy_persons:
            person_encodings = []
            for img_file in sorted(imgs):
                img_path = str(person_dir / img_file)
                try:
                    pil_img = _PILImage.open(img_path).convert("RGB")
                    arr = np.array(pil_img)
                    locs = _fr.face_locations(arr, model="hog")
                    if not locs:
                        locs = [(0, arr.shape[1], arr.shape[0], 0)]
                    encs = _fr.face_encodings(arr, known_face_locations=locs)
                    if encs:
                        X.append(encs[0])
                        y.append(person_name)
                        person_encodings.append(encs[0])
                except Exception as exc:
                    logger.debug("Skipping legacy image %s: %s", img_path, exc)

                processed_legacy += 1
                with _training_lock:
                    _training_status["progress"] = 35 + int((processed_legacy / max(total_legacy, 1)) * 30)
                    _training_status["message"] = (
                        f"Encoding legacy images: {person_name} "
                        f"({processed_legacy}/{total_legacy})"
                    )

            # Cache the embeddings so future training is instant for this person too
            if person_encodings:
                emb_path = embeddings_dir / f"{person_name}.npy"
                _save_encrypted_vector(str(emb_path), np.array(person_encodings))
                logger.info("Cached %d embeddings for legacy user %s", len(person_encodings), person_name)

    # ── Validate we have enough data ────────────────────────────────────────
    unique_people = set(y)
    if len(unique_people) < 2:
        with _training_lock:
            _training_status.update({
                "state": "error",
                "message": (
                    f"Only {len(unique_people)} person(s) found "
                    f"({', '.join(unique_people) if unique_people else 'none'}). "
                    "Need face data for at least 2 different employees. "
                    "Go to Add Face Photos and capture for all employees."
                ),
            })
        return

    # ── Step 3: Fit SVM — very fast even with hundreds of embeddings ─────────
    with _training_lock:
        _training_status["progress"] = 70
        _training_status["message"] = (
            f"Fitting SVM on {len(X)} embeddings "
            f"({len(unique_people)} people: {', '.join(sorted(unique_people))})…"
        )

    try:
        targets  = np.array(y)
        encoder  = LabelEncoder()
        encoder.fit(y)
        y_encoded = encoder.transform(y)
        X_arr    = np.array(X)

        np.save(str(django_settings.CLASSES_PATH), encoder.classes_)

        svc = SVC(kernel="linear", probability=True)
        svc.fit(X_arr, y_encoded)

        with open(str(django_settings.SVC_MODEL_PATH), "wb") as f:
            pickle.dump(svc, f)

    except Exception as exc:
        logger.exception("SVM fit failed")
        with _training_lock:
            _training_status.update({"state": "error", "message": f"SVM training failed: {exc}"})
        return

    # ── Step 4: t-SNE visualisation ──────────────────────────────────────────
    with _training_lock:
        _training_status["progress"] = 92
        _training_status["message"] = "Generating t-SNE visualisation…"

    try:
        visualize_data(X_arr, targets)
    except Exception:
        logger.warning("t-SNE skipped — need more varied data")

    # ── Done ─────────────────────────────────────────────────────────────────
    with _training_lock:
        _training_status.update({
            "state": "done",
            "progress": 100,
            "message": "Training complete!",
            "result": (
                f"SVM trained on {len(X)} embeddings across "
                f"{len(unique_people)} employees: {', '.join(sorted(unique_people))}"
            ),
        })
    logger.info("Training done: %d embeddings, %d people", len(X), len(unique_people))


@login_required
def train_status_api(request):
    """GET /api/train_status/ — returns current training state as JSON."""
    with _training_lock:
        status = dict(_training_status)
    return JsonResponse(status)


@login_required
def not_authorised(request):
    return render(request, "recognition/not_authorised.html")


# ── ANALYTICS HELPERS (Python backend) ───────────────────────────────────────


def _get_week_chart_data(monday):
    """Return (labels, counts) lists for a Mon–Fri week, used by Chart.js."""
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    labels, counts = [], []
    for i in range(7):
        day = monday + datetime.timedelta(days=i)
        day_label = day_names[day.weekday()]
        count = Present.objects.filter(date=day, present=True).count()
        labels.append(f"{day_label} {day.strftime('%d/%m')}")
        counts.append(count)
    return labels, counts


def _build_weekly_chart_context():
    """Build this-week & last-week chart data for Chart.js (returned as lists)."""
    today = datetime.date.today()
    monday_this = today - datetime.timedelta(days=today.weekday())
    monday_last = monday_this - datetime.timedelta(weeks=1)
    this_labels, this_counts = _get_week_chart_data(monday_this)
    last_labels, last_counts = _get_week_chart_data(monday_last)
    return {
        "chart_this_labels": this_labels,
        "chart_this_counts": this_counts,
        "chart_last_labels": last_labels,
        "chart_last_counts": last_counts,
    }


def _get_approved_leave_dates(user, start_date, end_date):
    """Return a set of datetime.date objects for which the user had approved leave."""
    leaves = LeaveRequest.objects.filter(
        user=user,
        status="approved",
        start_date__lte=end_date,
        end_date__gte=start_date
    )
    leave_dates = set()
    for l in leaves:
        cur = max(l.start_date, start_date)
        lim = min(l.end_date, end_date)
        while cur <= lim:
            leave_dates.add(cur)
            cur += datetime.timedelta(days=1)
    return leave_dates


def _get_monthly_stats(user, today=None):
    """
    Return a dict of personal stats for a given employee for the current month.
    Pure Python / Django ORM — no external libs.
    """
    if today is None:
        today = datetime.date.today()
    month_start = today.replace(day=1)

    present_qs = Present.objects.filter(
        user=user, date__gte=month_start, date__lte=today, present=True
    )
    days_present = present_qs.count()

    # Get approved leave dates for this month
    leave_dates = _get_approved_leave_dates(user, month_start, today)

    # Total working days this month (Mon–Fri only, excluding approved leave days)
    total_working = 0
    cur = month_start
    while cur <= today:
        if cur.weekday() < 5:
            if cur not in leave_dates:
                total_working += 1
        cur += datetime.timedelta(days=1)

    # Hours worked this week
    monday_this = today - datetime.timedelta(days=today.weekday())
    time_qs_week = Time.objects.filter(
        user=user, date__gte=monday_this, date__lte=today
    ).order_by("date", "time")
    hours_this_week = 0.0
    for day_offset in range(7):
        day = monday_this + datetime.timedelta(days=day_offset)
        tin = time_qs_week.filter(date=day, out=False).first()
        tout = time_qs_week.filter(date=day, out=True).last()
        if tin and tout:
            hours_this_week += (tout.time - tin.time).total_seconds() / 3600

    # Consecutive attendance streak (counting backward, max 365 days)
    streak = 0
    is_present_today = Present.objects.filter(user=user, date=today, present=True).exists()
    if is_present_today:
        check_day = today
    else:
        # Start checking from yesterday, skipping weekends
        check_day = today - datetime.timedelta(days=1)
        while check_day.weekday() >= 5:
            check_day -= datetime.timedelta(days=1)

    cutoff = today - datetime.timedelta(days=365)
    while check_day >= cutoff:
        if check_day.weekday() >= 5:          # skip weekends
            check_day -= datetime.timedelta(days=1)
            continue
        # Approved leave preserves the streak (skip checking but do not count as present day)
        if LeaveRequest.objects.filter(user=user, status="approved", start_date__lte=check_day, end_date__gte=check_day).exists():
            check_day -= datetime.timedelta(days=1)
            continue
        if Present.objects.filter(user=user, date=check_day, present=True).exists():
            streak += 1
            check_day -= datetime.timedelta(days=1)
        else:
            break

    # Last scan time
    last_time_obj = Time.objects.filter(user=user).order_by("-time").first()
    last_scan = last_time_obj.time.strftime("%d %b %Y, %I:%M %p") if last_time_obj else "Never"

    # Attendance rate this month
    rate = round((days_present / max(total_working, 1)) * 100, 1)

    return {
        "days_present_month": days_present,
        "total_working_days": total_working,
        "hours_this_week": round(hours_this_week, 1),
        "attendance_streak": streak,
        "last_scan": last_scan,
        "attendance_rate_month": rate,
    }



def _get_recent_activity(limit=6):
    """
    Return latest attendance events (time-in/out) for the admin activity feed.
    Returns a list of dicts with: username, action, timestamp.
    """
    recent = Time.objects.select_related("user").order_by("-time")[:limit]
    feed = []
    for t in recent:
        feed.append({
            "username":  t.user.username,
            "action":    "Time Out" if t.out else "Time In",
            "timestamp": t.time.strftime("%d %b, %I:%M %p") if t.time else "—",
            "is_out":    t.out,
        })
    return feed


def _get_top_performers(n=5):
    """
    Return employees with the highest attendance rate this month.
    Pure Python + ORM — computes rate for every non-staff user.
    """
    today = datetime.date.today()
    month_start = today.replace(day=1)

    # Count working days so far this month
    total_working = 0
    cur = month_start
    while cur <= today:
        if cur.weekday() < 5:
            total_working += 1
        cur += datetime.timedelta(days=1)

    employees = User.objects.filter(is_staff=False)
    performers = []
    for emp in employees:
        days_present = Present.objects.filter(
            user=emp, date__gte=month_start, date__lte=today, present=True
        ).count()
        rate = round((days_present / max(total_working, 1)) * 100, 1)
        performers.append({
            "username":    emp.username,
            "days_present": days_present,
            "rate":        rate,
        })
    # Sort descending by rate
    performers.sort(key=lambda x: x["rate"], reverse=True)
    return performers[:n]


def _get_date_report_context(present_qs, time_qs):
    """
    Enrich present_qs objects with time_in/time_out/hours,
    and return chart data lists for Chart.js donut and bar.
    """
    all_users = User.objects.filter(is_staff=False)
    total_emp = all_users.count()
    present_count = present_qs.filter(present=True).count()
    absent_count = total_emp - present_count

    # Build employee avatar list for grid view
    report_date = present_qs.first().date if present_qs.exists() else None
    employee_grid = []
    for emp in all_users:
        is_present = present_qs.filter(user=emp, present=True).exists()
        is_on_leave = False
        if report_date:
            is_on_leave = LeaveRequest.objects.filter(
                user=emp,
                status="approved",
                start_date__lte=report_date,
                end_date__gte=report_date
            ).exists()
        employee_grid.append({
            "username": emp.username,
            "is_present": is_present,
            "is_on_leave": is_on_leave,
        })

    # Bar chart: hours per employee
    bar_labels, bar_data = [], []
    for obj in present_qs:
        user = obj.user
        times_in = time_qs.filter(user=user, out=False).first()
        times_out = time_qs.filter(user=user, out=True).last()
        if times_in and times_out:
            hrs = round((times_out.time - times_in.time).total_seconds() / 3600, 2)
        else:
            hrs = 0
        bar_labels.append(user.username)
        bar_data.append(hrs)

    return {
        "present_count": present_count,
        "absent_count":  absent_count,
        "employee_grid": employee_grid,
        "bar_labels":    bar_labels,
        "bar_data":      bar_data,
    }


def _get_employee_report_context(present_qs, time_qs):
    """
    Compute summary stats and Chart.js data for the by-employee report.
    Returns: total_present, total_hours_raw, avg_hours, chart_labels, chart_data.
    """
    total_present = 0
    total_hours_raw = 0.0
    chart_labels, chart_data = [], []

    for obj in present_qs:
        date = obj.date
        tin = time_qs.filter(date=date, out=False).order_by("time").first()
        tout = time_qs.filter(date=date, out=True).order_by("time").last()
        if tin and tout:
            hrs = round((tout.time - tin.time).total_seconds() / 3600, 2)
        else:
            hrs = 0.0
        chart_labels.append(str(date))
        chart_data.append(hrs)
        if obj.present:
            total_present += 1
            total_hours_raw += hrs

    count = len(chart_labels)
    avg_hours = round(total_hours_raw / max(total_present, 1), 2)

    return {
        "total_present":  total_present,
        "total_absent":   count - total_present,
        "total_hours":    round(total_hours_raw, 2),
        "avg_hours":      avg_hours,
        "chart_labels":   chart_labels,
        "chart_data":     chart_data,
    }


def _get_my_report_context(present_qs, time_qs):
    """Same as _get_employee_report_context but for the self-service employee view."""
    return _get_employee_report_context(present_qs, time_qs)


# ── VIEWS (REPORTS & DASHBOARDS) ─────────────────────────────────────────────


@login_required
def view_attendance_home(request):
    """Admin overview: KPI cards + Chart.js weekly trend + donut + top performers."""
    if not _is_admin(request.user):
        return redirect("not-authorised")
    _ensure_dirs()

    today = datetime.date.today()
    total_emp = total_number_employees()
    present_today = employees_present_today()
    absent_today = total_emp - present_today
    rate_today = round((present_today / max(total_emp, 1)) * 100, 1)

    weekly_ctx = _build_weekly_chart_context()
    top_performers = _get_top_performers(5)
    recent_activity = _get_recent_activity(6)

    context = {
        # Legacy keys kept for template safety
        "total_num_of_emp":  total_emp,
        "emp_present_today": present_today,
        # New rich context
        "absent_today":      absent_today,
        "rate_today":        rate_today,
        "today_str":         today.strftime("%A, %d %B %Y"),
        "top_performers":    top_performers,
        "recent_activity":   recent_activity,
        **weekly_ctx,
    }
    return render(request, "recognition/view_attendance_home.html", context)


@login_required
def view_attendance_date(request):
    """By-date report: enriched with donut chart data, employee grid, bar chart."""
    if not _is_admin(request.user):
        return redirect("not-authorised")
    qs = None
    extra_ctx = {}
    form = DateForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        date = form.cleaned_data["date"]
        time_qs = Time.objects.filter(date=date).order_by("time")
        present_qs = Present.objects.filter(date=date)
        if time_qs.exists() or present_qs.exists():
            _ensure_dirs()
            qs = hours_vs_employee_given_date(present_qs, time_qs)
            extra_ctx = _get_date_report_context(present_qs, time_qs)
            extra_ctx["selected_date"] = date.strftime("%A, %d %B %Y")
        else:
            messages.warning(request, "No records found for the selected date.")
            return redirect("view-attendance-date")

    return render(
        request,
        "recognition/view_attendance_date.html",
        {"form": form, "qs": qs, **extra_ctx},
    )


@login_required
def view_attendance_employee(request):
    """By-employee report: summary cards + Chart.js bar chart + color-coded table."""
    if not _is_admin(request.user):
        return redirect("not-authorised")
    qs = None
    extra_ctx = {}
    form = UsernameAndDateForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        username = form.cleaned_data["username"]
        date_from = form.cleaned_data["date_from"]
        date_to = form.cleaned_data["date_to"]

        if not username_present(username):
            messages.warning(request, "No such username found.")
            return redirect("view-attendance-employee")

        if date_to < date_from:
            messages.warning(
                request, 'Invalid date range: "To" date must be after "From" date.'
            )
            return redirect("view-attendance-employee")

        user = User.objects.get(username=username)
        time_qs = Time.objects.filter(
            user=user, date__gte=date_from, date__lte=date_to
        ).order_by("date", "time")
        present_qs = Present.objects.filter(
            user=user, date__gte=date_from, date__lte=date_to
        ).order_by("date")

        if time_qs.exists() or present_qs.exists():
            _ensure_dirs()
            qs = hours_vs_date_given_employee(present_qs, time_qs, admin=True)
            extra_ctx = _get_employee_report_context(present_qs, time_qs)
            extra_ctx["queried_username"] = username
            extra_ctx["date_range"] = f"{date_from.strftime('%d %b')} – {date_to.strftime('%d %b %Y')}"
        else:
            messages.warning(request, "No records found for the selected duration.")
            return redirect("view-attendance-employee")

    return render(
        request,
        "recognition/view_attendance_employee.html",
        {"form": form, "qs": qs, **extra_ctx},
    )


@login_required
def view_my_attendance_employee_login(request):
    """Employee self-service: personal stats + Chart.js bar chart of hours."""
    if _is_admin(request.user):
        return redirect("not-authorised")
    qs = None
    extra_ctx = {}
    form = DateForm_2(request.POST or None)

    # Always show personal monthly stats in sidebar strip
    personal_stats = _get_monthly_stats(request.user)

    if request.method == "POST" and form.is_valid():
        date_from = form.cleaned_data["date_from"]
        date_to = form.cleaned_data["date_to"]

        if date_to < date_from:
            messages.warning(
                request, 'Invalid date range: "To" date must be after "From" date.'
            )
            return redirect("view-my-attendance-employee-login")

        u = request.user
        time_qs = Time.objects.filter(
            user=u, date__gte=date_from, date__lte=date_to
        ).order_by("date", "time")
        present_qs = Present.objects.filter(
            user=u, date__gte=date_from, date__lte=date_to
        ).order_by("date")

        if time_qs.exists() or present_qs.exists():
            _ensure_dirs()
            qs = hours_vs_date_given_employee(present_qs, time_qs, admin=False)
            extra_ctx = _get_my_report_context(present_qs, time_qs)
            extra_ctx["date_range"] = f"{date_from.strftime('%d %b')} – {date_to.strftime('%d %b %Y')}"
        else:
            messages.warning(request, "No records found for the selected duration.")
            return redirect("view-my-attendance-employee-login")

    today = datetime.date.today()
    last_time = Time.objects.filter(user=request.user, date=today).order_by("-time").first()
    is_timed_in = last_time and not last_time.out
    return render(
        request,
        "recognition/view_my_attendance_employee_login.html",
        {
            "form": form,
            "qs": qs,
            "personal_stats": personal_stats,
            "is_timed_in": is_timed_in,
            **extra_ctx,
        },
    )


@login_required
def view_attendance_month(request):
    """By-month report: summary of present days, rates, and total hours worked for all employees in a chosen month."""
    if not _is_admin(request.user):
        return redirect("not-authorised")

    import calendar
    form = MonthForm(request.POST or None)
    month_data = []

    # Chart data
    bar_labels = []
    bar_hours = []
    bar_rates = []

    donut_labels = ["Excellent (>=90%)", "Good (70-89%)", "Poor (<70%)"]
    donut_data = [0, 0, 0]  # [Excellent, Good, Poor]

    selected_month_name = ""
    selected_year = None

    if request.method == "POST" and form.is_valid():
        month = int(form.cleaned_data["month"])
        year = int(form.cleaned_data["year"])
        selected_month_name = calendar.month_name[month]
        selected_year = year

        # Compute working days in month
        working_days = []
        num_days = calendar.monthrange(year, month)[1]
        for day in range(1, num_days + 1):
            d = datetime.date(year, month, day)
            if d.weekday() < 5:  # Mon-Fri
                working_days.append(d)

        total_working_days = len(working_days)

        if total_working_days > 0:
            month_start = datetime.date(year, month, 1)
            month_end = datetime.date(year, month, num_days)

            # Check if any records exist for this month
            has_present = Present.objects.filter(date__gte=month_start, date__lte=month_end).exists()
            has_time = Time.objects.filter(date__gte=month_start, date__lte=month_end).exists()

            if not (has_present or has_time):
                messages.warning(request, "No records found for the selected month.")
                employees = []
            else:
                employees = User.objects.filter(is_staff=False).order_by("username")
            for emp in employees:
                # Count days present
                present_days = Present.objects.filter(
                    user=emp,
                    date__gte=month_start,
                    date__lte=month_end,
                    present=True
                ).count()

                # Calculate attendance rate
                rate = round((present_days / total_working_days) * 100, 1)

                # Calculate total hours worked
                total_hours = 0.0
                time_qs = Time.objects.filter(
                    user=emp,
                    date__gte=month_start,
                    date__lte=month_end
                ).order_by("date", "time")

                # Group by date to calculate hours per day
                from collections import defaultdict
                times_by_date = defaultdict(list)
                for t in time_qs:
                    times_by_date[t.date].append(t)

                for date_key, day_times in times_by_date.items():
                    times_in = [t for t in day_times if not t.out]
                    times_out = [t for t in day_times if t.out]
                    if times_in and times_out:
                        first_in = times_in[0]
                        last_out = times_out[-1]
                        daily_hours = (last_out.time - first_in.time).total_seconds() / 3600
                        total_hours += daily_hours

                total_hours = round(total_hours, 2)
                avg_hours = round(total_hours / max(present_days, 1), 2)

                # Categorize rating
                if rate >= 90:
                    rating = "Excellent"
                    donut_data[0] += 1
                elif rate >= 70:
                    rating = "Good"
                    donut_data[1] += 1
                else:
                    rating = "Poor"
                    donut_data[2] += 1

                month_data.append({
                    "employee": emp,
                    "days_present": present_days,
                    "total_working_days": total_working_days,
                    "rate": rate,
                    "total_hours": total_hours,
                    "avg_hours": avg_hours,
                    "rating": rating,
                })

                bar_labels.append(emp.username)
                bar_hours.append(total_hours)
                bar_rates.append(rate)

    context = {
        "form": form,
        "month_data": month_data,
        "selected_month_name": selected_month_name,
        "selected_year": selected_year,
        # Chart.js serializations
        "bar_labels_json": json.dumps(bar_labels),
        "bar_hours_json": json.dumps(bar_hours),
        "bar_rates_json": json.dumps(bar_rates),
        "donut_data_json": json.dumps(donut_data),
        "donut_labels_json": json.dumps(donut_labels),
    }
    return render(request, "recognition/view_attendance_month.html", context)


@login_required
def my_monthly_performance(request):
    """Employee self-service: detailed daily logs, stats, and Chart.js bar chart for a selected month."""
    if _is_admin(request.user):
        return redirect("not-authorised")

    import calendar
    form = MonthForm(request.POST or None)

    selected_month_name = ""
    selected_year = None
    days_data = []

    # Stats metrics
    total_working_days = 0
    days_present = 0
    total_hours = 0.0
    avg_hours = 0.0
    rate = 0.0
    rating = "—"

    # Chart.js serializations
    chart_labels = []
    chart_hours = []

    # Get this user's monthly summary stats to populate the sidebar strip
    personal_stats = _get_monthly_stats(request.user)

    if request.method == "POST" and form.is_valid():
        month = int(form.cleaned_data["month"])
        year = int(form.cleaned_data["year"])
        selected_month_name = calendar.month_name[month]
        selected_year = year

        num_days = calendar.monthrange(year, month)[1]
        month_start = datetime.date(year, month, 1)
        month_end = datetime.date(year, month, num_days)
        today = datetime.date.today()

        # Compute working days in month (Mon-Fri)
        working_days = []
        for day in range(1, num_days + 1):
            d = datetime.date(year, month, day)
            if d.weekday() < 5:
                working_days.append(d)

        leave_dates = _get_approved_leave_dates(request.user, month_start, month_end)

        # Working days up to today (excluding approved leave days to avoid penalizing employee)
        working_days_so_far = [d for d in working_days if d <= today and d not in leave_dates]
        total_working_days = len(working_days_so_far)

        # Check if any records exist for this user in this month
        has_present = Present.objects.filter(user=request.user, date__gte=month_start, date__lte=month_end).exists()
        has_time = Time.objects.filter(user=request.user, date__gte=month_start, date__lte=month_end).exists()

        if not (has_present or has_time):
            messages.warning(request, "No records found for the selected month.")
            working_days = []

        # Load Present and Time records
        present_dict = {
            p.date: p.present
            for p in Present.objects.filter(
                user=request.user, date__gte=month_start, date__lte=month_end
            )
        }
        time_qs = Time.objects.filter(
            user=request.user, date__gte=month_start, date__lte=month_end
        ).order_by("date", "time")

        from collections import defaultdict
        times_by_date = defaultdict(list)
        for t in time_qs:
            times_by_date[t.date].append(t)

        for d in working_days:
            is_present = present_dict.get(d, False)
            day_times = times_by_date[d]

            hours = 0.0
            time_in = None
            time_out = None

            times_in_list = [t for t in day_times if not t.out]
            times_out_list = [t for t in day_times if t.out]

            if times_in_list and times_out_list:
                time_in = times_in_list[0].time
                time_out = times_out_list[-1].time
                hours = (time_out - time_in).total_seconds() / 3600

            if is_present:
                days_present += 1
                total_hours += hours

            if is_present:
                status_str = "Present"
            elif d in leave_dates:
                status_str = "On Leave"
            else:
                status_str = "Absent" if d <= today else "Upcoming"

            days_data.append({
                "date": d,
                "status": status_str,
                "time_in": time_in,
                "time_out": time_out,
                "hours": round(hours, 2),
            })

            if d <= today:
                chart_labels.append(d.strftime("%d %b"))
                chart_hours.append(round(hours, 2))

        rate = round((days_present / max(total_working_days, 1)) * 100, 1)
        avg_hours = round(total_hours / max(days_present, 1), 2)
        total_hours = round(total_hours, 2)

        if rate >= 90:
            rating = "Excellent"
        elif rate >= 70:
            rating = "Good"
        else:
            rating = "Poor"

    # Enforce clock state check for the sidebar
    today = datetime.date.today()
    last_time = Time.objects.filter(user=request.user, date=today).order_by("-time").first()
    is_timed_in = last_time and not last_time.out

    context = {
        "form": form,
        "selected_month_name": selected_month_name,
        "selected_year": selected_year,
        "days_data": days_data,
        "total_working_days": total_working_days,
        "days_present": days_present,
        "total_hours": total_hours,
        "avg_hours": avg_hours,
        "rate": rate,
        "rating": rating,
        "personal_stats": personal_stats,
        "is_timed_in": is_timed_in,
        "chart_labels_json": json.dumps(chart_labels),
        "chart_hours_json": json.dumps(chart_hours),
    }
    return render(request, "recognition/my_monthly_performance.html", context)


# ── BROWSER-BASED FACE CAPTURE API ───────────────────────────────────────────

CAPTURE_TARGET = 5   # Only 5 photos needed — encoded immediately as 128-dim vectors


@login_required
def capture_frame_api(request):
    """
    POST /api/capture_frame/
    Modern approach: receives a base64 JPEG, immediately runs face_recognition
    to produce a 128-dim embedding, and appends it to the user's .npy file.
    No raw image storage — encode once, train instantly.
    Returns JSON: { "captured": N, "total": 5, "done": bool, "face_found": bool }
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    if not _is_admin(request.user):
        return JsonResponse({"error": "Not authorised"}, status=403)

    try:
        body = json.loads(request.body)
        username = body.get("username", "").strip()
        image_data = body.get("image", "")
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    if not username or not image_data:
        return JsonResponse({"error": "username and image are required"}, status=400)

    if not username_present(username):
        return JsonResponse({"error": f'User "{username}" not found. Register first.'}, status=404)

    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    try:
        img_bytes = base64.b64decode(image_data)
    except Exception:
        return JsonResponse({"error": "Invalid base64 image data"}, status=400)

    # ── Immediately encode the face — no raw image saved ────────────────────
    try:
        import io as _io
        import face_recognition as _fr
        from PIL import Image as _PILImage

        pil_img = _PILImage.open(_io.BytesIO(img_bytes)).convert("RGB")
        frame_rgb = np.array(pil_img)
        locations = _fr.face_locations(frame_rgb, model="hog")
        encodings = _fr.face_encodings(frame_rgb, known_face_locations=locations)
    except Exception as exc:
        logger.warning("Face encoding failed during capture: %s", exc)
        return JsonResponse({"error": f"Encoding error: {exc}"}, status=500)

    if not encodings:
        # No face detected in this frame — tell browser to retry
        return JsonResponse({"face_found": False, "captured": _count_embeddings(username), "total": CAPTURE_TARGET, "done": False})

    # ── Append the 128-dim vector to the user's embeddings file ─────────────
    _ensure_dirs()
    emb_path = django_settings.EMBEDDINGS_DIR / f"{username}.npy"

    if emb_path.exists():
        existing = _load_decrypted_vector(str(emb_path))
        new_data = np.vstack([existing, encodings[0].reshape(1, 128)])
    else:
        new_data = np.array([encodings[0]])

    captured = len(new_data)
    if captured > CAPTURE_TARGET:
        return JsonResponse({"face_found": True, "captured": CAPTURE_TARGET, "total": CAPTURE_TARGET, "done": True})

    _save_encrypted_vector(str(emb_path), new_data)
    done = captured >= CAPTURE_TARGET
    logger.info("Embedding %d/%d captured for %s", captured, CAPTURE_TARGET, username)

    # ── Auto-train when capture is complete ──────────────────────────────────
    if done:
        with _training_lock:
            already_running = _training_status.get("state") == "running"
        if not already_running:
            logger.info("Auto-training triggered after capture for %s", username)
            with _training_lock:
                _training_status.update({
                    "state":     "running",
                    "progress":  0,
                    "processed": 0,
                    "total":     0,
                    "message":   f"Auto-training started after capturing {username}…",
                    "result":    "",
                })
            t = threading.Thread(target=_run_training_background, daemon=True)
            t.start()

    return JsonResponse({
        "face_found": True,
        "captured":   captured,
        "total":      CAPTURE_TARGET,
        "done":       done,
        "auto_train": done,   # tells frontend training has been kicked off
    })


def _count_embeddings(username):
    """Return how many embeddings are stored for a user."""
    emb_path = django_settings.EMBEDDINGS_DIR / f"{username}.npy"
    if not emb_path.exists():
        return 0
    try:
        return len(_load_decrypted_vector(str(emb_path)))
    except Exception:
        return 0


@login_required
def delete_face_data_api(request):
    """
    POST /api/delete_face_data/
    Clears stored embeddings for a username so a fresh capture session can start.
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    if not _is_admin(request.user):
        return JsonResponse({"error": "Not authorised"}, status=403)

    try:
        body = json.loads(request.body)
        username = body.get("username", "").strip()
    except Exception:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    if not username:
        return JsonResponse({"error": "username required"}, status=400)

    _ensure_dirs()
    emb_path = django_settings.EMBEDDINGS_DIR / f"{username}.npy"
    if emb_path.exists():
        emb_path.unlink()
        logger.info("Cleared embeddings for %s", username)

    return JsonResponse({"cleared": True, "username": username})


# In-memory cache for loaded decrypted embeddings to avoid decryption/file-IO overhead on every frame scan request.
_embeddings_cache = {
    "names": [],
    "vectors": [],
    "vectors_np": None,
    "last_hash": None
}

def _get_embeddings_hash(emb_files):
    val = 0.0
    for f in emb_files:
        try:
            stat = f.stat()
            val += stat.st_mtime + stat.st_size
        except Exception:
            pass
    return val


@login_required
def scan_attendance_api(request):
    """
    POST /api/scan_attendance/
    Receives a base64-encoded JPEG from the browser camera.

    Uses DIRECT EMBEDDING DISTANCE (like Apple Face ID) — no SVM/training needed.
    Loads all .npy embedding files, finds the closest match by L2 distance,
    accepts if distance < THRESHOLD (0.50).

    Works with ANY number of people including just 1.
    Returns JSON: { "name": str, "confidence": float, "marked": bool, "mode": str }
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        body = json.loads(request.body)
        image_data = body.get("image", "")
        mode = body.get("mode", "in")   # "in" or "out"
    except Exception:
        return JsonResponse({"error": "Invalid JSON body"}, status=400)

    # One Time In / One Time Out per day — with admin override support
    today = datetime.date.today()
    count_in  = Time.objects.filter(user=request.user, date=today, out=False).count()
    count_out = Time.objects.filter(user=request.user, date=today, out=True).count()

    _override_to_consume = None

    if mode == "in":
        blocked = (count_in > 0) or (count_out > 0)
        if blocked:
            if count_out > 0:
                err = "You have already completed attendance for today. Contact admin for emergency access."
            else:
                err = "You have already marked Time In today. Please Time Out first."
    else:  # mode == "out"
        if count_in == 0:
            return JsonResponse({
                "name": None, "confidence": 0, "marked": False,
                "mode": mode, "error": "You haven't marked Time In today.",
            })
        blocked = count_out >= count_in
        err = "You have already marked Time Out for today. Contact admin for emergency access."

    if blocked:
        override = AttendanceOverride.objects.filter(user=request.user, date=today, used=False).first()
        if not override:
            return JsonResponse({
                "name": None, "confidence": 0, "marked": False,
                "mode": mode, "error": err,
            })
        _override_to_consume = override

    if not image_data:
        return JsonResponse({"error": "image required"}, status=400)

    if "," in image_data:
        image_data = image_data.split(",", 1)[1]

    try:
        img_bytes = base64.b64decode(image_data)
    except Exception:
        return JsonResponse({"error": "Invalid base64 image"}, status=400)

    # ── Load all known embeddings (with Caching) ──────────────────────────────
    _ensure_dirs()
    embeddings_dir = django_settings.EMBEDDINGS_DIR
    emb_files = list(embeddings_dir.glob("*.npy"))

    if not emb_files:
        return JsonResponse(
            {"error": "No face data found. Please capture face photos first (Add Face Photos)."},
            status=400,
        )

    current_hash = _get_embeddings_hash(emb_files)
    global _embeddings_cache

    if _embeddings_cache["last_hash"] == current_hash and _embeddings_cache["vectors_np"] is not None:
        known_names    = _embeddings_cache["names"]
        known_vectors  = _embeddings_cache["vectors"]
        known_vectors_np = _embeddings_cache["vectors_np"]
    else:
        known_names   = []
        known_vectors = []

        for emb_file in emb_files:
            uname = emb_file.stem
            try:
                data = _load_decrypted_vector(str(emb_file))   # shape (N, 128)
                for vec in data:
                    known_names.append(uname)
                    known_vectors.append(vec)
            except Exception as exc:
                logger.warning("Could not load embeddings for %s: %s", uname, exc)

        # Update global cache — pre-convert to numpy array once
        if known_vectors:
            known_vectors_np = np.array(known_vectors)
            _embeddings_cache["names"]      = known_names
            _embeddings_cache["vectors"]    = known_vectors
            _embeddings_cache["vectors_np"] = known_vectors_np
            _embeddings_cache["last_hash"]  = current_hash
        else:
            known_vectors_np = None

    if not known_vectors:
        return JsonResponse({"error": "Embeddings are empty or corrupt. Re-capture face photos."}, status=400)

    # ── Detect & encode face in the incoming frame (Optimized) ────────────────
    try:
        import io as _io
        import face_recognition as _fr
        from PIL import Image as _PILImage
        import cv2

        pil_img   = _PILImage.open(_io.BytesIO(img_bytes)).convert("RGB")
        frame_rgb = np.array(pil_img)
        h, w = frame_rgb.shape[:2]

        # Downscale by 4x for extremely fast face detection (HOG runs 10x faster)
        scale_factor = 4
        small_frame = cv2.resize(frame_rgb, (0, 0), fx=1.0/scale_factor, fy=1.0/scale_factor)

        # Detect face locations on the small frame
        locations_small = _fr.face_locations(small_frame, model="hog")

        # Scale coordinates back up to map original high-resolution frame size
        locations = []
        for (top, right, bottom, left) in locations_small:
            locations.append((
                max(0, top * scale_factor),
                min(w, right * scale_factor),
                min(h, bottom * scale_factor),
                max(0, left * scale_factor)
            ))

        encodings = _fr.face_encodings(frame_rgb, known_face_locations=locations)
    except Exception as exc:
        logger.exception("Face encoding failed during scan")
        return JsonResponse({"error": f"Face processing error: {exc}"}, status=500)

    if not encodings:
        return JsonResponse({
            "name": None, "confidence": 0, "marked": False,
            "mode": mode, "error": "No face detected in frame",
        })

    incoming = encodings[0]

    # ── Per-person scoring: average of best K distances ───────────────────────
    # Aggregating per-person prevents a single fluky close vector from winning;
    # tighter threshold + margin guard stop ambiguous faces from being accepted.
    THRESHOLD = 0.40   # stricter than old 0.50
    MARGIN    = 0.10   # gap to runner-up required to accept a match
    TOP_K     = 3      # average each person's K closest vectors

    distances = _fr.face_distance(known_vectors_np, incoming)

    person_dists = {}
    for dist, name in zip(distances, known_names):
        person_dists.setdefault(name, []).append(float(dist))

    person_scores = {}
    for name, dists in person_dists.items():
        dists.sort()
        person_scores[name] = sum(dists[:TOP_K]) / min(len(dists), TOP_K)

    ranked = sorted(person_scores.items(), key=lambda x: x[1])
    best_name, best_score = ranked[0]
    confidence = max(0.0, 1.0 - best_score)

    if best_score > THRESHOLD:
        return JsonResponse({
            "name": None,
            "confidence": round(confidence, 3),
            "marked": False,
            "mode": mode,
            "error": "Unknown user",
        })

    if len(ranked) > 1 and ranked[1][1] - best_score < MARGIN:
        return JsonResponse({
            "name": None,
            "confidence": round(confidence, 3),
            "marked": False,
            "mode": mode,
            "error": "Face match too ambiguous. Try better lighting.",
        })

    if not request.user.is_staff and best_name != request.user.username:
        return JsonResponse({
            "name": None,
            "confidence": round(confidence, 3),
            "marked": False,
            "mode": mode,
            "error": f"Access Denied: Detected face belongs to another user ({best_name})",
        })

    # ── Liveness Check: Texture Blur (Laplacian Variance) ────────────────────
    import cv2
    if locations:
        top, right, bottom, left = locations[0]
        fh, fw = frame_rgb.shape[:2]
        face_crop_rgb = frame_rgb[max(0, top):min(fh, bottom), max(0, left):min(fw, right)]
        face_crop = cv2.cvtColor(face_crop_rgb, cv2.COLOR_RGB2GRAY)
    else:
        face_crop = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)

    if face_crop.size > 0:
        val = cv2.Laplacian(face_crop, cv2.CV_64F).var()
        # A printout or mobile screen has low detail and edges, typically < 40-50.
        if val < 50.0:
            return JsonResponse({
                "name": None,
                "confidence": 0,
                "marked": False,
                "mode": mode,
                "error": "Spoof Attempt Rejected: Face is too flat or blurred. Please use a live face.",
            })

    liveness_verified = body.get("liveness_verified", False)

    # ── Liveness Check: Eye State (EAR) — only needed on first frame ─────────
    eye_state = "open"
    if not liveness_verified:
        try:
            import face_recognition as _fr
            import math
            landmarks = _fr.face_landmarks(frame_rgb, face_locations=locations)
            if landmarks:
                left_eye = landmarks[0].get("left_eye")
                right_eye = landmarks[0].get("right_eye")
                if left_eye and right_eye:
                    def dist(p1, p2):
                        return math.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2)
                    def get_ear(eye):
                        a = dist(eye[1], eye[5])
                        b = dist(eye[2], eye[4])
                        c = dist(eye[0], eye[3])
                        return (a + b) / (2.0 * c) if c > 0 else 0.0
                    ear_l = get_ear(left_eye)
                    ear_r = get_ear(right_eye)
                    ear = (ear_l + ear_r) / 2.0
                    if ear < 0.20:
                        eye_state = "closed"
        except Exception as exc:
            logger.warning("Eye state extraction failed: %s", exc)

    if not liveness_verified:
        return JsonResponse({
            "name":       best_name,
            "confidence": round(confidence, 3),
            "marked":     False,
            "eye_state":  eye_state,
            "mode":       mode,
            "message":    "Face recognized. Please blink to verify liveness.",
        })

    # ── Mark attendance in DB ─────────────────────────────────────────────────
    try:
        if mode == "in":
            update_attendance_in_db_in({best_name: True})
        else:
            update_attendance_in_db_out({best_name: True})
        logger.info("Attendance %s for %s (score=%.3f)", mode, best_name, best_score)
    except Exception as exc:
        logger.exception("DB attendance update failed")
        return JsonResponse({"error": f"DB error: {exc}"}, status=500)

    # Consume override if this scan used one
    if _override_to_consume is not None:
        _override_to_consume.used = True
        _override_to_consume.used_at = datetime.datetime.now()
        _override_to_consume.save(update_fields=["used", "used_at"])

    return JsonResponse({
        "name":       best_name,
        "confidence": round(confidence, 3),
        "marked":     True,
        "mode":       mode,
        "message":    f"{'Time In' if mode == 'in' else 'Time Out'} recorded for {best_name}",
    })


@login_required
def apply_leave(request):
    if _is_admin(request.user):
        return redirect("dashboard")

    if request.method == "POST":
        form = LeaveApplyForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.user = request.user
            leave.save()
            messages.success(request, "Leave request submitted successfully.")
            return redirect("apply-leave")
    else:
        form = LeaveApplyForm()

    my_leaves = LeaveRequest.objects.filter(user=request.user).order_by("-applied_on")
    today = datetime.date.today()
    last_time = Time.objects.filter(user=request.user, date=today).order_by("-time").first()
    is_timed_in = last_time and not last_time.out

    context = {
        "form": form,
        "my_leaves": my_leaves,
        "is_timed_in": is_timed_in,
        "personal_stats": _get_monthly_stats(request.user),
    }
    return render(request, "recognition/apply_leave.html", context)


@login_required
def view_leave_requests(request):
    if not _is_admin(request.user):
        return redirect("not-authorised")

    pending_leaves = LeaveRequest.objects.filter(status="pending").order_by("start_date")
    approved_leaves = LeaveRequest.objects.filter(status="approved").order_by("-actioned_on")
    rejected_leaves = LeaveRequest.objects.filter(status="rejected").order_by("-actioned_on")

    context = {
        "pending_leaves": pending_leaves,
        "approved_leaves": approved_leaves,
        "rejected_leaves": rejected_leaves,
    }
    return render(request, "recognition/view_leave_requests.html", context)


@login_required
def approve_leave(request, leave_id):
    if not _is_admin(request.user):
        return redirect("not-authorised")

    if request.method == "POST":
        try:
            leave = LeaveRequest.objects.get(id=leave_id)
            leave.status = "approved"
            leave.actioned_by = request.user
            leave.actioned_on = datetime.datetime.now()
            leave.comment = request.POST.get("comment", "")
            leave.save()
            messages.success(request, f"Leave request for {leave.user.username} approved.")
        except LeaveRequest.DoesNotExist:
            messages.error(request, "Leave request not found.")

    return redirect("view-leave-requests")


@login_required
def reject_leave(request, leave_id):
    if not _is_admin(request.user):
        return redirect("not-authorised")

    if request.method == "POST":
        try:
            leave = LeaveRequest.objects.get(id=leave_id)
            leave.status = "rejected"
            leave.actioned_by = request.user
            leave.actioned_on = datetime.datetime.now()
            leave.comment = request.POST.get("comment", "")
            leave.save()
            messages.warning(request, f"Leave request for {leave.user.username} rejected.")
        except LeaveRequest.DoesNotExist:
            messages.error(request, "Leave request not found.")

    return redirect("view-leave-requests")

