from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    require_admin,
    require_manager_or_above,
    require_staff_or_above,
)
from app.database import get_db
from app.models import Category
from app.models.product import product as ProductModel
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate

router = APIRouter(prefix="/products", tags=["products"])


def _ensure_category_exists(db: Session, category_id: int | None) -> None:
    if category_id is not None and db.get(Category, category_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )


def _apply_product_updates(
    db: Session,
    item: ProductModel,
    updates: dict,
) -> ProductModel:
    # Block direct stock mutations so current_stock only changes via StockMovement
    updates.pop("current_stock", None)

    if "category_id" in updates:
        _ensure_category_exists(db, updates["category_id"])

    for field, value in updates.items():
        setattr(item, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Update conflicts with an existing product (such as duplicate SKU)",
        )
    db.refresh(item)
    return item


@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_manager_or_above)],
)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    _ensure_category_exists(db, payload.category_id)
    new_product = ProductModel(**payload.model_dump())
    db.add(new_product)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        orig = exc.orig
        pgcode = getattr(orig, "pgcode", None)
        message = str(orig).lower()

        if pgcode == "23505" and "sku" in message:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"product with sku '{payload.sku}' already exists",
            )
        if pgcode == "23503" and "category_id" in message:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="invalid category_id",
            )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error while creating product",
        )

    db.refresh(new_product)
    return new_product


@router.get(
    "/",
    response_model=list[ProductResponse],
    dependencies=[Depends(require_staff_or_above)],
)
def list_products(db: Session = Depends(get_db)):
    stmt = select(ProductModel).order_by(ProductModel.id)
    return list(db.scalars(stmt).all())


@router.get(
    "/low-stock",
    response_model=list[ProductResponse],
    dependencies=[Depends(require_staff_or_above)],
)
def get_low_stock_products(db: Session = Depends(get_db)):
    stmt = (
        select(ProductModel)
        .where(
            ProductModel.is_active.is_(True),
            ProductModel.current_stock <= ProductModel.min_stock_level,
        )
        .order_by(ProductModel.id)
    )
    return list(db.scalars(stmt).all())


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_staff_or_above)],
)
def get_product(product_id: int, db: Session = Depends(get_db)):
    item = db.get(ProductModel, product_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="product not found")
    return item


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_manager_or_above)],
)
def patch_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
):
    item = db.get(ProductModel, product_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="product not found")

    updates = payload.model_dump(exclude_unset=True)
    return _apply_product_updates(db, item, updates)


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    dependencies=[Depends(require_manager_or_above)],
)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
):
    item = db.get(ProductModel, product_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="product not found")

    updates = payload.model_dump(exclude_unset=True)
    return _apply_product_updates(db, item, updates)


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    item = db.get(ProductModel, product_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="product not found")

    item.is_active = False
    db.commit()