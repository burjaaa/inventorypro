from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.routers import product
from app.routers import auth
from app.routers import categories

app = FastAPI(title="InventoryPro API")
app.include_router(product.router)
app.include_router(auth.router)
app.include_router(categories.router)

@app.get("/")
def root():
    return {"status": "ok", "project": "InventoryPro"}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "conneced"}