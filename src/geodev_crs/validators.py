
import math
from pyproj import CRS


def validate_coordinates(x, y, source_crs):
    """
    Validate coordinate values against the source CRS.

    For geographic CRS:
        x = longitude
        y = latitude

    For projected CRS:
        x = easting
        y = northing
    """
    try:
        x = float(x)
        y = float(y)
    except (TypeError, ValueError):
        raise ValueError("Coordinates must be valid numbers.")

    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError("Coordinates must be finite numbers.")

    try:
        crs = CRS.from_user_input(source_crs)
    except Exception as exc:
        raise ValueError("Invalid source CRS.") from exc

    if crs.is_geographic:
        if not -180 <= x <= 180:
            raise ValueError("Longitude must be between -180 and 180 degrees.")

        if not -90 <= y <= 90:
            raise ValueError("Latitude must be between -90 and 90 degrees.")

    return x, y


def validate_coordinate_columns(data, x_column, y_column):
    """Check that the selected coordinate columns exist and contain numeric values."""
    if x_column not in data.columns:
        raise ValueError(f"X coordinate column '{x_column}' does not exist.")

    if y_column not in data.columns:
        raise ValueError(f"Y coordinate column '{y_column}' does not exist.")

    if x_column == y_column:
        raise ValueError("X and Y coordinate columns must be different.")

    return True


def validate_file_extension(filename, supported_formats):
    """Check whether a file extension is supported."""
    extension = filename.lower().rsplit(".", 1)[-1]

    if extension not in supported_formats:
        raise ValueError(
            f"Unsupported file format: .{extension}"
        )

    return True
