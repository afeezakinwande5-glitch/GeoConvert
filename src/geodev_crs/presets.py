
from pyproj import CRS


CRS_PRESETS = {
    "WGS84 Geographic": {
        "epsg": 4326,
        "description": "WGS 84 Geographic Coordinates",
        "verified": True,
    },
    "WGS84 UTM Zone 31N": {
        "epsg": 32631,
        "description": "WGS 84 / UTM Zone 31N",
        "verified": True,
    },
    "WGS84 UTM Zone 32N": {
        "epsg": 32632,
        "description": "WGS 84 / UTM Zone 32N",
        "verified": True,
    },
    "Minna Geographic": {
        "epsg": 4263,
        "description": "Minna Datum Geographic Coordinates",
        "verified": True,
    },
    "Minna / UTM Zone 31N": {
        "epsg": 26331,
        "description": "Minna / UTM Zone 31N",
        "verified": True,
    },
    "Minna / UTM Zone 32N": {
        "epsg": 26332,
        "description": "Minna / UTM Zone 32N",
        "verified": True,
    },
    "Minna / Nigeria West Belt": {
        "epsg": 26391,
        "description": "Minna / Nigeria West Belt",
        "verified": False,
    },
    "Minna / Nigeria Mid Belt": {
        "epsg": 26392,
        "description": "Minna / Nigeria Mid Belt",
        "verified": False,
    },
    "Minna / Nigeria East Belt": {
        "epsg": 26393,
        "description": "Minna / Nigeria East Belt",
        "verified": False,
    },
}


def get_presets():
    """Return all available CRS presets."""
    return CRS_PRESETS


def get_preset(name):
    """Retrieve a CRS preset by its name."""
    if name not in CRS_PRESETS:
        raise ValueError(f"Unknown CRS preset: {name}")

    return CRS_PRESETS[name]


def resolve_crs(value):
    """Convert an EPSG code or CRS identifier into a PyProj CRS."""
    try:
        return CRS.from_user_input(value)
    except Exception as exc:
        raise ValueError(f"Invalid coordinate reference system: {value}") from exc


def get_crs_list():
    """Return preset names for application dropdowns."""
    return list(CRS_PRESETS.keys())
