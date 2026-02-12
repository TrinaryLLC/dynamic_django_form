import json
from pathlib import Path
from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from workers.forms import JobTitleForm, WorkerForm

DATA_FILE = settings.BASE_DIR / "data" / "worker.json"

DEFAULT_WORKER_DOCUMENT: dict[str, Any] = {
    "worker": {
        "worker_id": "W-1001",
        "full_name": "Jordan Lee",
        "email": "jordan.lee@example.com",
        "department": "Engineering",
        "job_titles": [
            {"value": "Software Engineer I", "value_from": "2021-06-01"},
            {"value": "Software Engineer II", "value_from": "2023-01-15"},
            {"value": "Software Engineer IV", "value_from": "2024-01-15"},
            {"value": "Senior Software Engineer"},
        ],
    }
}


def load_worker_document() -> dict[str, Any]:
    if DATA_FILE.exists():
        with DATA_FILE.open("r", encoding="utf-8") as file_obj:
            return json.load(file_obj)
    save_worker_document(DEFAULT_WORKER_DOCUMENT)
    return DEFAULT_WORKER_DOCUMENT


def save_worker_document(document: dict[str, Any]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8") as file_obj:
        json.dump(document, file_obj, indent=2)


def _build_worker_payload_from_post(request: HttpRequest) -> dict[str, Any]:
    worker = {
        "worker_id": request.POST.get("worker_id", "").strip(),
        "full_name": request.POST.get("full_name", "").strip(),
        "email": request.POST.get("email", "").strip(),
        "department": request.POST.get("department", "").strip(),
        "job_titles": [],
    }

    count = int(request.POST.get("job_titles_count", "0"))
    for index in range(count):
        title = request.POST.get(f"job_titles-{index}-value", "").strip()
        has_value_from = request.POST.get(f"job_titles-{index}-has_value_from", "0") == "1"
        title_from = request.POST.get(f"job_titles-{index}-value_from", "").strip()
        if not title:
            continue

        title_entry: dict[str, str] = {"value": title}
        if has_value_from:
            title_entry["value_from"] = title_from
        worker["job_titles"].append(title_entry)

    return {"worker": worker}


def _job_title_forms_from_post(request: HttpRequest) -> list[JobTitleForm]:
    count = int(request.POST.get("job_titles_count", "0"))
    return [JobTitleForm(request.POST, prefix=f"job_titles-{index}") for index in range(count)]


def _job_title_forms_from_document(document: dict[str, Any]) -> list[JobTitleForm]:
    job_titles = document.get("worker", {}).get("job_titles", [])
    forms: list[JobTitleForm] = []
    for index, job_title in enumerate(job_titles):
        has_value_from = "value_from" in job_title
        forms.append(
            JobTitleForm(
                initial={
                    "value": job_title.get("value", ""),
                    "has_value_from": has_value_from,
                    "value_from": job_title.get("value_from", "") if has_value_from else "",
                },
                prefix=f"job_titles-{index}",
            )
        )
    return forms


def _build_worker_document_from_forms(worker_form: WorkerForm, title_forms: list[JobTitleForm]) -> dict[str, Any]:
    worker = {
        "worker_id": worker_form.cleaned_data["worker_id"],
        "full_name": worker_form.cleaned_data["full_name"],
        "email": worker_form.cleaned_data["email"],
        "department": worker_form.cleaned_data["department"],
        "job_titles": [],
    }

    for title_form in title_forms:
        cleaned = title_form.cleaned_data
        title_value = cleaned.get("value", "")
        if not title_value:
            continue

        title_entry: dict[str, str] = {"value": title_value}
        if cleaned.get("has_value_from"):
            value_from = cleaned.get("value_from")
            title_entry["value_from"] = value_from.isoformat() if value_from else ""
        worker["job_titles"].append(title_entry)

    return {"worker": worker}


def _collect_form_errors(worker_form: WorkerForm, title_forms: list[JobTitleForm]) -> list[str]:
    errors: list[str] = []
    for field, field_errors in worker_form.errors.items():
        field_obj = worker_form.fields.get(field)
        label = field_obj.label if field_obj else field
        for error in field_errors:
            errors.append(f"{label}: {error}")

    for index, title_form in enumerate(title_forms):
        for field, field_errors in title_form.errors.items():
            if field == "__all__":
                for error in field_errors:
                    errors.append(f"Job Title {index + 1}: {error}")
                continue
            field_obj = title_form.fields.get(field)
            label = field_obj.label if field_obj else field
            for error in field_errors:
                errors.append(f"Job Title {index + 1} {label}: {error}")
    return errors


def worker_form(request: HttpRequest) -> HttpResponse:
    error_messages: list[str] = []
    if request.method == "POST":
        worker_form_obj = WorkerForm(request.POST)
        title_form_list = _job_title_forms_from_post(request)

        is_valid = worker_form_obj.is_valid() and all(form.is_valid() for form in title_form_list)
        if not is_valid:
            document = _build_worker_payload_from_post(request)
            error_messages = _collect_form_errors(worker_form_obj, title_form_list)
            status_message = ""
        else:
            document = _build_worker_document_from_forms(worker_form_obj, title_form_list)
            save_worker_document(document)
            status_message = "Saved changes to data/worker.json."
    else:
        document = load_worker_document()
        worker_form_obj = WorkerForm(initial=document.get("worker", {}))
        title_form_list = _job_title_forms_from_document(document)
        status_message = ""

    worker = document.get("worker", {})
    job_titles = worker.get("job_titles", [])

    return render(
        request,
        "workers/worker_form.html",
        {
            "worker": worker,
            "job_titles": job_titles,
            "worker_form": worker_form_obj,
            "job_title_forms": title_form_list,
            "worker_json": json.dumps(document, indent=2),
            "status_message": status_message,
            "error_messages": error_messages,
            "data_file_path": str(Path("data") / "worker.json"),
        },
    )
