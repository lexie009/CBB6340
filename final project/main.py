from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse

from member_a_api import read_counties
from member_a_api import router as member_a_router
from clustering import router as clustering_router


app = FastAPI(title="CDC Diabetes Project")

app.include_router(member_a_router)
app.include_router(clustering_router)

PROJECT_DIR = Path(__file__).resolve().parent


# Serve the dashboard pages
@app.get("/", include_in_schema=False)
def home():
    return FileResponse(PROJECT_DIR / "index.html")


@app.get("/association", include_in_schema=False)
def association_page():
    return FileResponse(PROJECT_DIR / "association.html")


@app.get("/clustering", include_in_schema=False)
def clustering_page():
    return FileResponse(PROJECT_DIR / "clustering.html")


@app.get("/age-adjustment", include_in_schema=False)
def age_adjustment_page():
    return FileResponse(PROJECT_DIR / "age_adjustment.html")


# Return a subset of the cleaned dataset
@app.get("/api/data")
def get_data(
    state: str | None = Query(default=None, pattern=r"^[A-Za-z]{2}$"),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    state = state.upper() if state else None
    counties = read_counties(state)

    subset = counties.iloc[offset:offset + limit]
    records = subset.astype(object).where(subset.notna(), None)

    return {
        "year": 2023,
        "state": state,
        "total_available": len(counties),
        "limit": limit,
        "offset": offset,
        "returned": len(records),
        "data": records.to_dict("records"),
    }


# Summarize records available to the dashboard
@app.get("/api/overview")
@app.get("/api/overview")
def overview():
    counties = read_counties()

    complete_clusters = counties.dropna(
        subset=["diabetes_adj", "obesity_adj", "inactivity_adj"]
    )

    return {
        "year": 2023,
        "database_records": len(counties),
        "complete_for_clustering": len(complete_clusters),
    }
