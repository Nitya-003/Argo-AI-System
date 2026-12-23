"""REST endpoints for natural-language ARGO query execution and history."""

from typing import List

from fastapi import APIRouter, Depends, Query

from backend.api.deps import get_query_service
from backend.auth.dependencies import get_current_active_user
from backend.models.user import User
from backend.schemas.query import NLQueryRequest, NLQueryResponse, QueryLogRead
from backend.services.query_service import QueryService

router = APIRouter(prefix="/queries", tags=["Natural Language Queries"])


@router.post("/analyze", response_model=NLQueryResponse, summary="Run a natural-language ARGO query")
def analyze_nl_query(
    payload: NLQueryRequest,
    service: QueryService = Depends(get_query_service),
    current_user: User = Depends(get_current_active_user),
) -> NLQueryResponse:
    """Translate a natural-language question into parameterized SQL queries against ARGO tables."""
    return service.execute_nl_query(payload=payload, user_id=current_user.id)


@router.get("/history", response_model=List[QueryLogRead], summary="Get query audit history")
def get_query_history(
    limit: int = Query(default=25, ge=1, le=100),
    service: QueryService = Depends(get_query_service),
    current_user: User = Depends(get_current_active_user),
) -> List[QueryLogRead]:
    """Retrieve query execution logs for the authenticated user."""
    return service.list_query_history(limit=limit, user_id=current_user.id)
