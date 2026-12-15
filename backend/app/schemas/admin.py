from typing import Literal
from pydantic import BaseModel, Field, model_validator

from app.schemas.user import UserRead

AdminCategoryType = Literal["ewaste", "component"]
AdminCollectionStatus = Literal["PENDING", "ASSIGNED", "IN_TRANSIT", "COMPLETED", "CANCELLED", "REJECTED"]


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminCollectionUpdate(BaseModel):
    assigned_agent_id: str | None = None
    status: AdminCollectionStatus | None = None

    @model_validator(mode="after")
    def require_an_update(self) -> "AdminCollectionUpdate":
        if not self.model_fields_set:
            raise ValueError("Provide an agent assignment or collection status.")
        return self


class AdminCategoryCreate(BaseModel):
    category_type: AdminCategoryType
    name: str = Field(min_length=2, max_length=120)


class AdminCategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_an_update(self) -> "AdminCategoryUpdate":
        if self.name is None and self.is_active is None:
            raise ValueError("Provide a category name or active state.")
        return self


class AdminCategoryRead(BaseModel):
    id: str
    category_type: AdminCategoryType
    name: str
    is_active: bool


class AdminUserPage(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: list[UserRead]
