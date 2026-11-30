from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    sku: str = Field(..., min_length=1, max_length=50)
    description: str | None = None
    category_id: int | None = None
    unit: str = Field(default="pcs", min_length=1, max_length=20)
    current_stock: int = Field(default=0, ge=0)
    min_stock_level: int = Field(default=5, ge=0)
    price: Decimal | None = Field(default=None, ge=0)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    sku: str | None = Field(default=None, min_length=1, max_length=50)
    description: str | None = None
    category_id: int | None = None
    unit: str | None = Field(default=None, min_length=1, max_length=20)
    min_stock_level: int | None = Field(default=None, ge=0)
    price: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sku: str
    description: str | None
    category_id: int | None
    unit: str
    current_stock: int
    min_stock_level: int
    price: Decimal | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
