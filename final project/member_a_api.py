"""FastAPI routes for the CDC PLACES county association and age-adjustment analyses."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Annotated, Literal

import pandas as pd
from fastapi import APIRouter, FastAPI, HTTPException, Query
from scipy.stats import spearmanr

router = APIRouter(prefix="/api/analysis", tags=["County analyses"])
EXPOSURES = {"LPA": "inactivity_adj", "OBESITY": "obesity_adj"}


def read_counties(state: str | None = None) -> pd.DataFrame:
    default_path = Path(__file__).with_name("places_county_2023.sqlite")
    path = Path(os.getenv("PLACES_DB_PATH", str(default_path))).resolve()
    query = """
        SELECT county_fips, county_name, state, diabetes_adj, diabetes_crude,
               inactivity_adj, obesity_adj
        FROM county_measures
        WHERE year = 2023
    """
    params = ()
    if state:
        query += " AND state = ?"
        params = (state,)
    query += " ORDER BY county_fips"
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as connection:
            return pd.read_sql_query(query, connection, params=params)
    except (sqlite3.Error, pd.errors.DatabaseError) as error:
        raise HTTPException(503, "The 2023 county database is unavailable. Check PLACES_DB_PATH and the county_measures table.") from error


@router.get("/association")
def association(
    exposure: Literal["LPA", "OBESITY"] = "LPA",
    state: Annotated[str | None, Query(pattern=r"^[A-Za-z]{2}$")] = None,
):
    """Return age-adjusted county points (percent) and Spearman's rank correlation."""
    state = state.upper() if state else None
    counties = read_counties(state)
    column = EXPOSURES[exposure]
    pairs = counties.dropna(subset=[column, "diabetes_adj"])
    points = pairs[["county_fips", "county_name", "state", column, "diabetes_adj"]].rename(
        columns={column: "exposure_pct", "diabetes_adj": "diabetes_pct"}
    )
    reason = None
    rho = None
    if len(pairs) < 3:
        reason = "Fewer than three counties have both estimates for this selection."
    elif pairs[column].nunique() < 2 or pairs["diabetes_adj"].nunique() < 2:
        reason = "A selected measure is constant across the eligible counties."
    else:
        rho = float(spearmanr(pairs[column], pairs["diabetes_adj"]).statistic)
    return {
        "release": 2025, "year": 2023, "exposure": exposure, "state": state,
        "status": "insufficient_data" if reason else "ok", "reason": reason,
        "n": len(pairs), "rho": rho,
        "points": points.astype(object).where(points.notna(), None).to_dict("records"),
    }


@router.get("/age-adjustment")
def age_adjustment(top_pct: int = 10):
    """Compare the two upper tails on paired counties, including ties at each cutoff."""
    if top_pct not in (5, 10, 20):
        raise HTTPException(422, "top_pct must be 5, 10, or 20.")
    paired = read_counties().dropna(subset=["diabetes_crude", "diabetes_adj"]).copy()
    result = {
        "release": 2025, "year": 2023, "top_pct": top_pct, "n_paired": len(paired),
        "status": "ok", "reason": None, "crude_cutoff_pct": None, "adjusted_cutoff_pct": None,
        "crude_only": 0, "both_lists": 0, "adjusted_only": 0, "either_list": 0,
        "jaccard_overlap_pct": None, "memberships": [],
    }
    if paired.empty:
        result.update(status="insufficient_data", reason="No counties have both diabetes estimates.")
        return result

    quantile = 1 - top_pct / 100
    crude_cutoff = float(paired["diabetes_crude"].quantile(quantile))
    adjusted_cutoff = float(paired["diabetes_adj"].quantile(quantile))
    crude = paired["diabetes_crude"] >= crude_cutoff
    adjusted = paired["diabetes_adj"] >= adjusted_cutoff
    both = int((crude & adjusted).sum())
    either = int((crude | adjusted).sum())
    paired.loc[crude & ~adjusted, "membership"] = "crude_only"
    paired.loc[crude & adjusted, "membership"] = "both_lists"
    paired.loc[adjusted & ~crude, "membership"] = "adjusted_only"
    columns = ["county_fips", "county_name", "state", "diabetes_crude", "diabetes_adj", "membership"]
    result.update(
        crude_cutoff_pct=crude_cutoff, adjusted_cutoff_pct=adjusted_cutoff,
        crude_only=int((crude & ~adjusted).sum()), both_lists=both,
        adjusted_only=int((adjusted & ~crude).sum()), either_list=either,
        jaccard_overlap_pct=100 * both / either,
        memberships=paired.loc[crude | adjusted, columns].to_dict("records"),
    )
    return result


# Run independently in Colab, or import router into the team's existing app.
app = FastAPI(title="CDC PLACES county analyses")
app.include_router(router)
