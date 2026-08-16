# -*- coding: utf-8 -*-
import re
from collections.abc import Iterable
from io import BytesIO

from openpyxl import load_workbook

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# 允许的列名（第一行表头），与 models.Employee 字段一一对应
EXPECTED_HEADERS = ("name", "email", "department", "salary")


class RowValidationError(Exception):
    """单行数据校验失败时抛出。"""

    def __init__(self, row_number: int, message: str) -> None:
        self.row_number = row_number
        self.message = message
        super().__init__(message)


def validate_row(row_number: int, row: dict[str, object]) -> dict[str, object]:
    """校验单行数据，返回规整后的字段字典，失败时抛出 RowValidationError。"""
    name = str(row.get("name") or "").strip()
    email = str(row.get("email") or "").strip()
    department = str(row.get("department") or "").strip() or None
    salary_raw = row.get("salary")

    if not name:
        raise RowValidationError(row_number, "name 不能为空")
    if not email:
        raise RowValidationError(row_number, "email 不能为空")
    if not EMAIL_PATTERN.match(email):
        raise RowValidationError(row_number, f"email 格式非法: {email}")

    salary: int | None = None
    if salary_raw not in (None, ""):
        try:
            salary = int(salary_raw)
        except (TypeError, ValueError):
            raise RowValidationError(
                row_number, f"salary 必须是整数: {salary_raw}"
            ) from None

    return {
        "name": name,
        "email": email,
        "department": department,
        "salary": salary,
    }


def parse_headers(headers: Iterable[object]) -> list[str]:
    """规整表头，去空白并统一小写。"""
    normalized = [str(h).strip().lower() if h is not None else "" for h in headers]
    missing = [h for h in EXPECTED_HEADERS if h not in normalized]
    if missing:
        raise ValueError(f"缺少必需列: {', '.join(missing)}")
    return normalized


def parse_excel(content: bytes) -> tuple[list[str], list[dict[str, object]]]:
    """解析 Excel 字节流，返回 (表头列表, 数据行列表)。"""
    workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    try:
        sheet = workbook.active
        rows = sheet.iter_rows(values_only=True)
        try:
            header_values = next(rows)
        except StopIteration:
            raise ValueError("Excel 文件为空") from None

        headers = parse_headers(header_values)
        data_rows: list[dict[str, object]] = []
        for values in rows:
            if values is None or all(v in (None, "") for v in values):
                continue
            data_rows.append(dict(zip(headers, values)))
        return headers, data_rows
    finally:
        workbook.close()
