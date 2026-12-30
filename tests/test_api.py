
from io import BytesIO

import pandas as pd
from fastapi.testclient import TestClient

from geodev_crs.api import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_crs_presets_endpoint():
    response = client.get("/presets")

    assert response.status_code == 200
    assert response.json()["count"] == 9


def test_point_transformation_endpoint():
    response = client.post(
        "/transform/point",
        json={
            "x": 3.9,
            "y": 7.5,
            "source_crs": "EPSG:4326",
            "target_crs": "EPSG:32631",
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["success"] is True
    assert abs(result["output"]["x"] - 599300.32499) < 0.01
    assert abs(result["output"]["y"] - 829124.53567) < 0.01


def test_csv_file_transformation_endpoint():
    csv_content = (
        "Point_ID,Longitude,Latitude\n"
        "P001,3.9,7.5\n"
        "P002,4.0,7.6\n"
    )

    response = client.post(
        "/transform/file",
        files={
            "file": (
                "coordinates.csv",
                BytesIO(csv_content.encode("utf-8")),
                "text/csv",
            )
        },
        data={
            "target_crs": "EPSG:32631",
            "source_crs": "EPSG:4326",
            "x_column": "Longitude",
            "y_column": "Latitude",
            "output_format": "csv",
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "transformed.csv" in response.headers["content-disposition"]

    transformed = pd.read_csv(BytesIO(response.content))

    assert len(transformed) == 2
    assert transformed.loc[0, "Longitude"] > 100000
    assert transformed.loc[0, "Latitude"] > 100000
