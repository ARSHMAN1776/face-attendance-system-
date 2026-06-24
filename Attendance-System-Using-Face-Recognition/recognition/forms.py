from django.forms import ModelForm
from django.contrib.auth.models import User
from django import forms


class usernameForm(forms.Form):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'placeholder': 'Enter employee username'})
    )


class DateForm(forms.Form):
    date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label='Select Date'
    )


class UsernameAndDateForm(forms.Form):
    username = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={'placeholder': 'Enter employee username'})
    )
    date_from = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label='From Date'
    )
    date_to = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label='To Date'
    )


class DateForm_2(forms.Form):
    date_from = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label='From Date'
    )
    date_to = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        label='To Date'
    )


       
