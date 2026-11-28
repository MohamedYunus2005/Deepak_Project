"""
Battery Assembly Vision - Reports API
"""
import csv
import json
import io
from fastapi import APIRouter
from fastapi.responses import JSONResponse, StreamingResponse
from ..services import history_service

router = APIRouter()


@router.get("/v1/reports")
async def get_reports():
    summary = history_service.get_summary()
    return JSONResponse(summary)


@router.get("/v1/reports/export/json")
async def export_report_json():
    summary = history_service.get_summary()
    history = history_service.get_history(limit=500)
    report = {"summary": summary, "history": history}
    content = json.dumps(report, indent=2, default=str)
    return StreamingResponse(
        io.StringIO(content),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=battery_inspection_report.json"}
    )


@router.get("/v1/reports/export/csv")
async def export_report_csv():
    history = history_service.get_history(limit=500)
    output = io.StringIO()
    if history:
        fieldnames = ["inspection_id", "timestamp", "input_file", "input_type",
                      "model_used", "total_detections", "processing_time_ms", "status"]
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for entry in history:
            writer.writerow(entry)
    else:
        output.write("No inspection history available\n")
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=battery_inspection_history.csv"}
    )
