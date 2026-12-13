"""Read saved what-if scenario results; nothing is simulated on request."""

from fastapi import APIRouter, HTTPException

from app.api.errors import ErrorDetail, not_found
from app.integrations import scenario as results
from app.schemas.scenario import ScenarioDetail, ScenarioSet

SCENARIOS_UNAVAILABLE = {"model": ErrorDetail, "description": "Scenario results are unavailable"}

router = APIRouter(prefix="/api/v1/scenarios", tags=["scenarios"], responses={503: SCENARIOS_UNAVAILABLE})


def _load() -> dict:
    try:
        return results.load_results()
    except results.ScenarioResultsUnavailable:
        raise HTTPException(status_code=503, detail="Scenario results are unavailable") from None


@router.get("")
def list_scenarios() -> ScenarioSet:
    return ScenarioSet.model_validate(_load())


@router.get("/{scenario_id}", responses=not_found("Scenario not found"))
def detail(scenario_id: str) -> ScenarioDetail:
    scenario = next((item for item in _load()["scenarios"] if item["scenario_id"] == scenario_id), None)
    if scenario is None:
        raise HTTPException(status_code=404, detail="Scenario not found")
    try:
        products = results.load_products(scenario_id)
    except results.ScenarioResultsUnavailable:
        raise HTTPException(status_code=503, detail="Scenario results are unavailable") from None
    return ScenarioDetail.model_validate({**scenario, "products": products})
