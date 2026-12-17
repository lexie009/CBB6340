# Design Document: U.S. County Diabetes Dashboard

**Dashboard:** https://cdc-diabetes-dashboard.onrender.com/  
**Interactive API documentation:** https://cdc-diabetes-dashboard.onrender.com/docs  
**Detailed API documentation:** [API_DOCUMENTATION.md](API_DOCUMENTATION.md)


## 1. Dataset and Acquisition

We used 2023 county-level estimates from the 2025 CDC PLACES release. The
project focuses on three adult health measures:

- Diagnosed diabetes prevalence
- Obesity prevalence
- Lack of leisure-time physical activity

We selected this dataset to explore how diabetes prevalence varies across
counties, how it relates to other health measures, and whether counties
with similar health profiles can be grouped together.

The analyses use age-adjusted estimates for all three measures. We also
use crude diabetes prevalence to examine how high-prevalence county
selection changes after age adjustment.


In Diabetes_data_exploration_01.ipynb, we used pandas.read_csv() to download the full county CSV directly from CDC’s data portal (dataset ID swc5-untb). The original file contained 229,298 rows. We filtered MeasureId to DIABETES, OBESITY, and LPA, then counted rows and distinct county identifiers by year, measure, and estimate type. The resulting 17,748 rows all had Year = 2023. Each of the three measures had a crude and an age-adjusted estimate row for each of 2,958 counties. A row could still have a missing prevalence value. 

