import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from typing import Dict, Any
from app.core.auth import authenticate_request as get_current_user
from app.core.database_pool import DATABASE_ERRORS, db_pool

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/properties")
async def get_properties(current_user: dict = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Lists the properties of the signed-in user's company.
    """
    tenant_id = getattr(current_user, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=403, detail="Your account is not linked to a company")

    query = text("SELECT id, name FROM properties WHERE tenant_id = :tenant_id ORDER BY name")

    try:
        async with db_pool.get_session() as session:
            result = await session.execute(query, {"tenant_id": tenant_id})
            items = [{"id": row.id, "name": row.name} for row in result]
    except DATABASE_ERRORS as e:
        logger.error(f"Property list failed (tenant: {tenant_id}): {e}")
        raise HTTPException(status_code=503, detail="Properties are temporarily unavailable")

    return {"items": items, "total": len(items)}
