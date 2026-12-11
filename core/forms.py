from django import forms
from django.core.validators import FileExtensionValidator

from .models import DEPARTMENT_CHOICES


class UploadForm(forms.Form):
    department = forms.ChoiceField(choices=DEPARTMENT_CHOICES, widget=forms.Select(attrs={"class": "form-select"}))
    name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Employee records 2026"}))
    file = forms.FileField(validators=[FileExtensionValidator(["csv", "xlsx", "xls"])],
                           widget=forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".csv,.xlsx,.xls"}))
