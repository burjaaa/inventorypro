from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

from app.models.stock_movement import MovementType

class StockMovementCreate(BaseModel):
    product_id: int
    movement_type: MovementType
    quantity: int = Field(..., gt=0)
    reason: str | None = Field(default=None, max_length=255)


class StockMovementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    movement_type: MovementType
    quantity: int
    previous_stock: int
    new_stock: int
    reason: str | None
    performed_by: int | None
    created_at: datetime