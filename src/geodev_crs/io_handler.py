
from pathlib import Path
import tempfile
import zipfile

import geopandas as gpd
import pandas as pd
from pyproj import CRS, Transformer

from .validators import (
    validate_coordinates,
    validate_coordinate_columns,
)


SUPPORTED_FORMATS = {
    ".csv",
    ".xlsx",
    ".shp",
    ".zip",
    ".geojson",
    ".gpkg",
}

TABULAR_FORMATS = {".csv", ".xlsx"}
VECTOR_FORMATS = {".shp", ".zip", ".geojson", ".gpkg"}


def get_file_format(filename):
    """Identify and validate a supported file format."""
    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported file format: {extension}")

    return extension


def _read_shapefile_zip(file_path):
    """Read a ZIP archive containing exactly one Shapefile."""
    with zipfile.ZipFile(file_path, "r") as archive:
        members = [
            name for name in archive.namelist()
            if name.lower().endswith(".shp")
            and not name.startswith("__MACOSX/")
        ]

        if not members:
            raise ValueError(
                "The ZIP archive does not contain a Shapefile."
            )

        if len(members) > 1:
            raise ValueError(
                "The ZIP archive contains multiple Shapefiles. "
                "Please provide one Shapefile per archive."
            )

        shp_member = members[0]
        shp_path = Path(shp_member)
        folder = shp_path.parent.as_posix()
        stem = shp_path.stem.lower()

        with tempfile.TemporaryDirectory() as temp_dir:
            extracted_shp = None

            for member in archive.namelist():
                member_path = Path(member)

                if member_path.parent.as_posix() != folder:
                    continue

                if member_path.stem.lower() != stem:
                    continue

                if member_path.suffix.lower() not in {
                    ".shp", ".shx", ".dbf", ".prj",
                    ".cpg", ".qix", ".sbn", ".sbx"
                }:
                    continue

                destination = Path(temp_dir) / member_path.name

                with archive.open(member) as source:
                    with open(destination, "wb") as target:
                        target.write(source.read())

                if member_path.suffix.lower() == ".shp":
                    extracted_shp = destination

            if extracted_shp is None:
                raise ValueError("Could not extract the Shapefile.")

            return gpd.read_file(extracted_shp)


def _read_vector_file(file_path, layer=None):
    """Read a supported geospatial dataset."""
    file_path = Path(file_path)
    extension = get_file_format(file_path.name)

    if extension == ".shp":
        return gpd.read_file(file_path)

    if extension == ".zip":
        return _read_shapefile_zip(file_path)

    if extension == ".gpkg" and layer:
        return gpd.read_file(file_path, layer=layer)

    return gpd.read_file(file_path)


def inspect_file(file_path, layer=None):
    """Inspect a dataset before transformation."""
    file_path = Path(file_path)
    extension = get_file_format(file_path.name)

    if extension in TABULAR_FORMATS:
        if extension == ".csv":
            data = pd.read_csv(file_path)
        else:
            data = pd.read_excel(file_path)

        return {
            "format": extension,
            "type": "tabular",
            "columns": list(data.columns),
            "rows": len(data),
            "crs": None,
        }

    data = _read_vector_file(file_path, layer=layer)

    return {
        "format": extension,
        "type": "geospatial",
        "columns": list(data.columns),
        "rows": len(data),
        "crs": str(data.crs) if data.crs else None,
        "geometry_type": (
            list(data.geometry.geom_type.dropna().unique())
            if data.geometry is not None else []
        ),
    }


def _resolve_source_crs(data_crs, supplied_crs):
    """Resolve CRS without silently overriding dataset metadata."""
    if data_crs is not None:
        stored = CRS.from_user_input(data_crs)

        if supplied_crs is not None:
            supplied = CRS.from_user_input(supplied_crs)

            if not stored.equals(supplied):
                raise ValueError(
                    "The supplied source CRS differs from the CRS "
                    "stored in the dataset. Please verify the CRS."
                )

        return stored

    if supplied_crs is None:
        raise ValueError(
            "Source CRS is missing. Please provide it explicitly."
        )

    return CRS.from_user_input(supplied_crs)


