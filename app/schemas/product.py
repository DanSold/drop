from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import Category, ProductCondition, Size


class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: Category
    size: Size
    condition: ProductCondition
    price: Decimal = Field(gt=0, le=10000, decimal_places=2)
    material: str | None = Field(default=None, max_length=120)
    description: str = Field(default="", max_length=2000)

    @field_validator("name", "description", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value

    @field_validator("material", mode="before")
    @classmethod
    def empty_material_is_none(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            value = value.strip()
        return value or None

    @field_validator("price", mode="before")
    @classmethod
    def accept_comma(cls, value):
        if isinstance(value, str):
            return value.strip().replace(",", ".")
        return value