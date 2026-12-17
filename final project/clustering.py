from fastapi import APIRouter, HTTPException, Query
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from member_a_api import read_counties

router = APIRouter(prefix="/api/analysis", tags=["County analyses"])

# Three age-adjusted measures used for clustering
FEATURES = ["diabetes_adj", "obesity_adj", "inactivity_adj"]


@router.get("/clustering")
def clustering(k: int = Query(default=3, ge=2, le=5)):
    """
    Group counties with similar health measures using k-means.

    k: Number of clusters, from 2 to 5.
    """
    counties = read_counties()

    eligible = counties.dropna(subset=FEATURES).copy()

    if len(eligible) < k:
        raise HTTPException(
            status_code=422,
            detail="Not enough eligible counties for the selected number of clusters.",
        )

    # Standardize the three measures before clustering
    standardized = StandardScaler().fit_transform(eligible[FEATURES])

    # Fix the random seed for reproducibility
    model = KMeans(n_clusters=k, random_state=42, n_init=10)
    eligible["cluster"] = model.fit_predict(standardized) + 1

    # Calculate the mean percentage and county count for each cluster
    summaries = (
        eligible.groupby("cluster")[FEATURES]
        .mean()
        .round(2)
        .reset_index()
    )
    sizes = eligible.groupby("cluster").size()

    clusters = []
    for row in summaries.to_dict("records"):
        cluster_id = row["cluster"]
        clusters.append({
            "cluster": int(cluster_id),
            "county_count": int(sizes.loc[cluster_id]),
            "diabetes_avg_pct": row["diabetes_adj"],
            "obesity_avg_pct": row["obesity_adj"],
            "inactivity_avg_pct": row["inactivity_adj"],
        })


    county_data = eligible[
    ["county_fips", "county_name", "state", "cluster"]
]

    # Convert missing values to null for JSON responses
    county_results = (
        county_data.astype(object)
        .where(county_data.notna(), None)
        .to_dict("records")
    )

    return {
        "year": 2023,
        "k": k,
        "n_counties": len(eligible),
        "clusters": clusters,
        "counties": county_results,
    }
