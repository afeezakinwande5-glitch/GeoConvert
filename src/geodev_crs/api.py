
import shutil
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from geodev_crs.engine import transform_point
from geodev_crs.presets import get_crs_list
from geodev_crs.io_handler import transform_file


app = FastAPI(
    title="GeoDev CRS Transformation API",
    description=(
        "API for transforming coordinates and geospatial datasets "
        "between supported Coordinate Reference Systems."
    ),
    version="1.0.0",
)

# Development CORS configuration.
# Restrict allowed origins before production deployment.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PointTransformRequest(BaseModel):
    x: float = Field(..., description="Input X coordinate")
    y: float = Field(..., description="Input Y coordinate")
    source_crs: str = Field(..., description="Source CRS, e.g. EPSG:4326")
    target_crs: str = Field(..., description="Target CRS, e.g. EPSG:32631")


@app.get("/")
def root():
    return {
        "name": "GeoDev CRS Transformation API",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "GeoDev CRS Transformation API",
    }


@app.get("/presets")
def list_crs_presets():
    return {
        "count": len(get_crs_list()),
        "presets": get_crs_list(),
    }



@app.post("/transform/point")
def transform_single_point(request: PointTransformRequest):
    try:
        result = transform_point(
            x=request.x,
            y=request.y,
            source_crs=request.source_crs,
            target_crs=request.target_crs,
        )

        return {
            "success": True,
            "source_crs": request.source_crs,
            "target_crs": request.target_crs,
            "input": {
                "x": request.x,
                "y": request.y,
            },
            "output": {
                "x": result["x"],
                "y": result["y"],
            },
        }

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error


@app.post("/transform/file")
async def transform_uploaded_file(
    file: UploadFile = File(...),
    target_crs: str = Form(...),
    source_crs: str | None = Form(None),
    x_column: str | None = Form(None),
    y_column: str | None = Form(None),
    output_format: str | None = Form(None),
    layer: str | None = Form(None),
):
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No filename was provided.",
        )

    original_name = Path(file.filename).name
    suffix = Path(original_name).suffix.lower()

    allowed_formats = {
        ".csv",
        ".xlsx",
        ".shp",
        ".zip",
        ".geojson",
        ".gpkg",
    }

    if suffix not in allowed_formats:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {suffix}",
        )

    if (x_column and not y_column) or (y_column and not x_column):
        raise HTTPException(
            status_code=400,
            detail="Both X and Y coordinate columns must be provided.",
        )

    requested_format = (
        output_format.lower().strip().lstrip(".")
        if output_format
        else suffix.lstrip(".")
    )

    if requested_format not in {
        "csv",
        "xlsx",
        "shp",
        "zip",
        "geojson",
        "gpkg",
    }:
        raise HTTPException(
            status_code=400,
            detail="Unsupported output format.",
        )

    output_suffix = ".zip" if requested_format == "zip" else f".{requested_format}"

    if suffix in {".csv", ".xlsx"} and requested_format in {
        "shp",
        "zip",
        "geojson",
        "gpkg",
    }:
        raise HTTPException(
            status_code=400,
            detail="Tabular input files cannot be exported as vector files yet.",
        )

    if suffix in {".shp", ".zip", ".geojson", ".gpkg"} and requested_format in {
        "csv",
        "xlsx",
    }:
        raise HTTPException(
            status_code=400,
            detail="Vector input files cannot be exported as tabular files yet.",
        )

    work_dir = tempfile.mkdtemp(prefix="geodev_crs_")

    try:
        input_path = Path(work_dir) / f"input{suffix}"
        output_path = Path(work_dir) / f"transformed{output_suffix}"

        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

        # Basic upload size limit: 50 MB.
        if len(content) > 50 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 50 MB upload limit.",
            )

        input_path.write_bytes(content)

        result = transform_file(
            input_path=input_path,
            output_path=output_path,
            target_crs=target_crs,
            source_crs=source_crs,
            x_column=x_column,
            y_column=y_column,
            layer=layer,
        )

        result_path = Path(result)

        if not result_path.exists():
            raise RuntimeError("Transformation output was not created.")

        media_types = {
            ".csv": "text/csv",
            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ".zip": "application/zip",
            ".geojson": "application/geo+json",
            ".gpkg": "application/geopackage+sqlite3",
            ".shp": "application/octet-stream",
        }

        return FileResponse(
            path=result_path,
            filename=f"transformed{output_suffix}",
            media_type=media_types.get(
                output_suffix,
                "application/octet-stream",
            ),
            background=BackgroundTask(
                shutil.rmtree,
                work_dir,
                ignore_errors=True,
            ),
        )

    except HTTPException:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise

    except (ValueError, TypeError) as error:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail=str(error),
        ) from error

    except Exception as error:
        shutil.rmtree(work_dir, ignore_errors=True)
        raise HTTPException(
            status_code=500,
            detail=f"File transformation failed: {error}",
        ) from error

    finally:
        await file.close()
