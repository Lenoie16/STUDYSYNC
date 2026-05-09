from __future__ import annotations

from django import forms

from .models import Room


class RoomCreateForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ["name", "subject_tag"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "E.g. Night DSA Sprint"}),
            "subject_tag": forms.TextInput(attrs={"class": "form-control", "placeholder": "E.g. dsa"}),
        }

