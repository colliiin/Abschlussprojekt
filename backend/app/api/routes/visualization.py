from fastapi import APIRouter

from app.schemas.visualization import (
    SignalVisualizationRequest,
    SignalVisualizationResponse,
)
from app.services.visualization_service import build_signal_visualization_response


router = APIRouter(tags=["visualization"])


@router.post(
    "/workspaces/{workspace_id}/visualization/signals",
    response_model=SignalVisualizationResponse,
)
def read_signal_visualization(
    workspace_id: str,
    payload: SignalVisualizationRequest,
) -> SignalVisualizationResponse:
    return build_signal_visualization_response(
        workspace_id=workspace_id,
        selected_dbc=payload.selected_dbc,
        signal_ids=payload.signal_ids,
    )
