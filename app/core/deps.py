from fastapi import Depends, HTTPException, status

from app.routers.auth import read_current_user

def require_admin(current_user=Depends(read_current_user)):
    if getattr(current_user, 'role', None) != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="admin required"
        )
    return current_user