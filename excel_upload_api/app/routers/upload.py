# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Employee, ImportBatch
from ..schemas import EmployeeOut, ImportBatchOut, RowError, UploadSummary
from ..services.excel_parser import RowValidationError, parse_excel, validate_row

router = APIRouter(prefix="/api", tags=["excel"])


@router.post("/upload", response_model=UploadSummary, status_code=status.HTTP_201_CREATED)
async def upload_excel(
    file: UploadFile = File(...), db: Session = Depends(get_db)
) -> UploadSummary:
    """上传 Excel 文件，解析并将有效数据写入数据库。"""
    filename = file.filename or "upload.xlsx"
    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="文件内容为空")
    if len(content) > settings.max_upload_size:
        raise HTTPException(status_code=413, detail="文件大小超过限制")

    try:
        _, data_rows = parse_excel(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail="无法解析 Excel 文件") from exc

    batch = ImportBatch(filename=filename, total_rows=len(data_rows))
    errors: list[RowError] = []
    success_count = 0

    for index, raw_row in enumerate(data_rows, start=2):
        try:
            validated = validate_row(index, raw_row)
        except RowValidationError as exc:
            errors.append(RowError(row_number=exc.row_number, message=exc.message))
            continue

        batch.records.append(
            Employee(
                name=validated["name"],
                email=validated["email"],
                department=validated["department"],
                salary=validated["salary"],
                row_number=index,
            )
        )
        success_count += 1

    batch.success_rows = success_count
    batch.failed_rows = len(data_rows) - success_count

    db.add(batch)
    db.commit()
    db.refresh(batch)

    return UploadSummary(
        batch_id=batch.id,
        filename=batch.filename,
        total_rows=batch.total_rows,
        success_rows=batch.success_rows,
        failed_rows=batch.failed_rows,
        errors=errors,
    )


@router.get("/batches", response_model=list[ImportBatchOut])
def list_batches(
    skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
) -> list[ImportBatch]:
    """分页查询历史导入批次。"""
    limit = max(0, min(limit, 1000))
    return list(db.scalars(select(ImportBatch).order_by(ImportBatch.id.desc()).offset(skip).limit(limit)))


@router.get("/batches/{batch_id}/records", response_model=list[EmployeeOut])
def list_batch_records(
    batch_id: int, db: Session = Depends(get_db)
) -> list[Employee]:
    """查询某个批次导入的员工记录。"""
    batch = db.get(ImportBatch, batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="批次不存在")
    return list(
        db.scalars(
            select(Employee)
            .where(Employee.batch_id == batch_id)
            .order_by(Employee.row_number)
        )
    )


@router.get("/records", response_model=list[EmployeeOut])
def list_records(
    skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
) -> list[Employee]:
    """分页查询所有已导入的员工记录。"""
    limit = max(0, min(limit, 1000))
    return list(db.scalars(select(Employee).order_by(Employee.id).offset(skip).limit(limit)))
