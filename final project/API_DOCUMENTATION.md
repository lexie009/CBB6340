# API Documentation

Base URL:

```text
https://cdc-diabetes-dashboard.onrender.com
```

The API returns JSON. Interactive API documentation is also available at:

```text
https://cdc-diabetes-dashboard.onrender.com/docs
```

## 1. Get cleaned data

### Endpoint

```text
GET /api/data
```

Returns a page of records from the cleaned SQLite dataset.

### Parameters

| Parameter | Type | Default | Description |
|---|---|---:|---|
| `state` | string | None | Optional two-letter state abbreviation, such as `CT`. |
| `limit` | integer | 10 | Maximum number of records to return, from 1 to 100. |
| `offset` | integer | 0 | Number of records to skip. |

### Example request

```text
GET /api/data?state=CT&limit=2&offset=0
```

### Response structure

```json
{
  "year": 2023,
  "state": "CT",
  "total_available": 9,
  "limit": 2,
  "offset": 0,
  "returned": 2,
  "data": [
    {
      "county_fips": "09001",
      "county_name": "Example County",
      "state": "CT",
      "diabetes_adj": 10.0,
      "diabetes_crude": 11.0,
      "inactivity_adj": 25.0,
      "obesity_adj": 35.0
    }
  ]
}
```

The county name and percentages above are illustrative; query the API for actual values. Missing values are returned as `null`.

### Errors

- `422`: Invalid state format, limit, or offset.
- `503`: The database is unavailable.

## 2. Association analysis

### Endpoint

```text
GET /api/analysis/association
```

Calculates Spearman's rank correlation between age-adjusted diabetes prevalence and a selected measure.

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| `exposure` | string | `LPA` | `LPA` for physical inactivity or `OBESITY` for obesity. |
| `state` | string | None | Optional two-letter state abbreviation. |

### Example request

```text
GET /api/analysis/association?exposure=OBESITY&state=CT
```

### Response structure

```json
{
  "release": 2025,
  "year": 2023,
  "exposure": "OBESITY",
  "state": "CT",
  "status": "ok",
  "reason": null,
  "n": 9,
  "rho": 0.75,
  "points": [
    {
      "county_fips": "09001",
      "county_name": "Example County",
      "state": "CT",
      "exposure_pct": 35.0,
      "diabetes_pct": 10.0
    }
  ]
}
```

Values above are illustrative. If there are too few eligible records or a measure is constant, `status` is `insufficient_data`, `rho` is `null`, and `reason` explains why.

### Errors

- `422`: Invalid exposure or state format.
- `503`: The database is unavailable.

## 3. Clustering analysis

### Endpoint

```text
GET /api/analysis/clustering
```

Standardizes the three age-adjusted measures and groups counties using k-means.

### Parameters

| Parameter | Type | Default | Description |
|---|---|---:|---|
| `k` | integer | 3 | Number of clusters, from 2 to 5. |

### Example request

```text
GET /api/analysis/clustering?k=3
```

### Response structure

```json
{
  "year": 2023,
  "k": 3,
  "n_counties": 2957,
  "clusters": [
    {
      "cluster": 1,
      "county_count": 636,
      "diabetes_avg_pct": 14.52,
      "obesity_avg_pct": 42.49,
      "inactivity_avg_pct": 34.36
    }
  ],
  "counties": [
    {
      "county_fips": "01001",
      "county_name": "Example County",
      "state": "AL",
      "cluster": 1
    }
  ]
}
```



The example is abbreviated; the county record is illustrative. Cluster numbers are labels and can change when `k` changes.

### Errors

- `422`: `k` is outside the allowed range, or there are too few eligible counties.
- `503`: The database is unavailable.

## 4. Age-adjustment comparison

### Endpoint

```text
GET /api/analysis/age-adjustment
```

Compares records in the highest crude and age-adjusted diabetes prevalence groups.

### Parameters

| Parameter | Type | Default | Description |
|---|---|---:|---|
| `top_pct` | integer | 10 | Select `5`, `10`, or `20`. |

### Example request

```text
GET /api/analysis/age-adjustment?top_pct=10
```

### Response structure

```json
{
  "release": 2025,
  "year": 2023,
  "top_pct": 10,
  "n_paired": 2957,
  "status": "ok",
  "reason": null,
  "crude_cutoff_pct": 17.3,
  "adjusted_cutoff_pct": 14.2,
  "crude_only": 82,
  "both_lists": 216,
  "adjusted_only": 92,
  "either_list": 390,
  "jaccard_overlap_pct": 55.38,
  "memberships": [
    {
      "county_fips": "01005",
      "county_name": "Barbour",
      "state": "AL",
      "diabetes_crude": 19.6,
      "diabetes_adj": 16.5,
      "membership": "both_lists"
    }
  ]
}
```

The example is abbreviated. Records tied at a cutoff are included, so the number selected may exceed exactly the requested percentage.

### Errors

- `422`: `top_pct` is not 5, 10, or 20.
- `503`: The database is unavailable.

## 5. Dataset overview

### Endpoint

```text
GET /api/overview
```

Returns counts used on the dashboard homepage.

### Example request

```text
GET /api/overview
```

### Response structure

```json
{
  "year": 2023,
  "database_records": 2957,
  "complete_for_clustering": 2956
}
```

### Errors

- `503`: The database is unavailable.