**Data source:** [CDC PLACES: Local Data for Better Health, County Data, 2025 release](https://data.cdc.gov/500-Cities-Places/PLACES-Local-Data-for-Better-Health-County-Data-20/swc5-untb/about_data)


## 2. Permissions, Ethics, and Provider Quality

CDC lists this dataset as Public Domain, which permits reuse in our public dashboard, API, and course materials. The dataset contains county-level estimates rather than individual patient records. Our project does not use protected health information. Because the unit of analysis is the county, the results should not be interpreted as individual-level relationships.

CDC documents each measure’s definition, source, and limitations. The county file identifies the measure, estimate year, estimate type, unit, and confidence limits. These fields matter because the same county and measure appear twice with different meanings: crude prevalence reflects the county’s age distribution, while age-adjusted prevalence supports comparisons using a common age distribution. CDC derives county estimates from Behavioral Risk Factor Surveillance System survey responses, Census population estimates, and American Community Survey data. The common estimation method supports comparisons across counties, but the estimates carry uncertainty from both the survey and the model. Our analyses use the published point estimates.

CDC updates PLACES annually. Release notes document changes in definitions, survey years, and geographic coverage. For example, Kentucky and Pennsylvania lacked estimates for measures based on the 2023 survey, including all three measures used here. To make our results reproducible, the notebook identifies the release-specific download and filters on the estimate year. The application reads the saved SQLite table, so a later CDC release will not silently change the dashboard results.


## 3. Data Storage and Cleaning

**County identifiers and numeric values** We read LocationID as text so that five-digit county FIPS codes retained leading zeros. We restricted the records to 2023 and converted Data_Value to numeric with errors="raise" so an unexpected text value would be flagged. Before reshaping, we checked that every retained row had a county ID and that each county had at most one row for each selected indicator. A duplicate county–indicator pair would stop the notebook for review.

**One row per county** We pivoted the data from one row per county, measure, and estimate type to one row per county. We retained diabetes_adj, obesity_adj, and inactivity_adj for the association and clustering analyses, plus diabetes_crude for the age-adjustment comparison. We omitted crude obesity and crude inactivity because none of our analyses used them. The resulting table supports crude-versus-adjusted comparisons for diabetes only. We joined the four estimates to county name, state abbreviation, and year using the FIPS code and validated the join as one-to-one.

**Missing estimates** Loving County, Texas (48301), appeared in the source but had missing values for all four indicators. We retained its row in the cleaned table and evaluated eligibility separately for each analysis. Filling a missing value with zero would incorrectly imply zero prevalence and could change a county’s rank or cluster assignment. Each association required a complete pair of estimates, and the age-adjustment comparison required both diabetes estimates.

For clustering, we included records with nonmissing values for all three age-adjusted measures. This resulted in 2,957 records. Excluding records with missing measures allowed us to use all three features in k-means, but records with missing values are not represented in the clusters.

**Storage and verification** We exported the cleaned table to places_county_2023.csv for inspection and to the county_measures table in places_county_2023.sqlite for the application. After writing the database, we verified that it contained 2,958 rows, 2,958 distinct county codes, and 2,957 nonmissing age-adjusted diabetes estimates. As a spot check, we queried Yuma County, Colorado, by its zero-padded code (08125). Its stored crude diabetes estimate (10.9%) and age-adjusted estimate (9.2%) matched the original CDC rows.


## 4. Analyses and Validation

### 4.1 Association with Physical Inactivity and Obesity

We examined whether counties with higher physical inactivity or obesity
prevalence also tended to have higher diagnosed diabetes prevalence. We
used age-adjusted estimates for both measures in each comparison.

We chose Spearman's rank correlation because we wanted to compare how
counties ranked across measures without assuming a linear relationship.
Users can select physical inactivity or obesity and optionally enter a
state abbreviation.

Both associations were positive. The correlation with diabetes prevalence
was stronger for physical inactivity (Spearman's rho = 0.863) than for
obesity (rho = 0.653). Counties with similar obesity estimates showed
more variation in diabetes prevalence, consistent with the weaker rank
correlation.

These are county-level associations. The results do not show whether the
same individuals reported inactivity, obesity, and diabetes, or whether
one condition caused another.


### 4.2 Clustering County Health Profiles

We used k-means clustering to group records with similar patterns across
age-adjusted diabetes prevalence, obesity prevalence, and physical
inactivity prevalence.

Before clustering, we standardized the three measures with
`StandardScaler`. This gives the features comparable scales so that a
measure with a larger numerical range does not automatically dominate the
distance calculation.

Users can select between 2 and 5 clusters. The default is 3. We used
`random_state=42` and `n_init=10` in the dashboard so repeated runs with
the same data and settings are reproducible.

For `k = 3`, the analysis included 2,957 records:

| Cluster | Records | Mean diabetes | Mean obesity | Mean inactivity |
|---|---:|---:|---:|---:|
| 1 | 636 | 14.52% | 42.49% | 34.36% |
| 2 | 753 | 9.01% | 31.72% | 21.10% |
| 3 | 1,568 | 10.85% | 38.49% | 26.88% |

Cluster 1 had the highest average for all three measures, while Cluster 2
had the lowest. The displayed values are unweighted averages across
records, not population-weighted averages across residents. Cluster
numbers are labels and can change when `k` changes.

**Validation.** We evaluated clustering for `k = 2–5` across five random
seeds: 0, 1, 2, 3, and 42. We calculated silhouette scores and used the
adjusted Rand index (ARI) to compare the first four seeds with the
dashboard's seed of 42.

| k | Silhouette score | ARI range compared with seed 42 |
|---:|---:|---:|
| 2 | 0.431 | 0.980–1.000 |
| 3 | 0.379 | 0.999–1.000 |
| 4 | 0.353 | 0.998–1.000 |
| 5 | 0.303 | 0.914–0.982 |

The silhouette score was highest for `k = 2`. We chose `k = 3` as the
dashboard default because it provides more detailed group profiles while
remaining highly stable in this random-seed comparison. This does not
establish that three is the statistically optimal number of groups or
that the results would remain stable under different preprocessing
choices.


### 4.3 Comparison of Crude and Age-Adjusted Prevalence

We examined whether the same counties would be selected as having high
diabetes prevalence using crude and age-adjusted estimates. Crude
prevalence describes a county's actual adult population, while
age-adjusted prevalence supports comparison across populations with
different age distributions.

We identified the upper 5%, 10%, and 20% using each measure. For each
threshold, we used the same eligible records, calculated a separate
cutoff for each measure, and included all records tied at the cutoff.

We measured agreement with Jaccard overlap: the number of records on both
lists divided by the number on either list.

| Upper share | Crude cutoff | Adjusted cutoff | Crude only | Both | Adjusted only | Either list | Jaccard overlap |
|---|---:|---:|---:|---:|---:|---:|---:|
| 5% | 18.6% | 15.4% | 48 | 108 | 42 | 198 | 54.55% |
| 10% | 17.3% | 14.2% | 82 | 216 | 92 | 390 | 55.38% |
| 20% | 15.7% | 12.9% | 150 | 452 | 158 | 760 | 59.47% |

At the 10% threshold, 216 of the 298 records on the crude list remained
on the adjusted list, while 92 additional records entered. The choice
of prevalence measure changed membership at all three thresholds.
Because membership is based on point estimates, records close to a
cutoff could switch groups with a small revision to their estimates.

**Validation.** We recalculated the correlations and list memberships from
the SQLite table and checked them against the saved notebook results and
the FastAPI endpoints. The association endpoint reproduced both
coefficients and the count of 2,957 records. The age-adjustment endpoint
reproduced the membership counts and overlap percentages at all three
thresholds.

For example, at the 10% threshold, the three mutually exclusive groups
totaled 390 records (82 + 216 + 92), and 216 divided by 390 gave the
reported 55.38% Jaccard overlap. These checks do not independently
validate the original CDC estimates or establish causation.


## 5. API Design

We implemented the API using FastAPI. The dashboard sends requests with
user-selected parameters to the API and displays the returned JSON.

| Endpoint | Purpose | Parameters |
|---|---|---|
| `GET /api/data` | Return a page of cleaned records | `state`, `limit`, `offset` |
| `GET /api/overview` | Return counts for the homepage | None |
| `GET /api/analysis/association` | Return correlation results and scatterplot data | `exposure`, `state` |
| `GET /api/analysis/clustering` | Return cluster summaries and assignments | `k` |
| `GET /api/analysis/age-adjustment` | Compare high-prevalence groups | `top_pct` |

The data endpoint allows a program to request a defined subset of the
cleaned dataset. The three analysis endpoints return results in JSON.
Invalid parameters return a validation error.

Routes, parameters, response structures, and examples are described in
[API_DOCUMENTATION.md](API_DOCUMENTATION.md).


## 6. Dashboard Design

The dashboard includes a homepage and a separate page for each analysis.
The homepage shows the data source, dataset counts, and the stages of the
pipeline: acquisition, cleaning and storage, analysis, and display.

- **Association:** We chose a scatterplot because it shows the overall
  relationship, variation, and potential outliers. A correlation
  coefficient alone would hide those patterns. Points are partially
  transparent to make dense areas easier to see, although overplotting
  can still hide individual records.

- **Clustering:** We chose a heatmap table to compare the three measures
  across clusters. It displays the original percentage means as numbers,
  so users do not have to rely only on color. Colors indicate relative
  values within each measure; they should be compared within a column.

- **Age adjustment:** We chose horizontal bars to compare the counts in
  the crude-only, both, and adjusted-only groups. A table shows the
  records behind those counts. The bars provide an overview while the
  table supports more detailed inspection.

The dashboard uses labels, numeric values, and explanatory text to support
interpretation. The selected visualizations describe patterns; they do
not imply causal relationships.


## 7. Scalability Plan

The current county-level dataset fits in memory. If the dataset doubled
from approximately 3,000 to 6,000 records, it would likely still fit in
memory, but repeated data reads and clustering requests could take longer.
At ten times the current size, approximately 30,000 records, returning all
scatterplot points and cluster assignments could increase API response
size and make browser rendering slower. These are expectations, not
measured performance results.

As the dataset grows, acquisition may also take longer or encounter
provider rate limits. Larger datasets require more storage and memory, and
repeated k-means calculations increase computation time.

To keep the system usable, we would:

1. **Cache analysis results** for common parameter combinations instead
   of recomputing the same results for every request.
2. **Add database indexes and server-side filtering** for fields such as
   year and state, reducing the amount of data loaded for each request.
3. **Paginate large responses** and consider aggregation or documented
   sampling for plots with too many points.
4. **Use background jobs** for analyses that take too long to complete
   during an interactive request.

Cached results would need to be refreshed when the underlying data change.
Sampling could improve responsiveness but might hide rare observations.


## 8. Limitations and Failure Modes

- **County-level data:** The findings do not establish individual-level
  relationships or causation.
- **Point estimates:** Records close to a selection cutoff could change
  groups if estimates are revised.
- **Missingness:** Excluding missing values can affect which records are
  represented in an analysis.
- **Clustering assumptions:** Results depend on the selected measures,
  standardization, distance metric, and number of clusters.
- **Source changes:** Changes to field names, measure definitions, or
  data availability could break the pipeline or invalidate comparisons.
- **API and hosting:** A missing database or incompatible database schema
  can cause requests to fail. The free hosting service can take time to
  wake after inactivity.
- **Reproducibility:** The exact source download and cleaning steps, as
  well as dependency versions, are needed to reproduce the project
  reliably.


## 9. Dashboard Screenshots

### Homepage
<img width="790" height="818" alt="Screenshot 2026-12-16 at 11 36 33 PM" src="https://github.com/user-attachments/assets/daf1380c-7dd5-48b7-8bf4-c9a2e9cb0f63" />

*The homepage shows the dataset overview and pipeline stages.*

### Association Analysis

<img width="800" height="800" alt="Screenshot 2026-12-16 at 11 35 45 PM" src="https://github.com/user-attachments/assets/50c52d26-45ae-4973-8bd9-ef4b1b04cb37" />

*The association page displays the selected measure, scatterplot, and Spearman correlation.*

### Clustering Analysis

<img width="764" height="512" alt="Screenshot 2026-12-16 at 11 35 59 PM" src="https://github.com/user-attachments/assets/318dd16b-fcf4-44ef-ac82-70c023a24613" />

*The clustering page shows the mean health measures for each selected cluster.*

### Age-Adjustment Comparison

<img width="808" height="819" alt="Screenshot 2026-12-16 at 11 36 09 PM" src="https://github.com/user-attachments/assets/0c9dc2b7-651e-40f8-bc9f-8c4618128d56" />

*The age-adjustment page compares membership in the crude and adjusted high-prevalence groups.*

## Contributions

- **Lexie Dai:** Data acquisition and cleaning; association analysis; and
  comparison of crude and age-adjusted diabetes prevalence.
- **Flora Xu:** Dashboard development and deployment; clustering
  analysis and validation; and integration of the API and analysis pages.
