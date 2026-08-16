# -*- coding: utf-8 -*-
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: int
    name: str
    email: str
    department: str | None = None
    salary: int | None = None
    row_number: int


class RowError(BaseModel):
    row_number: int
    message: str


class UploadSummary(BaseModel):
    batch_id: int
    filename: str
    total_rows: int
    success_rows: int
    failed_rows: int
    errors: list[RowError] = []


class ImportBatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    total_rows: int
    success_rows: int
    failed_rows: int
    created_at: datetime
