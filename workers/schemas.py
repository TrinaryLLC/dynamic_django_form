from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class JobTitle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: str = Field(min_length=1)
    value_from: str | None = None


class Worker(BaseModel):
    model_config = ConfigDict(extra="forbid")

    worker_id: str = Field(min_length=1)
    full_name: str = Field(min_length=1)
    email: str = Field(min_length=3, pattern=r".+@.+\..+")
    department: str = Field(min_length=1)
    job_titles: list[JobTitle]


class WorkerDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")

    worker: Worker
