"""
Battery Assembly Vision - Simulator API
"""
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
from ..simulator.assembly_simulator import run_simulation, list_scenarios

router = APIRouter()


class SimulatorRequest(BaseModel):
    scenario: str = "normal"
    seed: Optional[int] = None


@router.get("/v1/simulator/scenarios")
async def get_scenarios():
    return JSONResponse({"scenarios": list_scenarios()})


@router.post("/v1/simulator/run")
async def run_simulator(request: SimulatorRequest):
    result = run_simulation(scenario_name=request.scenario, seed=request.seed)
    return JSONResponse(result)
