
from pyproj import Transformer, CRS
from .validators import validate_coordinates


def transform_point(x, y, source_crs, target_crs):
    """
    Transform a single coordinate between two CRS definitions.

    Returns:
        dict containing transformed x and y coordinates.
    """
    x, y = validate_coordinates(x, y, source_crs)

    try:
        source = CRS.from_user_input(source_crs)
        target = CRS.from_user_input(target_crs)

        transformer = Transformer.from_crs(
            source,
            target,
            always_xy=True
        )

        transformed_x, transformed_y = transformer.transform(
            x, y,
            errcheck=True
        )

        return {
            "x": transformed_x,
            "y": transformed_y,
            "source_crs": source.to_string(),
            "target_crs": target.to_string(),
        }

    except Exception as exc:
        raise ValueError(
            f"Coordinate transformation failed: {exc}"
        ) from exc


def transform_points(coordinates, source_crs, target_crs):
    """
    Transform multiple coordinates.

    coordinates should be an iterable of (x, y) pairs.
    """
    results = []

    for index, coordinate in enumerate(coordinates):
        try:
            if len(coordinate) != 2:
                raise ValueError("Each coordinate must contain exactly two values.")

            result = transform_point(
                coordinate[0],
                coordinate[1],
                source_crs,
                target_crs
            )

            results.append(result)

        except Exception as exc:
            raise ValueError(
                f"Transformation failed at coordinate index {index}: {exc}"
            ) from exc

    return results
