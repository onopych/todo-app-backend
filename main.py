from uuid import uuid4
from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import create_engine, select
from sqlalchemy.orm import (
    sessionmaker, Mapped,
    DeclarativeBase, mapped_column, Session,
)
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ['DATABASE_URL']
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    id: Mapped[str] = mapped_column(
        primary_key=True,
        default=lambda: str(uuid4()),
    )


class TaskORM(Base):
    __tablename__ = 'tasks'

    title: Mapped[str]
    completed: Mapped[bool] = mapped_column(default=False)


class CategoryORM(Base):
    __tablename__ = 'categories'

    name: Mapped[str]


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3000'],
    allow_methods=['*'],
)


class TaskSchema(BaseModel):
    id: str
    title: str
    completed: bool


class TaskCreateSchema(BaseModel):
    title: str


class TaskUpdateSchema(BaseModel):
    title: str | None = None
    completed: bool | None = None


class CategorySchema(BaseModel):
    id: str
    name: str


class CategoryCreateSchema(BaseModel):
    name: str


class CategoryUpdateSchema(BaseModel):
    name: str | None = None


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def task_orm_to_model(task_orm: TaskORM) -> TaskSchema:
    return TaskSchema(
        id=task_orm.id,
        title=task_orm.title,
        completed=task_orm.completed,
    )


def category_orm_to_model(category_orm: CategoryORM) -> CategorySchema:
    return CategorySchema(
        id=category_orm.id,
        name=category_orm.name,
    )


@app.get('/tasks')
def get_tasks(db: Session = Depends(get_db)) -> list[TaskSchema]:
    tasks_from_db = db.scalars(select(TaskORM)).all()
    return [task_orm_to_model(task) for task in tasks_from_db]


@app.post('/tasks', status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreateSchema,
    db: Session = Depends(get_db),
) -> TaskSchema:
    new_task_orm = TaskORM(title=payload.title, completed=False)
    db.add(new_task_orm)
    db.commit()
    return task_orm_to_model(new_task_orm)


@app.patch('/tasks/{task_id}')
def update_task(
    task_id: str,
    payload: TaskUpdateSchema,
    db: Session = Depends(get_db),
) -> TaskSchema:
    task_for_update = db.get(entity=TaskORM, ident=task_id)
    if task_for_update is not None:
        if payload.title is not None:
            task_for_update.title = payload.title
        if payload.completed is not None:
            task_for_update.completed = payload.completed
        db.commit()
        return task_orm_to_model(task_for_update)
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Task not found')


@app.delete('/tasks/{task_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str, db: Session = Depends(get_db)) -> None:
    task_for_delete = db.get(entity=TaskORM, ident=task_id)
    if task_for_delete is not None:
        db.delete(task_for_delete)
        db.commit()
        return
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Task not found')


@app.get('/categories')
def get_categories(db: Session = Depends(get_db)) -> list[CategorySchema]:
    categories_from_db = db.scalars(select(CategoryORM)).all()
    return [category_orm_to_model(category)
        for category in categories_from_db]


@app.post('/categories', status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreateSchema,
    db: Session = Depends(get_db),
) -> CategorySchema:
    new_category = CategoryORM(name=payload.name)
    db.add(new_category)
    db.commit()
    return category_orm_to_model(new_category)


@app.patch('/categories/{category_id}')
def update_category(
    category_id: str,
    payload: CategoryUpdateSchema,
    db: Session = Depends(get_db),
) -> CategorySchema:
    category_for_update = db.get(entity=CategoryORM, ident=category_id)
    if category_for_update is not None:
        if payload.name is not None:
            category_for_update.name = payload.name
        db.commit()
        return category_orm_to_model(category_for_update)
    raise HTTPException(
        status.HTTP_404_NOT_FOUND,
        detail='Category not found',
    )


@app.delete(
    '/categories/{category_id}',
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_category(category_id: str, db: Session = Depends(get_db)) -> None:
    category_for_delete = db.get(entity=CategoryORM, ident=category_id)
    if category_for_delete is not None:
        db.delete(category_for_delete)
        db.commit()
        return
    raise HTTPException(
        status.HTTP_404_NOT_FOUND,
        detail='Category not found',
    )
