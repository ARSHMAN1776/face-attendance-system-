from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import redirect, render
from recognition.views import _is_admin

# Create your views here.


@login_required
def register(request):
    if not _is_admin(request.user):
        return redirect("not-authorised")
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()  # add user to database
            messages.success(request, "Employee registered successfully!")
            return redirect("dashboard")

    else:
        form = UserCreationForm()
    return render(request, "users/register.html", {"form": form})
