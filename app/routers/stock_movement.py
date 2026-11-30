from fastapi import APIRouter, Depends, HTTPException, Query, status, BackgroundTasks
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import UserRole
from app.models.product import product
from app.models.stock_movement import MovementType, StockMovement
from app.schemas.stock_movement import StockMovementCreate, StockMovementResponse
from app.services.notification_service import notify_low_stock

from app.core.security import get_current_user, require_roles

router = APIRouter(prefix="/stock-movements", tags=["Stock Movements"])


@router.post(
    "/",
    response_model=StockMovementResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_stock_movement(
    payload: StockMovementCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
):
    db_product: product | None = db.query(product).filter(product.id == payload.product_id).first()
    if not db_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"product with id {payload.product_id} not found",
    )

    previous_stock: int = int(db_product.current_stock)

    if payload.movement_type == MovementType.IN:
        new_stock = previous_stock + payload.quantity
    elif payload.movement_type == MovementType.OUT:
        if previous_stock < payload.quantity:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"insufficient stock: current stock is {previous_stock}, "
                    f"requested {payload.quantity}"
                ),
            )
        new_stock = previous_stock - payload.quantity
    elif payload.movement_type == MovementType.ADJUSTMENT:
     
        new_stock = payload.quantity
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="unsupported movement_type",
        )

    movement = StockMovement(
        product_id=db_product.id,
        movement_type=payload.movement_type,
        quantity=payload.quantity,
        previous_stock=previous_stock,
        new_stock=new_stock,
        reason=payload.reason,
        performed_by=getattr(current_user, "id", None),
    )

    db_product.current_stock = new_stock
    db.add(movement)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        orig = exc.orig
        pgcode = getattr(orig, "pgcode", None)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"integrity error (pgcode={pgcode}): {orig}",
        ) from exc

    db.refresh(movement)

    if db_product.current_stock <= db_product.min_stock_level:
        background_tasks.add_task(
            notify_low_stock,
            product_id=db_product.id,
            product_name=db_product.name,
            sku=db_product.sku,
            current_stock=db_product.current_stock,
            min_stock_level=db_product.min_stock_level,
        )
    return movement

    

@router.get("/", response_model=list[StockMovementResponse])
def list_stock_movements(
    product_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
):
    query = db.query(StockMovement)
    if product_id is not None:
        query = query.filter(StockMovement.product_id == product_id)
    return query.order_by(StockMovement.id.desc()).all()