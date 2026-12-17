"""Pydantic schemas for request and path validation."""

from pydantic import BaseModel, Field


class ColumnCreate(BaseModel):
    id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=100)


class ColumnAdd(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    id: int | None = Field(default=None, ge=1)


class BoardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    id: str | None = Field(default=None, max_length=100, pattern=r"[\w-]+")
    columns: list[ColumnCreate] | None = None


class TaskCreate(BaseModel):
    column_id: int
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(default="", max_length=2000)


class TaskMove(BaseModel):
    column_id: int
