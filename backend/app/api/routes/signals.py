from typing import Annotated

from fastapi import APIRouter, Query

from app.schemas.signal import SignalCatalogResponse
from app.services.signal_service import build_signal_catalog_response


router = APIRouter(tags=["signals"])


@router.get("/workspaces/{workspace_id}/signals", response_model=SignalCatalogResponse)
def read_workspace_signals(
    workspace_id: str,
    selected_dbc: Annotated[str | None, Query()] = None,
) -> SignalCatalogResponse:
    return build_signal_catalog_response(
        workspace_id=workspace_id,
        selected_dbc=selected_dbc,
    )
