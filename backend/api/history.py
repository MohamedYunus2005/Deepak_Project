"""
Battery Assembly Vision - History API
"""
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from ..services import history_service

router = APIRouter()


@router.get("/v1/history")
async def get_history(limit: int = Query(50, le=200), offset: int = Query(0, ge=0)):
    history = history_service.get_history(limit=limit, offset=offset)
    return JSONResponse({
        "total": len(history_service.get_history(limit=1000)),
        "offset": offset,
        "limit": limit,
        "entries": history,
    })


@router.get("/v1/history/{inspection_id}")
async def get_inspection_result(inspection_id: str):
    result = history_service.get_result(inspection_id)
    if not result:
        raise HTTPException(status_code=404, detail="Inspection not found")
    return JSONResponse(result)
