"""
Script to write all corrected templates for the FaceAtten project.
Run from the project root: python write_templates.py
"""
import os

BASE = "Attendance-System-Using-Face-Recognition"
REC_TPL = os.path.join(BASE, "recognition", "templates", "recognition")
USR_TPL = os.path.join(BASE, "users", "templates", "users")
CSS_DIR = os.path.join(BASE, "recognition", "static", "recognition", "css")

def w(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  wrote: {path}")

# ─────────────────────────────────────────────────────────────────────────────
# base.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "base.html"), """\
{% load static %}
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{% block title %}FaceAtten — Attendance System{% endblock %}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
  <link rel="stylesheet" href="{% static 'recognition/css/style.css' %}">
  {% block extra_head %}{% endblock %}
</head>
<body>
<div class="bg-animated"></div>
<div class="orb orb-1"></div>
<div class="orb orb-2"></div>
<div class="orb orb-3"></div>

{% block body %}{% endblock %}

{% if messages %}
<div id="flash-container">
  {% for message in messages %}
  <div class="alert alert-{{ message.tags }}">
    <i class="fa {% if message.tags == 'success' %}fa-check-circle{% elif message.tags == 'warning' %}fa-triangle-exclamation{% elif message.tags == 'error' or message.tags == 'danger' %}fa-circle-xmark{% else %}fa-circle-info{% endif %}"></i>
    <span>{{ message }}</span>
    <button onclick="this.parentElement.remove()" class="alert-close" aria-label="Close">&times;</button>
  </div>
  {% endfor %}
</div>
<script>
  setTimeout(function(){
    var c=document.getElementById("flash-container");
    if(c){c.style.opacity="0";c.style.transition="opacity 0.5s";setTimeout(function(){c.remove();},500);}
  },5000);
</script>
{% endif %}
{% block extra_scripts %}{% endblock %}
</body>
</html>
""")

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR MACRO (reused in all admin pages)
# ─────────────────────────────────────────────────────────────────────────────
ADMIN_SIDEBAR = """\
  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Admin Panel</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">Management</div>
      <a href="{% url 'register' %}" class="nav-item {% block nav_register %}{% endblock %}">
        <span class="nav-icon"><i class="fa fa-user-plus"></i></span>Register Employee
      </a>
      <a href="{% url 'add-photos' %}" class="nav-item {% block nav_photos %}{% endblock %}">
        <span class="nav-icon"><i class="fa fa-camera"></i></span>Add Face Photos
      </a>
      <a href="{% url 'train' %}" class="nav-item {% block nav_train %}{% endblock %}">
        <span class="nav-icon"><i class="fa fa-brain"></i></span>Train Model
      </a>
      <div class="nav-label">Reports</div>
      <a href="{% url 'view-attendance-home' %}" class="nav-item {% block nav_overview %}{% endblock %}">
        <span class="nav-icon"><i class="fa fa-house"></i></span>Overview
      </a>
      <a href="{% url 'view-attendance-employee' %}" class="nav-item {% block nav_by_emp %}{% endblock %}">
        <span class="nav-icon"><i class="fa fa-user"></i></span>By Employee
      </a>
      <a href="{% url 'view-attendance-date' %}" class="nav-item {% block nav_by_date %}{% endblock %}">
        <span class="nav-icon"><i class="fa fa-calendar"></i></span>By Date
      </a>
      <div class="nav-label">Attendance</div>
      <a href="{% url 'mark-your-attendance' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-clock"></i></span>Mark Time In
      </a>
      <a href="{% url 'mark-your-attendance-out' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-right-from-bracket"></i></span>Mark Time Out
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'dashboard' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-arrow-left"></i></span>Dashboard
      </a>
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>
"""

EMP_SIDEBAR = """\
  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Employee Portal</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">My Attendance</div>
      <a href="{% url 'view-my-attendance-employee-login' %}" class="nav-item {% block nav_my_att %}{% endblock %}">
        <span class="nav-icon"><i class="fa fa-calendar-check"></i></span>View My Attendance
      </a>
      <div class="nav-label">Scan</div>
      <a href="{% url 'mark-your-attendance' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-clock"></i></span>Mark Time In
      </a>
      <a href="{% url 'mark-your-attendance-out' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-right-from-bracket"></i></span>Mark Time Out
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>
"""

# ─────────────────────────────────────────────────────────────────────────────
# home.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "home.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% block title %}FaceAtten — Smart Attendance{% endblock %}
{% block body %}
<div class="hero-section">

  <div class="hero-badge animate-in">
    <i class="fa fa-shield-halved"></i>
    AI-Powered Attendance System
  </div>

  <h1 class="hero-title animate-in-delay-1">
    Smart Attendance<br>
    with <span class="gradient-text">Face Recognition</span>
  </h1>

  <p class="hero-desc animate-in-delay-2">
    Mark your attendance instantly using your face. No cards, no PINs — just look at the camera and you're done.
  </p>

  <div class="hero-cards animate-in-delay-2">

    <a href="{% url 'mark-your-attendance' %}" class="action-card green">
      <div class="card-icon"><i class="fa fa-clock"></i></div>
      <h3>Time In</h3>
      <p>Scan your face to mark arrival</p>
      <span class="arrow">→</span>
    </a>

    <a href="{% url 'mark-your-attendance-out' %}" class="action-card red">
      <div class="card-icon"><i class="fa fa-right-from-bracket"></i></div>
      <h3>Time Out</h3>
      <p>Scan your face to mark departure</p>
      <span class="arrow">→</span>
    </a>

    <a href="{% url 'login' %}" class="action-card indigo">
      <div class="card-icon"><i class="fa fa-lock"></i></div>
      <h3>Log In</h3>
      <p>Admin &amp; employee portal access</p>
      <span class="arrow">→</span>
    </a>

  </div>

  <div class="hero-stats animate-in-delay-3">
    <div class="hero-stat">
      <div class="hero-stat-value">99.2%</div>
      <div class="hero-stat-label">Accuracy Rate</div>
    </div>
    <div class="hero-stat-divider"></div>
    <div class="hero-stat">
      <div class="hero-stat-value">&lt; 1s</div>
      <div class="hero-stat-label">Recognition Speed</div>
    </div>
    <div class="hero-stat-divider"></div>
    <div class="hero-stat">
      <div class="hero-stat-value">Real-time</div>
      <div class="hero-stat-label">Live Detection</div>
    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# admin_dashboard.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "admin_dashboard.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% block title %}FaceAtten — Admin Dashboard{% endblock %}
{% block nav_overview %}active{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Admin Panel</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">Management</div>
      <a href="{% url 'register' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user-plus"></i></span>Register Employee
      </a>
      <a href="{% url 'add-photos' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-camera"></i></span>Add Face Photos
      </a>
      <a href="{% url 'train' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-brain"></i></span>Train Model
      </a>
      <div class="nav-label">Reports</div>
      <a href="{% url 'view-attendance-home' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-chart-bar"></i></span>Attendance Reports
      </a>
      <div class="nav-label">Attendance</div>
      <a href="{% url 'mark-your-attendance' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-clock"></i></span>Mark Time In
      </a>
      <a href="{% url 'mark-your-attendance-out' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-right-from-bracket"></i></span>Mark Time Out
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">Admin Dashboard</div>
      <div class="topbar-right">
        <span class="topbar-welcome">Welcome, <strong>{{ user.username }}</strong></span>
        <div class="topbar-avatar">{{ user.username|first|upper }}</div>
      </div>
    </div>

    <div class="page-body">

      <div class="page-header animate-in">
        <h1>Dashboard Overview</h1>
        <p>Manage employees, train the recognition model, and view attendance reports.</p>
      </div>

      <div class="grid-4 animate-in-delay-1">

        <a href="{% url 'register' %}" class="action-card indigo">
          <div class="card-icon"><i class="fa fa-user-plus"></i></div>
          <h3>Register Employee</h3>
          <p>Add new employees with account credentials</p>
          <span class="arrow">→</span>
        </a>

        <a href="{% url 'add-photos' %}" class="action-card cyan">
          <div class="card-icon"><i class="fa fa-camera"></i></div>
          <h3>Add Face Photos</h3>
          <p>Capture 300 face images for model training</p>
          <span class="arrow">→</span>
        </a>

        <a href="{% url 'train' %}" class="action-card amber">
          <div class="card-icon"><i class="fa fa-brain"></i></div>
          <h3>Train Model</h3>
          <p>Train the SVM classifier on all face datasets</p>
          <span class="arrow">→</span>
        </a>

        <a href="{% url 'view-attendance-home' %}" class="action-card green">
          <div class="card-icon"><i class="fa fa-chart-bar"></i></div>
          <h3>View Reports</h3>
          <p>Browse attendance records and weekly trends</p>
          <span class="arrow">→</span>
        </a>

      </div>

      <div class="section-header animate-in-delay-2">
        <div>
          <div class="section-title">Quick Attendance Scan</div>
          <div class="section-subtitle">Launch webcam directly for attendance marking</div>
        </div>
      </div>

      <div class="grid-2 animate-in-delay-3">
        <a href="{% url 'mark-your-attendance' %}" class="glass-card quick-scan-card no-hover">
          <div class="quick-scan-dot green-dot"></div>
          <div class="quick-scan-info">
            <div class="quick-scan-title">Mark Time In</div>
            <div class="quick-scan-sub">Launch webcam for entry scan</div>
          </div>
          <i class="fa fa-arrow-right quick-scan-arrow"></i>
        </a>
        <a href="{% url 'mark-your-attendance-out' %}" class="glass-card quick-scan-card no-hover">
          <div class="quick-scan-dot red-dot"></div>
          <div class="quick-scan-info">
            <div class="quick-scan-title">Mark Time Out</div>
            <div class="quick-scan-sub">Launch webcam for exit scan</div>
          </div>
          <i class="fa fa-arrow-right quick-scan-arrow"></i>
        </a>
      </div>

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# employee_dashboard.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "employee_dashboard.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% block title %}FaceAtten — My Dashboard{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Employee Portal</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">My Attendance</div>
      <a href="{% url 'view-my-attendance-employee-login' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-calendar-check"></i></span>View My Attendance
      </a>
      <div class="nav-label">Scan</div>
      <a href="{% url 'mark-your-attendance' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-clock"></i></span>Mark Time In
      </a>
      <a href="{% url 'mark-your-attendance-out' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-right-from-bracket"></i></span>Mark Time Out
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">My Dashboard</div>
      <div class="topbar-right">
        <span class="topbar-welcome">Welcome, <strong>{{ user.username }}</strong></span>
        <div class="topbar-avatar">{{ user.username|first|upper }}</div>
      </div>
    </div>

    <div class="page-body">

      <div class="emp-welcome-card glass-card no-hover animate-in">
        <div class="emp-avatar-lg">{{ user.username|first|upper }}</div>
        <div class="emp-welcome-text">
          <h2>Hello, {{ user.username }}! 👋</h2>
          <p>Ready to mark your attendance today?</p>
        </div>
      </div>

      <div class="section-header animate-in-delay-1">
        <div>
          <div class="section-title">Quick Actions</div>
          <div class="section-subtitle">Start face scan or view your attendance report</div>
        </div>
      </div>

      <div class="grid-3 animate-in-delay-2">

        <a href="{% url 'mark-your-attendance' %}" class="action-card green">
          <div class="card-icon"><i class="fa fa-clock"></i></div>
          <h3>Mark Time In</h3>
          <p>Start webcam and scan your face to mark arrival</p>
          <span class="arrow">→</span>
        </a>

        <a href="{% url 'mark-your-attendance-out' %}" class="action-card red">
          <div class="card-icon"><i class="fa fa-right-from-bracket"></i></div>
          <h3>Mark Time Out</h3>
          <p>Scan your face to record your departure time</p>
          <span class="arrow">→</span>
        </a>

        <a href="{% url 'view-my-attendance-employee-login' %}" class="action-card indigo">
          <div class="card-icon"><i class="fa fa-chart-bar"></i></div>
          <h3>My Reports</h3>
          <p>View your personal attendance history and hours worked</p>
          <span class="arrow">→</span>
        </a>

      </div>

      <div class="info-banner glass-card no-hover animate-in-delay-3">
        <i class="fa fa-circle-info info-banner-icon"></i>
        <div>
          <strong>How it works:</strong> Click <em>Mark Time In</em> when you arrive and <em>Mark Time Out</em> when you leave.
          The webcam will open and automatically detect your face. Ensure good lighting and face the camera directly.
        </div>
      </div>

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# add_photos.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "add_photos.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% load crispy_forms_tags %}
{% block title %}FaceAtten — Add Face Photos{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Admin Panel</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">Management</div>
      <a href="{% url 'register' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user-plus"></i></span>Register Employee
      </a>
      <a href="{% url 'add-photos' %}" class="nav-item active">
        <span class="nav-icon"><i class="fa fa-camera"></i></span>Add Face Photos
      </a>
      <a href="{% url 'train' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-brain"></i></span>Train Model
      </a>
      <div class="nav-label">Reports</div>
      <a href="{% url 'view-attendance-home' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-chart-bar"></i></span>Attendance Reports
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'dashboard' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-arrow-left"></i></span>Dashboard
      </a>
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">Add Face Photos</div>
      <div class="topbar-right">
        <div class="topbar-avatar">{{ user.username|first|upper }}</div>
      </div>
    </div>

    <div class="page-body">

      <div class="page-header animate-in">
        <h1>Capture Face Dataset</h1>
        <p>Capture 300 aligned face images for an employee to train the recognition model.</p>
      </div>

      <div class="steps animate-in-delay-1">
        <div class="step active">
          <div class="step-num">1</div>
          <div class="step-label">Enter Username</div>
        </div>
        <div class="step-line"></div>
        <div class="step">
          <div class="step-num">2</div>
          <div class="step-label">Webcam Captures</div>
        </div>
        <div class="step-line"></div>
        <div class="step">
          <div class="step-num">3</div>
          <div class="step-label">Dataset Ready</div>
        </div>
      </div>

      <div class="grid-2 animate-in-delay-2">

        <div class="glass-card no-hover form-card">
          <div class="form-card-header">
            <i class="fa fa-camera form-card-icon"></i>
            <div>
              <div class="form-card-title">Enter Employee Username</div>
              <div class="form-card-sub">The webcam will open and capture 300 aligned face images automatically.</div>
            </div>
          </div>
          <form method="POST">
            {% csrf_token %}
            {{ form|crispy }}
            <button type="submit" class="btn btn-primary btn-full mt-4">
              <i class="fa fa-camera"></i>
              Start Capture
            </button>
          </form>
        </div>

        <div class="glass-card no-hover info-card">
          <div class="info-card-title"><i class="fa fa-circle-info"></i> Instructions</div>
          <ul class="info-list">
            <li><i class="fa fa-check-circle"></i> Employee must be registered first</li>
            <li><i class="fa fa-check-circle"></i> Ensure good, even lighting on the face</li>
            <li><i class="fa fa-check-circle"></i> Face the camera directly and stay still</li>
            <li><i class="fa fa-check-circle"></i> Webcam window opens on your desktop</li>
            <li><i class="fa fa-check-circle"></i> Press <kbd>Q</kbd> to stop early, or wait for 300 captures</li>
          </ul>
          <div class="info-card-warning">
            <i class="fa fa-triangle-exclamation"></i>
            The webcam window will open on your desktop. Do not close the browser tab.
          </div>
        </div>

      </div>

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# train.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "train.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% block title %}FaceAtten — Train Model{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Admin Panel</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">Management</div>
      <a href="{% url 'register' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user-plus"></i></span>Register Employee
      </a>
      <a href="{% url 'add-photos' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-camera"></i></span>Add Face Photos
      </a>
      <a href="{% url 'train' %}" class="nav-item active">
        <span class="nav-icon"><i class="fa fa-brain"></i></span>Train Model
      </a>
      <div class="nav-label">Reports</div>
      <a href="{% url 'view-attendance-home' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-chart-bar"></i></span>Attendance Reports
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'dashboard' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-arrow-left"></i></span>Dashboard
      </a>
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">Train Recognition Model</div>
      <div class="topbar-right">
        <div class="topbar-avatar">{{ user.username|first|upper }}</div>
      </div>
    </div>

    <div class="page-body">

      <div class="page-header animate-in">
        <h1>Model Training</h1>
        <p>Train the SVM classifier on all captured face datasets. This may take several minutes.</p>
      </div>

      <div class="grid-2 animate-in-delay-1">

        <div class="glass-card no-hover form-card">
          <div class="form-card-header">
            <i class="fa fa-brain form-card-icon cyan-icon"></i>
            <div>
              <div class="form-card-title">SVM Classifier</div>
              <div class="form-card-sub">Linear SVM trained on 128-dimensional face embeddings</div>
            </div>
          </div>

          <div class="pipeline-steps">
            <div class="pipeline-step">
              <i class="fa fa-check-circle pipeline-icon"></i>
              Extract 128-dim face embeddings (face_recognition)
            </div>
            <div class="pipeline-step">
              <i class="fa fa-check-circle pipeline-icon"></i>
              Encode class labels (sklearn LabelEncoder)
            </div>
            <div class="pipeline-step">
              <i class="fa fa-check-circle pipeline-icon"></i>
              Train Linear SVM + generate t-SNE visualisation
            </div>
            <div class="pipeline-step">
              <i class="fa fa-check-circle pipeline-icon"></i>
              Save model to <code>svc.sav</code> + <code>classes.npy</code>
            </div>
          </div>

          <div class="info-card-warning mt-4">
            <i class="fa fa-triangle-exclamation"></i>
            The server will be unresponsive for up to <strong>5 minutes</strong> during training. Do not close the browser.
          </div>

          <a href="{% url 'train' %}" class="btn btn-primary btn-full mt-4"
             onclick="return confirm('Training may take up to 5 minutes and the page will be unresponsive. Continue?')">
            <i class="fa fa-play"></i>
            Start Training
          </a>
        </div>

        <div class="glass-card no-hover">
          <div class="chart-header">
            <div class="chart-title">t-SNE Visualisation</div>
            <div class="chart-sub">Face embedding clusters after last training run</div>
          </div>
          <div class="tsne-container">
            <img src="{% static 'recognition/img/training_visualisation.png' %}"
                 alt="t-SNE visualisation"
                 onerror="this.style.display='none';document.getElementById('no-vis').style.display='flex'">
            <div id="no-vis" class="no-vis-placeholder" style="display:none">
              <i class="fa fa-chart-scatter"></i>
              <span>Train the model to generate visualisation</span>
            </div>
          </div>
          <div class="chart-label">Each colour represents one employee's face cluster</div>
        </div>

      </div>

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# view_attendance_home.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "view_attendance_home.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% block title %}FaceAtten — Attendance Overview{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Admin Panel</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">Management</div>
      <a href="{% url 'register' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user-plus"></i></span>Register Employee
      </a>
      <a href="{% url 'add-photos' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-camera"></i></span>Add Face Photos
      </a>
      <a href="{% url 'train' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-brain"></i></span>Train Model
      </a>
      <div class="nav-label">Reports</div>
      <a href="{% url 'view-attendance-home' %}" class="nav-item active">
        <span class="nav-icon"><i class="fa fa-house"></i></span>Overview
      </a>
      <a href="{% url 'view-attendance-employee' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user"></i></span>By Employee
      </a>
      <a href="{% url 'view-attendance-date' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-calendar"></i></span>By Date
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'dashboard' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-arrow-left"></i></span>Dashboard
      </a>
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">Attendance Overview</div>
      <div class="topbar-right">
        <a href="{% url 'view-attendance-employee' %}" class="btn btn-ghost">
          <i class="fa fa-user"></i>By Employee
        </a>
        <a href="{% url 'view-attendance-date' %}" class="btn btn-ghost">
          <i class="fa fa-calendar"></i>By Date
        </a>
        <div class="topbar-avatar">A</div>
      </div>
    </div>

    <div class="page-body">

      <div class="page-header animate-in">
        <h1>Today's Statistics</h1>
        <p>Real-time attendance snapshot for today</p>
      </div>

      <div class="grid-4 animate-in-delay-1">

        <div class="stat-card accent">
          <div class="stat-icon"><i class="fa fa-users"></i></div>
          <div class="stat-label">Total Employees</div>
          <div class="stat-value">{{ total_num_of_emp }}</div>
        </div>

        <div class="stat-card cyan">
          <div class="stat-icon"><i class="fa fa-circle-check"></i></div>
          <div class="stat-label">Present Today</div>
          <div class="stat-value">{{ emp_present_today }}</div>
        </div>

        <div class="stat-card danger">
          <div class="stat-icon"><i class="fa fa-circle-xmark"></i></div>
          <div class="stat-label">Absent Today</div>
          <div class="stat-value">{{ total_num_of_emp|add:"-0" }}</div>
        </div>

        <div class="stat-card success">
          <div class="stat-icon"><i class="fa fa-chart-line"></i></div>
          <div class="stat-label">Attendance Rate</div>
          <div class="stat-value">
            {% if total_num_of_emp %}
              {% widthratio emp_present_today total_num_of_emp 100 %}%
            {% else %}0%{% endif %}
          </div>
        </div>

      </div>

      <div class="section-header animate-in-delay-2">
        <div>
          <div class="section-title">Weekly Attendance Trend</div>
          <div class="section-subtitle">Number of employees present each day</div>
        </div>
      </div>

      <div class="grid-2 animate-in-delay-3">

        <div class="glass-card no-hover chart-card">
          <div class="chart-header">
            <div class="chart-dot purple-dot"></div>
            <div class="chart-title">Last Week</div>
          </div>
          <img src="{% static 'recognition/img/attendance_graphs/last_week/1.png' %}"
               alt="Last week trend" class="chart-img"
               onerror="this.style.display='none'">
          <div class="chart-label">Employees present each day — last week</div>
        </div>

        <div class="glass-card no-hover chart-card">
          <div class="chart-header">
            <div class="chart-dot cyan-dot"></div>
            <div class="chart-title">This Week</div>
          </div>
          <img src="{% static 'recognition/img/attendance_graphs/this_week/1.png' %}"
               alt="This week trend" class="chart-img"
               onerror="this.style.display='none'">
          <div class="chart-label">Employees present each day — this week</div>
        </div>

      </div>

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# Shared attendance table macro
# ─────────────────────────────────────────────────────────────────────────────
ATT_TABLE = """\
        <div class="glass-card no-hover table-card">
          <div class="table-responsive">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Employee</th>
                  <th>Status</th>
                  <th>Time In</th>
                  <th>Time Out</th>
                  <th>Hours Worked</th>
                  <th>Break Hours</th>
                </tr>
              </thead>
              <tbody>
                {% for item in qs %}
                <tr>
                  <td>{{ item.date }}</td>
                  <td>
                    <div class="emp-cell">
                      <div class="emp-avatar-sm">{{ item.user.username|first|upper }}</div>
                      <span>{{ item.user.username }}</span>
                    </div>
                  </td>
                  <td>
                    {% if item.present %}
                    <span class="badge badge-present"><i class="fa fa-check"></i> Present</span>
                    {% else %}
                    <span class="badge badge-absent"><i class="fa fa-xmark"></i> Absent</span>
                    {% endif %}
                  </td>
                  <td>{% if item.time_in %}{{ item.time_in|time:"H:i" }}{% else %}<span class="text-muted">—</span>{% endif %}</td>
                  <td>{% if item.time_out %}{{ item.time_out|time:"H:i" }}{% else %}<span class="text-muted">—</span>{% endif %}</td>
                  <td><span class="badge badge-accent">{{ item.hours }}</span></td>
                  <td><span class="text-muted">{{ item.break_hours }}</span></td>
                </tr>
                {% empty %}
                <tr><td colspan="7" class="text-center text-muted" style="padding:32px">No records found.</td></tr>
                {% endfor %}
              </tbody>
            </table>
          </div>
        </div>
"""

# ─────────────────────────────────────────────────────────────────────────────
# view_attendance_date.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "view_attendance_date.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% load crispy_forms_tags %}
{% block title %}FaceAtten — Attendance by Date{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Admin Panel</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">Management</div>
      <a href="{% url 'register' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user-plus"></i></span>Register Employee
      </a>
      <a href="{% url 'add-photos' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-camera"></i></span>Add Face Photos
      </a>
      <a href="{% url 'train' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-brain"></i></span>Train Model
      </a>
      <div class="nav-label">Reports</div>
      <a href="{% url 'view-attendance-home' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-house"></i></span>Overview
      </a>
      <a href="{% url 'view-attendance-employee' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user"></i></span>By Employee
      </a>
      <a href="{% url 'view-attendance-date' %}" class="nav-item active">
        <span class="nav-icon"><i class="fa fa-calendar"></i></span>By Date
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'dashboard' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-arrow-left"></i></span>Dashboard
      </a>
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">Attendance by Date</div>
      <div class="topbar-right">
        <a href="{% url 'view-attendance-home' %}" class="btn btn-ghost">
          <i class="fa fa-house"></i>Overview
        </a>
        <div class="topbar-avatar">A</div>
      </div>
    </div>

    <div class="page-body">

      <div class="page-header animate-in">
        <h1>Attendance by Date</h1>
        <p>Select a date to view all employee attendance records for that day.</p>
      </div>

      <div class="glass-card no-hover form-card animate-in-delay-1">
        <div class="form-card-header">
          <i class="fa fa-calendar form-card-icon"></i>
          <div>
            <div class="form-card-title">Select Date</div>
            <div class="form-card-sub">Filter attendance records by a specific date</div>
          </div>
        </div>
        <form method="POST">
          {% csrf_token %}
          {{ form|crispy }}
          <button type="submit" class="btn btn-primary btn-full mt-4">
            <i class="fa fa-magnifying-glass"></i>
            View Records
          </button>
        </form>
      </div>

      {% if qs %}
      <div class="animate-in-delay-2">
        <div class="section-header">
          <div>
            <div class="section-title">Attendance Records</div>
            <div class="section-subtitle">{{ qs|length }} record{% if qs|length != 1 %}s{% endif %} found</div>
          </div>
        </div>
""" + ATT_TABLE + """
        <div class="glass-card no-hover chart-card mt-6">
          <div class="chart-header">
            <div class="chart-title">Hours Worked per Employee</div>
            <div class="chart-sub">Bar chart for the selected date</div>
          </div>
          <img src="{% static 'recognition/img/attendance_graphs/hours_vs_employee/1.png' %}"
               alt="Hours per employee" class="chart-img"
               onerror="this.style.display='none'">
        </div>
      </div>
      {% endif %}

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# view_attendance_employee.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "view_attendance_employee.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% load crispy_forms_tags %}
{% block title %}FaceAtten — Attendance by Employee{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Admin Panel</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">Management</div>
      <a href="{% url 'register' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-user-plus"></i></span>Register Employee
      </a>
      <a href="{% url 'add-photos' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-camera"></i></span>Add Face Photos
      </a>
      <a href="{% url 'train' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-brain"></i></span>Train Model
      </a>
      <div class="nav-label">Reports</div>
      <a href="{% url 'view-attendance-home' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-house"></i></span>Overview
      </a>
      <a href="{% url 'view-attendance-employee' %}" class="nav-item active">
        <span class="nav-icon"><i class="fa fa-user"></i></span>By Employee
      </a>
      <a href="{% url 'view-attendance-date' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-calendar"></i></span>By Date
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'dashboard' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-arrow-left"></i></span>Dashboard
      </a>
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">Attendance by Employee</div>
      <div class="topbar-right">
        <a href="{% url 'view-attendance-home' %}" class="btn btn-ghost">
          <i class="fa fa-house"></i>Overview
        </a>
        <div class="topbar-avatar">A</div>
      </div>
    </div>

    <div class="page-body">

      <div class="page-header animate-in">
        <h1>Attendance by Employee</h1>
        <p>Select an employee and time range to view their detailed attendance log.</p>
      </div>

      <div class="glass-card no-hover form-card animate-in-delay-1">
        <div class="form-card-header">
          <i class="fa fa-user form-card-icon"></i>
          <div>
            <div class="form-card-title">Select Employee &amp; Duration</div>
            <div class="form-card-sub">Filter by username and date range</div>
          </div>
        </div>
        <form method="POST">
          {% csrf_token %}
          {{ form|crispy }}
          <button type="submit" class="btn btn-primary btn-full mt-4">
            <i class="fa fa-magnifying-glass"></i>
            View Records
          </button>
        </form>
      </div>

      {% if qs %}
      <div class="animate-in-delay-2">
        <div class="section-header">
          <div>
            <div class="section-title">Attendance Records</div>
            <div class="section-subtitle">{{ qs|length }} record{% if qs|length != 1 %}s{% endif %} found</div>
          </div>
        </div>
""" + ATT_TABLE + """
        <div class="glass-card no-hover chart-card mt-6">
          <div class="chart-header">
            <div class="chart-title">Hours Worked per Day</div>
            <div class="chart-sub">Bar chart for selected employee over the date range</div>
          </div>
          <img src="{% static 'recognition/img/attendance_graphs/hours_vs_date/1.png' %}"
               alt="Hours per day" class="chart-img"
               onerror="this.style.display='none'">
        </div>
      </div>
      {% endif %}

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# view_my_attendance_employee_login.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "view_my_attendance_employee_login.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% load crispy_forms_tags %}
{% block title %}FaceAtten — My Attendance{% endblock %}
{% block body %}
<div class="layout-wrapper">

  <aside class="sidebar">
    <div class="sidebar-logo">
      <div class="logo-icon"><i class="fa fa-brain"></i></div>
      <h2>FaceAtten</h2>
      <span>Employee Portal</span>
    </div>
    <nav class="sidebar-nav">
      <div class="nav-label">My Attendance</div>
      <a href="{% url 'view-my-attendance-employee-login' %}" class="nav-item active">
        <span class="nav-icon"><i class="fa fa-calendar-check"></i></span>View My Attendance
      </a>
      <div class="nav-label">Scan</div>
      <a href="{% url 'mark-your-attendance' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-clock"></i></span>Mark Time In
      </a>
      <a href="{% url 'mark-your-attendance-out' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-right-from-bracket"></i></span>Mark Time Out
      </a>
    </nav>
    <div class="sidebar-footer">
      <a href="{% url 'dashboard' %}" class="nav-item">
        <span class="nav-icon"><i class="fa fa-arrow-left"></i></span>Dashboard
      </a>
      <a href="{% url 'logout' %}" class="nav-item nav-logout">
        <span class="nav-icon"><i class="fa fa-power-off"></i></span>Logout
      </a>
    </div>
  </aside>

  <div class="main-content">
    <div class="topbar">
      <div class="topbar-title">My Attendance</div>
      <div class="topbar-right">
        <span class="topbar-welcome">{{ user.username }}</span>
        <div class="topbar-avatar">{{ user.username|first|upper }}</div>
      </div>
    </div>

    <div class="page-body">

      <div class="page-header animate-in">
        <h1>My Attendance Log</h1>
        <p>Select a date range to view your personal attendance history and hours worked.</p>
      </div>

      <div class="glass-card no-hover form-card animate-in-delay-1">
        <div class="form-card-header">
          <i class="fa fa-calendar form-card-icon"></i>
          <div>
            <div class="form-card-title">Select Duration</div>
            <div class="form-card-sub">Filter your attendance by date range</div>
          </div>
        </div>
        <form method="POST">
          {% csrf_token %}
          {{ form|crispy }}
          <button type="submit" class="btn btn-primary btn-full mt-4">
            <i class="fa fa-magnifying-glass"></i>
            View My Records
          </button>
        </form>
      </div>

      {% if qs %}
      <div class="animate-in-delay-2">
        <div class="section-header">
          <div>
            <div class="section-title">Your Attendance Records</div>
            <div class="section-subtitle">{{ qs|length }} record{% if qs|length != 1 %}s{% endif %} found</div>
          </div>
        </div>
""" + ATT_TABLE + """
        <div class="glass-card no-hover chart-card mt-6">
          <div class="chart-header">
            <div class="chart-title">My Hours per Day</div>
            <div class="chart-sub">Bar chart of your work hours over the selected period</div>
          </div>
          <img src="{% static 'recognition/img/attendance_graphs/employee_login/1.png' %}"
               alt="My hours chart" class="chart-img"
               onerror="this.style.display='none'">
        </div>
      </div>
      {% endif %}

    </div>
  </div>

</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# not_authorised.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(REC_TPL, "not_authorised.html"), """\
{% extends 'recognition/base.html' %}
{% load static %}
{% block title %}FaceAtten — Access Denied{% endblock %}
{% block body %}
<div class="error-page">
  <div class="error-code animate-in">403</div>
  <div class="error-title animate-in-delay-1">Access Denied</div>
  <div class="error-desc animate-in-delay-2">
    You don't have permission to access this page. This area is restricted to authorised users only.
  </div>
  <div class="error-actions animate-in-delay-3">
    <a href="{% url 'dashboard' %}" class="btn btn-primary btn-lg">
      <i class="fa fa-house"></i>
      Go to Dashboard
    </a>
    <a href="{% url 'home' %}" class="btn btn-ghost btn-lg">
      <i class="fa fa-arrow-left"></i>
      Back to Home
    </a>
  </div>
  <div class="error-shield animate-in-delay-4">🛡️</div>
</div>
{% endblock %}
""")

# ─────────────────────────────────────────────────────────────────────────────
# users/login.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(USR_TPL, "login.html"), """\
{% load static %}
{% load crispy_forms_tags %}
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FaceAtten — Sign In</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
  <link rel="stylesheet" href="{% static 'recognition/css/style.css' %}">
</head>
<body>
<div class="bg-animated"></div>
<div class="orb orb-1"></div>
<div class="orb orb-2"></div>

<div class="auth-wrapper">

  <div class="auth-panel">
    <div class="panel-logo"><i class="fa fa-brain"></i></div>
    <h1>Face Recognition<br>Attendance</h1>
    <p>A smarter way to track employee attendance using AI-powered facial recognition technology.</p>
    <div class="features">
      <div class="feature-item">
        <div class="feature-icon"><i class="fa fa-eye"></i></div>
        <div class="feature-text">Real-time face detection &amp; recognition</div>
      </div>
      <div class="feature-item">
        <div class="feature-icon"><i class="fa fa-chart-bar"></i></div>
        <div class="feature-text">Detailed attendance analytics &amp; reports</div>
      </div>
      <div class="feature-item">
        <div class="feature-icon"><i class="fa fa-bolt"></i></div>
        <div class="feature-text">Under 1 second recognition speed</div>
      </div>
    </div>
  </div>

  <div class="auth-form-panel">
    <div class="auth-form-box animate-in">
      <div class="auth-form-header">
        <div class="auth-form-icon"><i class="fa fa-lock"></i></div>
        <h2>Welcome back</h2>
        <div class="auth-subtitle">Sign in to your account to continue</div>
      </div>
      <form method="POST">
        {% csrf_token %}
        {{ form|crispy }}
        <button type="submit" class="btn btn-primary btn-full btn-lg mt-4">
          <i class="fa fa-arrow-right-to-bracket"></i>
          Sign In
        </button>
      </form>
      <div class="divider"></div>
      <p class="text-center">
        <a href="{% url 'home' %}" class="auth-link">
          <i class="fa fa-arrow-left"></i> Back to Home
        </a>
      </p>
    </div>
  </div>

</div>

{% if messages %}
<div id="flash-container">
  {% for message in messages %}
  <div class="alert alert-{{ message.tags }}">
    <i class="fa fa-circle-info"></i>
    <span>{{ message }}</span>
  </div>
  {% endfor %}
</div>
{% endif %}
</body>
</html>
""")

# ─────────────────────────────────────────────────────────────────────────────
# users/register.html
# ─────────────────────────────────────────────────────────────────────────────
w(os.path.join(USR_TPL, "register.html"), """\
{% load static %}
{% load crispy_forms_tags %}
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FaceAtten — Register Employee</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css">
  <link rel="stylesheet" href="{% static 'recognition/css/style.css' %}">
</head>
<body>
<div class="bg-animated"></div>
<div class="orb orb-1"></div>
<div class="orb orb-2"></div>

<div class="auth-wrapper">

  <div class="auth-panel">
    <div class="panel-logo"><i class="fa fa-user-plus"></i></div>
    <h1>Register New<br>Employee</h1>
    <p>Add a new employee to the system. After registration, capture their face photos and train the model.</p>
    <div class="features">
      <div class="feature-item">
        <div class="feature-icon">1️⃣</div>
        <div class="feature-text">Register with username &amp; password</div>
      </div>
      <div class="feature-item">
        <div class="feature-icon">2️⃣</div>
        <div class="feature-text">Add face photos via webcam (300 shots)</div>
      </div>
      <div class="feature-item">
        <div class="feature-icon">3️⃣</div>
        <div class="feature-text">Train the model — ready to mark attendance</div>
      </div>
    </div>
  </div>

  <div class="auth-form-panel">
    <div class="auth-form-box animate-in">
      <div class="auth-form-header">
        <div class="auth-form-icon"><i class="fa fa-user-plus"></i></div>
        <h2>New Employee</h2>
        <div class="auth-subtitle">Fill in the details to register a new employee account</div>
      </div>
      <form method="POST">
        {% csrf_token %}
        {{ form|crispy }}
        <button type="submit" class="btn btn-cyan btn-full btn-lg mt-4">
          <i class="fa fa-user-plus"></i>
          Register Employee
        </button>
      </form>
      <div class="divider"></div>
      <p class="text-center">
        <a href="{% url 'dashboard' %}" class="auth-link">
          <i class="fa fa-arrow-left"></i> Back to Dashboard
        </a>
      </p>
    </div>
  </div>

</div>

{% if messages %}
<div id="flash-container">
  {% for message in messages %}
  <div class="alert alert-{{ message.tags }}">
    <i class="fa fa-circle-info"></i>
    <span>{{ message }}</span>
  </div>
  {% endfor %}
</div>
{% endif %}
</body>
</html>
""")

print("\nAll templates written successfully!")
