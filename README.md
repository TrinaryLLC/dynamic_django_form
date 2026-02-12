# Dynamic Django Form

This project provides a Django page that edits a worker record stored in a JSON file.
The form is dynamic for nested `job_titles` and writes all edits back to disk.

## Prerequisites

- Python 3.12+
- `uv` (recommended) or another way to install dependencies

## Setup

```bash
uv sync
```

## Run

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

## Worker JSON Structure

The persisted document is `data/worker.json` and has this shape:

```json
{
  "worker": {
    "worker_id": "W-1001",
    "full_name": "Jordan Lee",
    "email": "jordan.lee@example.com",
    "department": "Engineering",
    "job_titles": [
      { "value": "Software Engineer I", "value_from": "2021-06-01" },
      { "value": "Software Engineer II", "value_from": "2023-01-15" },
      { "value": "Senior Software Engineer" }
    ]
  }
}
```

Important rules:

- `job_titles` is an array of objects under `worker`.
- Every job title must include `value`.
- `value_from` is optional.
- For the current job title, omit `value_from` entirely if unknown/current.

## Dynamic Form Behavior

The UI is served from `templates/workers/worker_form.html` and adapts to the JSON data:

- Top-level worker fields (`worker_id`, `full_name`, `email`, `department`) are rendered as normal inputs.
- Job titles render as repeated rows based on `worker.job_titles.length`.
- Each row always shows `value` input.
- Each row always shows a row-level remove button.
- If that row has a `value_from` key, the date input is shown plus `Remove value_from`.
- If that row does not have `value_from`, only `Add value_from` is shown.
- Clicking `Add Job Title` appends a new row with only `value` (no `value_from` key).
- Row indexing is automatically renumbered after add/remove/toggle operations.

### How row naming works

Rows are posted using indexed field names:

- `job_titles-0-value`
- `job_titles-0-has_value_from`
- `job_titles-0-value_from` (only meaningful when `has_value_from = 1`)
- ...
- `job_titles_count` tracks total rows to parse server-side.

This indexing lets the backend reconstruct the nested array in order.

## Validation Model (Pydantic)

Validation is implemented with Pydantic models in `workers/schemas.py`:

- `JobTitle`: requires `value`, optional `value_from`
- `Worker`: validates worker fields and email format
- `WorkerDocument`: root wrapper containing `worker`

Validation is used in both directions:

- On load (`GET`), JSON from `data/worker.json` is validated before rendering.
- On submit (`POST`), form payload is validated before writing.

## Write-Back Behavior (POST -> JSON)

Write-back is implemented in `workers/views.py`:

1. `worker_form` receives `POST`.
2. `_build_worker_payload_from_post` constructs a candidate nested document from form inputs.
3. `parse_worker_document` validates that payload with `WorkerDocument.model_validate(...)`.
4. If valid, data is serialized with `model_dump(exclude_none=True)`.
5. `save_worker_document` writes the full document to `data/worker.json` using pretty JSON (`indent=2`).

Behavioral details:

- Empty title rows are skipped.
- A title row with `has_value_from = 0` is saved as `{ "value": "..." }`.
- A title row with `has_value_from = 1` is saved as `{ "value": "...", "value_from": "YYYY-MM-DD or empty" }`.
- `value_from` is omitted entirely when not present (`exclude_none=True`).
- Save is full-document replacement (not partial patching of the file).

### Invalid submission behavior

- If validation fails, the JSON file is not modified.
- Validation messages are rendered at the top of the form.
- The submitted values remain visible in the form for correction.

## Live JSON Preview

The page includes a client-side preview panel (`<pre id="json-preview">`) that:

- updates on every input event
- mirrors current form state
- follows the same optional-key rule for `value_from`

This preview is for visibility only; persisted output is produced by server-side POST parsing.

## Testing

Run:

```bash
python manage.py test
```

Current tests in `workers/tests.py` cover:

- default file creation and optional `value_from` omission for current title
- write-back behavior for mixed rows (with and without `value_from`)
- invalid POST does not overwrite existing JSON

## Relevant Files

- `workers/views.py`: load, parse, and save JSON
- `workers/schemas.py`: Pydantic data contract and validation rules
- `workers/tests.py`: integration tests for load/validate/write behavior
- `templates/workers/worker_form.html`: dynamic form UI and client-side row behavior
- `data/worker.json`: persisted worker data
- `dynamic_django_form/urls.py` and `workers/urls.py`: route `/` to the form page
