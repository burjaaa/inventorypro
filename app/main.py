from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import auth, categories, stock_movement
from app.routers import product as products_router
from app.routers import admin  

app = FastAPI(title="InventoryPro API")

app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(products_router.router)
app.include_router(stock_movement.router)
app.include_router(admin.router)

@app.get("/")
def root():
    return {"status": "ok", "project": "InventoryPro"}


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}    