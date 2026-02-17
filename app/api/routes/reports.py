"""Reports endpoints (profits, etc.). Owner and Purchasing only."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.permissions import CanSeeProfits
from app.crud.reports import get_profits_report
from app.schemas.reports import ProfitsReportResponse

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/profits", response_model=ProfitsReportResponse)
async def get_profits(
    _role: CanSeeProfits,
    db: AsyncSession = Depends(get_db),
) -> ProfitsReportResponse:
    """
    Total spend from completed POs and per-vendor breakdown.
    Only Owner and Purchasing can access. (No sales data in system, so 'profit' is cost view.)
    """
    return await get_profits_report(db)
