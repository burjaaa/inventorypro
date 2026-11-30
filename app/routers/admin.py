from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.security import UserRole, require_roles
from app.database import get_db
from app.models.product import product
from app.models.stock_movement import StockMovement
from app.models.user import User  # adjust if your User model lives elsewhere

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_roles(UserRole.ADMIN))],
)


@router.get("/users")
def list_users(db: Session = Depends(get_db)):
    return db.query(User).order_by(User.id.asc()).all()


@router.patch("/users/{user_id}/role")
def update_user_role(user_id: int, role: UserRole, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")

    user.role = role
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/status")
def update_user_status(user_id: int, is_active: bool, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")

    user.is_active = is_active
    db.commit()
    db.refresh(user)
    return user


@router.get("/stats")
def get_admin_stats(db: Session = Depends(get_db)):
    total_products = db.query(func.count(product.id)).scalar() or 0
    low_stock_products = (
        db.query(func.count(product.id))
        .filter(
            product.is_active.is_(True),
            product.current_stock <= product.min_stock_level,
        )
        .scalar()
        or 0
    )

    since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    movements_24h = (
        db.query(func.count(StockMovement.id))
        .filter(StockMovement.created_at >= since_24h)
        .scalar()
        or 0
    )

    top_moved = (
        db.query(
            StockMovement.product_id,
            func.count(StockMovement.id).label("movement_count"),
        )
        .group_by(StockMovement.product_id)
        .order_by(func.count(StockMovement.id).desc())
        .limit(5)
        .all()
    )

    return {
        "total_products": total_products,
        "low_stock_products": low_stock_products,
        "movements_last_24h": movements_24h,
        "top_moved_products": [
            {"product_id": row.product_id, "movement_count": row.movement_count}
            for row in top_moved
        ],
    }