def _transform_xy(x_values, y_values, source_crs, target_crs):
    """Transform coordinate columns while validating their values."""
    x_values = pd.to_numeric(x_values, errors="coerce")
    y_values = pd.to_numeric(y_values, errors="coerce")

    if x_values.isna().any() or y_values.isna().any():
        raise ValueError(
            "Coordinate columns contain missing or non-numeric values."
        )

    if len(x_values) != len(y_values):
        raise ValueError("X and Y coordinate columns have different lengths.")

    for index, (x, y) in enumerate(zip(x_values, y_values)):
        try:
            validate_coordinates(x, y, source_crs)
        except ValueError as exc:
            raise ValueError(
                f"Invalid coordinates at row {index}: {exc}"
            ) from exc

    transformer = Transformer.from_crs(
        source_crs,
        target_crs,
        always_xy=True,
    )

    try:
        new_x, new_y = transformer.transform(
            x_values.to_numpy(),
            y_values.to_numpy(),
            errcheck=True,
        )
    except Exception as exc:
        raise ValueError(
            f"Coordinate transformation failed: {exc}"
        ) from exc

    if not all(pd.notna(value) for value in new_x):
        raise ValueError("Transformation produced invalid X coordinates.")

    if not all(pd.notna(value) for value in new_y):
        raise ValueError("Transformation produced invalid Y coordinates.")

    return new_x, new_y


def transform_tabular_file(
    input_path,
    output_path,
    x_column,
    y_column,
    source_crs,
    target_crs,
):
    """Transform CSV or Excel coordinate columns."""
    input_path = Path(input_path)
    output_path = Path(output_path)

    input_format = get_file_format(input_path.name)
    output_format = get_file_format(output_path.name)

    if input_format not in TABULAR_FORMATS:
        raise ValueError("Input must be a CSV or Excel file.")

    if output_format not in TABULAR_FORMATS:
        raise ValueError("Output must be CSV or Excel.")

    if input_format == ".csv":
        data = pd.read_csv(input_path)
    else:
        data = pd.read_excel(input_path)

    validate_coordinate_columns(data, x_column, y_column)

    new_x, new_y = _transform_xy(
        data[x_column],
        data[y_column],
        source_crs,
        target_crs,
    )

    data[x_column] = new_x
    data[y_column] = new_y

    output_path.parent.mkdir(parents=True, exist_ok=True)

    if output_format == ".csv":
        data.to_csv(output_path, index=False)
    else:
        data.to_excel(output_path, index=False)

    return output_path


def transform_geospatial_file(
    input_path,
    output_path,
    target_crs,
    source_crs=None,
    layer=None,
):
    """Transform geometry while preserving feature attributes."""
    input_path = Path(input_path)
    output_path = Path(output_path)

    input_format = get_file_format(input_path.name)
    output_format = get_file_format(output_path.name)

    if input_format not in VECTOR_FORMATS:
        raise ValueError("Input must be a geospatial file.")

    if output_format not in VECTOR_FORMATS:
        raise ValueError("Unsupported geospatial output format.")

    data = _read_vector_file(input_path, layer=layer)

    resolved_source = _resolve_source_crs(data.crs, source_crs)
    resolved_target = CRS.from_user_input(target_crs)

    data = data.set_crs(resolved_source, allow_override=True)

    try:
        transformed = data.to_crs(resolved_target)
    except Exception as exc:
        raise ValueError(
            f"Geospatial transformation failed: {exc}"
        ) from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)

    if output_format == ".geojson":
        transformed.to_file(
            output_path,
            driver="GeoJSON",
            engine="pyogrio",
        )

    elif output_format == ".gpkg":
        transformed.to_file(
            output_path,
            driver="GPKG",
            layer="transformed",
            engine="pyogrio",
        )

    elif output_format == ".shp":
        transformed.to_file(
            output_path,
            driver="ESRI Shapefile",
            engine="pyogrio",
        )

    elif output_format == ".zip":
        with tempfile.TemporaryDirectory() as temp_dir:
            shapefile_path = Path(temp_dir) / "transformed.shp"

            transformed.to_file(
                shapefile_path,
                driver="ESRI Shapefile",
                engine="pyogrio",
            )

            with zipfile.ZipFile(
                output_path,
                "w",
                compression=zipfile.ZIP_DEFLATED,
            ) as archive:
                for file in Path(temp_dir).iterdir():
                    archive.write(file, arcname=file.name)

    return output_path


def transform_file(
    input_path,
    output_path,
    target_crs,
    x_column=None,
    y_column=None,
    source_crs=None,
    layer=None,
):
    """Route a dataset to the correct transformation handler."""
    input_format = get_file_format(input_path)

    if input_format in TABULAR_FORMATS:
        if not x_column or not y_column:
            raise ValueError(
                "Please select both X and Y coordinate columns."
            )

        if source_crs is None:
            raise ValueError("Source CRS must be specified.")

        return transform_tabular_file(
            input_path,
            output_path,
            x_column,
            y_column,
            source_crs,
            target_crs,
        )

    return transform_geospatial_file(
        input_path,
        output_path,
        target_crs,
        source_crs,
        layer,
    )
