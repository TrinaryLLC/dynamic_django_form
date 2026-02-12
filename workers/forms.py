from __future__ import annotations

from django import forms


class WorkerForm(forms.Form):
    worker_id = forms.CharField(max_length=100, required=True)
    full_name = forms.CharField(max_length=200, required=True)
    email = forms.EmailField(required=True)
    department = forms.CharField(max_length=200, required=True)


class JobTitleForm(forms.Form):
    value = forms.CharField(max_length=200, required=False)
    has_value_from = forms.BooleanField(required=False, widget=forms.HiddenInput)
    value_from = forms.DateField(
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def clean_value(self) -> str:
        value = self.cleaned_data.get("value", "")
        return value.strip()

    def clean(self) -> dict[str, object]:
        cleaned_data = super().clean()
        if not cleaned_data.get("has_value_from", False):
            cleaned_data["value_from"] = None
        return cleaned_data
