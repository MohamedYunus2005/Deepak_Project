"""
Battery Assembly Vision - Basic API Tests

Run these tests to verify all endpoints are working.

USAGE:
  python tests/test_api.py

Requirements: Server must be running on http://localhost:8000
"""
import sys
import os
import json
import time
import requests
from pathlib import Path
import numpy as np
import cv2

BASE_URL = "http://localhost:8000"


def create_test_image() -> str:
    """Create a sample test image with rectangles (simulating battery components)."""
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    img[:] = (13, 20, 35)  # dark background

    # Draw some colored rectangles to simulate components
    cv2.rectangle(img, (50, 50), (200, 200), (0, 212, 180), -1)   # teal block
    cv2.rectangle(img, (250, 50), (450, 150), (0, 150, 255), -1)  # blue block
    cv2.rectangle(img, (50, 250), (300, 400), (255, 100, 0), -1)  # orange block

    # Labels
    cv2.putText(img, "TEST IMAGE", (220, 460), cv2.FONT_HERSHEY_DUPLEX, 0.8, (200, 200, 200), 1)
    cv2.putText(img, "Battery Assembly Vision Test", (80, 25), cv2.FONT_HERSHEY_DUPLEX, 0.5, (100, 200, 180), 1)

    test_path = "/tmp/test_battery_image.jpg"
    if sys.platform == "win32":
        test_path = str(Path.home() / "test_battery_image.jpg")

    cv2.imwrite(test_path, img)
    return test_path


def test_health():
    print("TEST 1: Health Check")
    r = requests.get(f"{BASE_URL}/api/health", timeout=5)
    assert r.status_code == 200, f"Health check failed: {r.status_code}"
    data = r.json()
    assert data["status"] == "ok"
    print(f"  ✅ Status: {data['status']} | Model: {data['model_status']}")
    return True


def test_models():
    print("TEST 2: Models List")
    r = requests.get(f"{BASE_URL}/api/models", timeout=5)
    assert r.status_code == 200
    data = r.json()
    assert "models" in data
    if data["models"]:
        m = data["models"][0]
        print(f"  ✅ Model: {m['status']} | Classes: {m['total_classes']}")
    return True


def test_image_detection(image_path: str):
    print("TEST 3: Image Detection")
    if not os.path.exists(image_path):
        print("  ⚠️  Test image not found, skipping")
        return False

    with open(image_path, "rb") as f:
        r = requests.post(
            f"{BASE_URL}/api/v1/media/image",
            files={"file": ("test.jpg", f, "image/jpeg")},
            data={"confidence": "0.1"},
            timeout=60,
        )

    assert r.status_code == 200, f"Image detection failed: {r.status_code} {r.text}"
    data = r.json()
    print(f"  ✅ Detections: {data.get('total_detections', 0)} | Time: {data.get('processing_time_ms', 0):.0f}ms")
    print(f"     Status: {data.get('status')} | Annotated: {bool(data.get('annotated_url'))}")
    return True, data


def test_history():
    print("TEST 4: History Endpoint")
    r = requests.get(f"{BASE_URL}/api/v1/history", timeout=5)
    assert r.status_code == 200
    data = r.json()
    print(f"  ✅ History entries: {data.get('total', 0)}")
    return True


def test_reports():
    print("TEST 5: Reports Endpoint")
    r = requests.get(f"{BASE_URL}/api/v1/reports", timeout=5)
    assert r.status_code == 200
    data = r.json()
    print(f"  ✅ Total inspections: {data.get('total_inspections', 0)}")
    return True


def test_simulator():
    print("TEST 6: Assembly Simulator")
    r = requests.post(
        f"{BASE_URL}/api/v1/simulator/run",
        json={"scenario": "missing_component"},
        timeout=10,
    )
    assert r.status_code == 200
    data = r.json()
    assert data.get("is_simulated") == True
    print(f"  ✅ Scenario: {data.get('scenario_label')} | Status: {data.get('expected_status')}")
    return True


def test_invalid_file():
    print("TEST 7: Invalid File Upload")
    r = requests.post(
        f"{BASE_URL}/api/v1/media/image",
        files={"file": ("test.txt", b"not an image", "text/plain")},
        data={"confidence": "0.25"},
        timeout=10,
    )
    assert r.status_code == 400, f"Expected 400, got {r.status_code}"
    print(f"  ✅ Correctly rejected invalid file: {r.json().get('detail', '')[:60]}")
    return True


def test_csv_export():
    print("TEST 8: CSV Report Export")
    r = requests.get(f"{BASE_URL}/api/v1/reports/export/csv", timeout=10)
    assert r.status_code == 200
    assert "text/csv" in r.headers.get("content-type", "")
    print(f"  ✅ CSV export: {len(r.content)} bytes")
    return True


def test_json_export():
    print("TEST 9: JSON Report Export")
    r = requests.get(f"{BASE_URL}/api/v1/reports/export/json", timeout=10)
    assert r.status_code == 200
    data = r.json()
    print(f"  ✅ JSON export: summary keys = {list(data.get('summary', {}).keys())}")
    return True


def run_all_tests():
    print("=" * 60)
    print("Battery Assembly Vision - API Test Suite")
    print(f"Target: {BASE_URL}")
    print("=" * 60)

    # First check server is up
    try:
        requests.get(f"{BASE_URL}/api/health", timeout=3)
    except Exception:
        print(f"ERROR: Server not running at {BASE_URL}")
        print(f"       Start the server first with: run.bat")
        sys.exit(1)

    passed = 0
    failed = 0
    tests = [
        test_health,
        test_models,
        test_history,
        test_reports,
        test_simulator,
        test_invalid_file,
        test_csv_export,
        test_json_export,
    ]

    # Create test image
    test_img = create_test_image()

    for test_fn in tests:
        try:
            test_fn()
            passed += 1
        except AssertionError as e:
            print(f"  ❌ FAILED: {e}")
            failed += 1
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            failed += 1
        print()

    # Image detection test
    try:
        test_image_detection(test_img)
        passed += 1
    except Exception as e:
        print(f"  ❌ Image detection test failed: {e}")
        failed += 1

    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
