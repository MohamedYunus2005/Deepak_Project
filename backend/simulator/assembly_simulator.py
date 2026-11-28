"""
Battery Assembly Vision - Assembly Simulator
Generates synthetic battery assembly scenarios for testing.
Clearly labeled as SIMULATED - not real AI detections.
"""
import uuid
import random
import time
from datetime import datetime
from typing import List, Dict, Optional

# Battery component definitions for simulation
BATTERY_COMPONENTS = [
    {"id": 0, "name": "battery_cell", "color": "#00D4B4"},
    {"id": 1, "name": "battery_casing", "color": "#0096FF"},
    {"id": 2, "name": "battery_module", "color": "#FF6400"},
    {"id": 3, "name": "connector", "color": "#00FF64"},
    {"id": 4, "name": "busbar", "color": "#C800FF"},
    {"id": 5, "name": "bms_board", "color": "#FFC800"},
    {"id": 6, "name": "battery_tray", "color": "#0064FF"},
]

SCENARIOS = {
    "normal": {
        "label": "Normal Assembly",
        "description": "All expected components present and correctly positioned.",
        "expected_status": "PASS",
        "component_set": [0, 1, 2, 3, 4, 5, 6],
        "fault_description": None,
    },
    "missing_component": {
        "label": "Missing Component",
        "description": "BMS board is absent from the assembly.",
        "expected_status": "FAIL",
        "component_set": [0, 1, 2, 3, 4, 6],  # no BMS board (5)
        "fault_description": "Missing: bms_board",
    },
    "rotated": {
        "label": "Rotated Component",
        "description": "Battery cell detected at unexpected orientation angle.",
        "expected_status": "WARN",
        "component_set": [0, 1, 2, 3, 4, 5, 6],
        "fault_description": "Rotation anomaly: battery_cell",
    },
    "wrong_sequence": {
        "label": "Incorrect Assembly Sequence",
        "description": "Connectors installed before battery module - sequence violation.",
        "expected_status": "FAIL",
        "component_set": [0, 1, 3, 4, 5, 6],  # module missing (installed out of order)
        "fault_description": "Sequence error: connector before battery_module",
    },
}

# Deterministic layout positions for 800x600 canvas (normalized 0-1)
COMPONENT_POSITIONS = {
    0: (0.1, 0.1, 0.35, 0.45),   # battery_cell
    1: (0.05, 0.05, 0.95, 0.95), # battery_casing (outer)
    2: (0.1, 0.5, 0.6, 0.9),     # battery_module
    3: (0.65, 0.1, 0.9, 0.35),   # connector
    4: (0.65, 0.4, 0.95, 0.6),   # busbar
    5: (0.65, 0.65, 0.95, 0.9),  # bms_board
    6: (0.38, 0.1, 0.62, 0.9),   # battery_tray
}

CANVAS_W = 800
CANVAS_H = 600


def _make_box(comp_id: int, jitter: float = 0.0, seed: Optional[int] = None) -> Dict:
    """Create a bounding box entry for a component."""
    if seed is not None:
        random.seed(seed + comp_id)
    nx1, ny1, nx2, ny2 = COMPONENT_POSITIONS[comp_id]
    # Add jitter
    j = jitter
    nx1 += random.uniform(-j, j)
    ny1 += random.uniform(-j, j)
    nx2 += random.uniform(-j, j)
    ny2 += random.uniform(-j, j)
    nx1, nx2 = max(0, min(nx1, 1)), max(0, min(nx2, 1))
    ny1, ny2 = max(0, min(ny1, 1)), max(0, min(ny2, 1))

    comp = BATTERY_COMPONENTS[comp_id]
    conf = random.uniform(0.78, 0.98)
    return {
        "x1": nx1 * CANVAS_W,
        "y1": ny1 * CANVAS_H,
        "x2": nx2 * CANVAS_W,
        "y2": ny2 * CANVAS_H,
        "class_id": comp_id,
        "class_name": comp["name"],
        "confidence": round(conf, 4),
        "color": comp["color"],
        "simulated": True,
    }


def run_simulation(scenario_name: str = "normal", seed: Optional[int] = None) -> Dict:
    """
    Run a synthetic assembly simulation scenario.
    Returns a structured result clearly marked as simulated.
    """
    if scenario_name not in SCENARIOS:
        scenario_name = "normal"

    scenario = SCENARIOS[scenario_name]
    if seed is None:
        seed = random.randint(0, 9999)

    # Simulate processing delay
    t_start = time.perf_counter()
    time.sleep(0.1)  # simulate small processing time

    detections = []
    class_counts: Dict[str, int] = {}

    for comp_id in scenario["component_set"]:
        jitter = 0.02 if scenario_name == "rotated" and comp_id == 0 else 0.005
        box = _make_box(comp_id, jitter=jitter, seed=seed)
        detections.append(box)
        name = box["class_name"]
        class_counts[name] = class_counts.get(name, 0) + 1

    t_end = time.perf_counter()

    # Determine expected vs detected
    expected_comp_names = {BATTERY_COMPONENTS[i]["name"] for i in range(7)}
    detected_comp_names = set(class_counts.keys())
    missing = expected_comp_names - detected_comp_names

    result = {
        "simulation_id": str(uuid.uuid4())[:8],
        "timestamp": datetime.now().isoformat(),
        "scenario": scenario_name,
        "scenario_label": scenario["label"],
        "description": scenario["description"],
        "expected_status": scenario["expected_status"],
        "fault_description": scenario["fault_description"],
        "detections": detections,
        "total_detections": len(detections),
        "class_counts": class_counts,
        "missing_components": list(missing),
        "processing_time_ms": round((t_end - t_start) * 1000, 2),
        "canvas_width": CANVAS_W,
        "canvas_height": CANVAS_H,
        "is_simulated": True,
        "simulation_warning": (
            "⚠️ SIMULATED DATA: This is a synthetic assembly simulation. "
            "Results do not represent real-world AI accuracy. "
            "For actual inspection, use the Image or Video inspection pages."
        ),
        "seed": seed,
    }

    return result


def list_scenarios() -> List[Dict]:
    """Return all available scenarios."""
    return [
        {
            "id": k,
            "label": v["label"],
            "description": v["description"],
            "expected_status": v["expected_status"],
        }
        for k, v in SCENARIOS.items()
    ]
