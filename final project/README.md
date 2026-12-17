# U.S. County Diabetes Dashboard

This project uses CDC PLACES data to explore county-level patterns in
diagnosed diabetes, obesity, and lack of leisure-time physical activity.

The dashboard includes three analyses: association, clustering, and
comparison of crude and age-adjusted diabetes prevalence.

## Links

- [Live dashboard](https://cdc-diabetes-dashboard.onrender.com/)
- [Interactive API documentation](https://cdc-diabetes-dashboard.onrender.com/docs)
- [Design document](DESIGN_DOCUMENT.md)
- [Detailed API documentation](API_DOCUMENTATION.md)

## Project Files

| File | Description |
|---|---|
| `main.py` | FastAPI application and dashboard routes |
| `member_a_api.py` | Data access, association, and age-adjustment analyses |
| `clustering.py` | Clustering analysis and API |
| `validate_clustering.py` | Clustering validation |
| `places_county_2023.sqlite` | Cleaned dataset |
| `index.html` | Dashboard homepage |
| `association.html` | Association analysis page |
| `clustering.html` | Clustering analysis page |
| `age_adjustment.html` | Age-adjustment comparison page |
| `requirements.txt` | Python dependencies |
