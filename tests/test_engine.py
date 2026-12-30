
import pytest

from geodev_crs.engine import transform_point


def test_wgs84_to_utm31_transformation():
    result = transform_point(
        x=3.9,
        y=7.5,
        source_crs="EPSG:4326",
        target_crs="EPSG:32631",
    )

    assert abs(result["x"] - 599300.32499) < 0.01
    assert abs(result["y"] - 829124.53567) < 0.01


def test_coordinate_axis_order():
    result = transform_point(
        x=4.0,
        y=7.6,
        source_crs="EPSG:4326",
        target_crs="EPSG:32631",
    )

    assert abs(result["x"] - 610309.37185) < 0.01
    assert abs(result["y"] - 840204.97643) < 0.01


def test_invalid_geographic_coordinates_rejected():
    with pytest.raises(ValueError):
        transform_point(
            x=200,
            y=7.5,
            source_crs="EPSG:4326",
            target_crs="EPSG:32631",
        )
