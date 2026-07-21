from django import forms
import datetime


class usernameForm(forms.Form):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={"placeholder": "Enter employee username"}),
    )


class DateForm(forms.Form):
    date = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}), label="Select Date"
    )


class UsernameAndDateForm(forms.Form):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={"placeholder": "Enter employee username"}),
    )
    date_from = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}), label="From Date"
    )
    date_to = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}), label="To Date"
    )


class DateForm_2(forms.Form):
    date_from = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}), label="From Date"
    )
    date_to = forms.DateField(
        widget=forms.DateInput(attrs={"type": "date"}), label="To Date"
    )


class MonthForm(forms.Form):
    MONTH_CHOICES = [
        (1, "January"),
        (2, "February"),
        (3, "March"),
        (4, "April"),
        (5, "May"),
        (6, "June"),
        (7, "July"),
        (8, "August"),
        (9, "September"),
        (10, "October"),
        (11, "November"),
        (12, "December"),
    ]
    month = forms.ChoiceField(
        choices=MONTH_CHOICES,
        widget=forms.Select(attrs={"class": "form-control"}),
        label="Select Month"
    )
    year = forms.IntegerField(
        widget=forms.NumberInput(attrs={"min": 2000, "max": 2100, "class": "form-control"}),
        label="Year",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["year"].initial = datetime.date.today().year


from users.models import LeaveRequest

class LeaveApplyForm(forms.ModelForm):
    DURATION_CHOICES = [
        ('single', 'Single Day'),
        ('multiple', 'Multiple Days'),
    ]
    duration_type = forms.ChoiceField(
        choices=DURATION_CHOICES,
        widget=forms.Select(attrs={"class": "form-control", "id": "id_duration_type", "onchange": "toggleDurationType()"}),
        label="Leave Duration",
        initial='single'
    )

    class Meta:
        model = LeaveRequest
        fields = ["start_date", "end_date", "reason"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control", "id": "id_end_date"}),
            "reason": forms.Textarea(attrs={"rows": 4, "class": "form-control", "placeholder": "Reason for leave..."}),
        }
        labels = {
            "start_date": "Date",
            "end_date": "End Date",
            "reason": "Reason for Leave",
        }

    field_order = ["duration_type", "start_date", "end_date", "reason"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["end_date"].required = False

    def clean(self):
        cleaned_data = super().clean()
        duration_type = cleaned_data.get("duration_type")
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")

        if start_date:
            if start_date < datetime.date.today():
                raise forms.ValidationError("Start date cannot be in the past.")

            if duration_type == 'single':
                cleaned_data["end_date"] = start_date
            else:
                if not end_date:
                    self.add_error("end_date", "End date is required for multiple days leave.")
                elif end_date < start_date:
                    raise forms.ValidationError("End date must be on or after start date.")
        return cleaned_data

