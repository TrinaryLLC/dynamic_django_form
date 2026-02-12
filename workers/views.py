import json
from pathlib import Path
from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from pydantic import ValidationError

from workers.schemas import WorkerDocument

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
            {"value": "Senior Software Engineer"},
        ],
    }
}


def load_worker_document() -> dict[str, Any]:
    if DATA_FILE.exists():
        with DATA_FILE.open("r", encoding="utf-8") as file_obj:
            loaded = json.load(file_obj)
        return WorkerDocument.model_validate(loaded).model_dump(exclude_none=True)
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


def parse_worker_document(request: HttpRequest) -> tuple[dict[str, Any] | None, list[str]]:
    payload = _build_worker_payload_from_post(request)
    try:
        parsed = WorkerDocument.model_validate(payload)
    except ValidationError as exc:
        return None, [error["msg"] for error in exc.errors()]
    return parsed.model_dump(exclude_none=True), []


def worker_form(request: HttpRequest) -> HttpResponse:
    error_messages: list[str] = []
    if request.method == "POST":
        document, error_messages = parse_worker_document(request)
        if document is None:
            document = _build_worker_payload_from_post(request)
            status_message = ""
        else:
            save_worker_document(document)
            status_message = "Saved changes to data/worker.json."
    else:
        document = load_worker_document()
        status_message = ""

    worker = document.get("worker", {})
    job_titles = worker.get("job_titles", [])

    return render(
        request,
        "workers/worker_form.html",
        {
            "worker": worker,
            "job_titles": job_titles,
            "worker_json": json.dumps(document, indent=2),
            "status_message": status_message,
            "error_messages": error_messages,
            "data_file_path": str(Path("data") / "worker.json"),
        },
    )
