
from pathlib import Path
import zipfile

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from geodev_crs.io_handler import transform_file, inspect_file


@pytest.fixture
def sample_csv(tmp_path):
    path = tmp_path / "coordinates.csv"

    pd.DataFrame({
        "Point_ID": ["P001", "P002", "P003"],
        "Longitude": [3.9, 4.0, 4.1],
        "Latitude": [7.5, 7.6, 7.7],
        "Description": [
            "Control Point A",
            "Control Point B",
            "Control Point C",
        ],
    }).to_csv(path, index=False)

    return path


@pytest.fixture
def sample_geodata(tmp_path):
    path = tmp_path / "points.geojson"

    gdf = gpd.GeoDataFrame(
        {
            "Point_ID": ["P001", "P002", "P003"],
            "Description": ["Point A", "Point B", "Point C"],
        },
        geometry=[
            Point(3.9, 7.5),
            Point(4.0, 7.6),
            Point(4.1, 7.7),
        ],
        crs="EPSG:4326",
    )

    gdf.to_file(path, driver="GeoJSON")
    return path


def test_csv_transformation(sample_csv, tmp_path):
    output = tmp_path / "transformed.csv"

    result = transform_file(
        sample_csv,
        output,
        "EPSG:32631",
        source_crs="EPSG:4326",
        x_column="Longitude",
        y_column="Latitude",
    )

    assert Path(result).exists()

    data = pd.read_csv(result)

    assert len(data) == 3
    assert data.loc[0, "Longitude"] > 100000
    assert data.loc[0, "Latitude"] > 100000
    assert data.loc[0, "Point_ID"] == "P001"


def test_excel_transformation(sample_csv, tmp_path):
    excel_file = tmp_path / "coordinates.xlsx"
    output = tmp_path / "transformed.xlsx"

    pd.read_csv(sample_csv).to_excel(
        excel_file,
        index=False,
    )

    result = transform_file(
        excel_file,
        output,
        "EPSG:32631",
        source_crs="EPSG:4326",
        x_column="Longitude",
        y_column="Latitude",
    )

    assert Path(result).exists()

    data = pd.read_excel(result)

    assert len(data) == 3
    assert data.loc[0, "Longitude"] > 100000


def test_geojson_transformation(sample_geodata, tmp_path):
    output = tmp_path / "transformed.geojson"

    result = transform_file(
        sample_geodata,
        output,
        "EPSG:32631",
    )

    assert Path(result).exists()

    data = gpd.read_file(result)

    assert data.crs.to_epsg() == 32631
    assert len(data) == 3


def test_geopackage_transformation(sample_geodata, tmp_path):
    output = tmp_path / "transformed.gpkg"

    result = transform_file(
        sample_geodata,
        output,
        "EPSG:32631",
    )

    assert Path(result).exists()

    data = gpd.read_file(result)

    assert data.crs.to_epsg() == 32631
    assert len(data) == 3


def test_shapefile_zip_transformation(sample_geodata, tmp_path):
    shapefile = tmp_path / "sample.shp"

    gdf = gpd.read_file(sample_geodata)
    gdf.to_file(shapefile, driver="ESRI Shapefile")

    output = tmp_path / "transformed.zip"

    result = transform_file(
        shapefile,
        output,
        "EPSG:32631",
    )

    assert Path(result).exists()

    with zipfile.ZipFile(result) as archive:
        names = archive.namelist()

    assert any(name.endswith(".shp") for name in names)
    assert any(name.endswith(".shx") for name in names)
    assert any(name.endswith(".dbf") for name in names)
    assert any(name.endswith(".prj") for name in names)


def test_inspect_csv(sample_csv):
    result = inspect_file(sample_csv)

    assert result is not None


def test_missing_source_crs_rejected(tmp_path):
    data = gpd.GeoDataFrame(
        {"Point_ID": ["P001"]},
        geometry=[Point(3.9, 7.5)],
        crs=None,
    )

    input_path = tmp_path / "missing_crs.gpkg"

    data.to_file(input_path, driver="GPKG")

    output_path = tmp_path / "transformed.gpkg"

    with pytest.raises(
        ValueError,
        match="Source CRS is missing",
    ):
        transform_file(
            input_path,
            output_path,
            "EPSG:32631",
        )
