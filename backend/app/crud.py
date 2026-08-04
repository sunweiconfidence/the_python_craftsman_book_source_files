from typing import Optional

from sqlalchemy.orm import Session

from app import models, schemas


def get_project(db: Session, project_id: int) -> Optional[models.Project]:
    return db.query(models.Project).filter(models.Project.id == project_id).first()


def get_projects(
    db: Session, skip: int = 0, limit: int = 100
) -> list[models.Project]:
    return db.query(models.Project).offset(skip).limit(limit).all()


def create_project(
    db: Session, project: schemas.ProjectCreate
) -> models.Project:
    db_project = models.Project(
        name=project.name,
        description=project.description,
        status=project.status,
    )
    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project


def update_project(
    db: Session, project_id: int, project: schemas.ProjectUpdate
) -> Optional[models.Project]:
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not db_project:
        return None
    update_data = project.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_project, key, value)
    db.commit()
    db.refresh(db_project)
    return db_project


def delete_project(db: Session, project_id: int) -> Optional[models.Project]:
    db_project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not db_project:
        return None
    db.delete(db_project)
    db.commit()
    return db_project
