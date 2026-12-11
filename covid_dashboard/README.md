# COVID Atlas

An interactive **Flask + Plotly** dashboard for exploring U.S. county-level COVID-19 histories. Select a date to see cumulative cases or deaths on a choropleth map, then click a county to compare its history with its state's history.

The included local dataset contains **3,525,161 county/reporting-area observations**, **61,942 state observations**, and **3,278 county/reporting-area entities**, covering **January 21, 2020–March 23, 2023**. Counts come from The New York Times archive.


## Dashboard in action

### National county choropleth

The map starts with cumulative reported cases at the final archive date. Filters control the measure, snapshot date, state and selected reporting area. A county search box matches county and state names across the full archive, offers clickable suggestions, and supports arrow-key and Enter selection. Selecting a result sets its state and updates the map and comparison. The adjacent ranking shows the largest totals in the chosen geography.

![National county map and New Haven County comparison](screenshots/01-overview.png)

### Hover for county names and counts

Hovering over Los Angeles County shows its name, state, cumulative cases, deaths and the actual date of its latest available report. Color uses a selectable logarithmic or linear scale, while tooltips always show the original counts.

![Actual Los Angeles County map tooltip](screenshots/02-map-hover.png)

### Click to compare county and state histories

Clicking the Los Angeles County polygon updates the area selector, summary cards and time-series chart. The county uses the **red left axis** and California uses the **orange right axis**. Both traces have explicit labels.

![Los Angeles County and California after clicking the map](screenshots/03-click-comparison.png)

### Deaths, daily changes and a custom date range

This view selects deaths, a January 2021–March 2022 range, and daily changes summarized by a trailing seven-day mean. The summary cards remain explicitly labeled as cumulative totals at the end of the chosen range.

![Daily death trends in Los Angeles County and California with a selected date range](screenshots/04-deaths-daily-range.png)

## Assignment requirements

| Requirement | Implementation |
|---|---|
| Flask application | `app.py` serves the page and JSON/CSV endpoints |
| Plotly visualization | JavaScript renders a county choropleth and two linked time-series traces |
| County totals and hover tooltips | Map colors encode cumulative counts, with names, counts and report dates in tooltips |
| Clickable county map | A `plotly_click` handler requests the selected area's history |
| County/state comparison | Separate labeled left/right y-axes compare a county with its state |
| Visual styling | Responsive custom CSS, local DM Sans font, consistent color and line encodings |
| Source attribution | Visible source links in the dashboard and credits below |
| Screenshots and design discussion | Actual browser captures and explanations in this README |

## Three main extensions

### 1. Historical date exploration

The map snapshot can be set to any day in the archive. Separate start/end controls restrict the time-series chart. This lets users compare geographic burden at one date and study a specific wave over a different interval.

Snapshot dates and time-series dates are independently labeled. Invalid dates and reversed ranges return clear error messages.

### 2. Cumulative totals or seven-day daily trends

Users can switch the time series between cumulative counts and the trailing seven-day average of daily changes.

Cumulative counts show the reported burden accumulated over time. Daily changes help reveal the timing of waves, while seven-day averaging reduces fluctuations associated with uneven reporting schedules.

### 3. Cases or deaths

A shared measure selector switches the choropleth, ranking, summary cards and time-series chart between reported cases and reported deaths. The selected metric is included in the chart labels and exported CSV.

## Additional features

- **Geographic names and county equivalents.** Labels use the GeoJSON's `NAME` and `LSAD` properties to distinguish counties, parishes, boroughs, census areas, municipalities and independent cities. Baltimore city (`24510`) and Baltimore County (`24005`) have distinct labels and records.
- **Combined NYC geography.** New York City is represented as one five-county reporting area. The five corresponding county geometries are combined into one MultiPolygon, with one set of NYC counts.
- **County search.** Search county or state names, then select a suggestion to update the state, map and county/state comparison.
- **CSV export.** Downloads both plotted series for the selected area, measure, display mode and date range, including headers that identify the geographic area and state.
- **Clickable ranking.** Select a high-count area from the ranking to view its history.
- **Linear/logarithmic map colors.** Users can choose a color transform appropriate to their comparison.
- **Responsive layout.** Controls wrap on small screens and charts resize. The secondary ranking is hidden on mobile to preserve space for the map and comparison.

## Design choices

### Choropleth and color scale

A choropleth supports geographic exploration and makes county selection direct. A sequential yellow–orange–red scale represents increasing reported totals. The default color transform is `log10(1 + count)`, which keeps smaller counts distinguishable when a few areas have very large totals. The colorbar ticks are labeled with original counts. Linear scaling is also available.

Counts are absolute totals. Larger populations can have larger totals, so the ranking includes a population-size reminder. Population normalization would require a compatible additional population dataset.

### County/state time series

Line charts make changes over time easy to follow. County counts use a solid red line and the left axis. State counts use a dotted orange line and the right axis, matching axis titles and tick colors.

Separate axes keep the smaller county series visible. They are scaled independently, so line crossings do not imply equal counts. The interface states this next to the chart.

### Layout and typography

The page presents geographic exploration first and time-series comparison below. Summary cards provide counts and county share of the state's cumulative total at the selected range's end.

A warm off-white background, white chart panels, dark text, restrained borders and consistent spacing separate controls from data displays. DM Sans is bundled locally. Custom CSS provides the layout and responsive behavior.

## Data handling and limitations

### FIPS and unmatched areas

CSV files are read with `dtype={"fips": str}`, preserving Connecticut's leading zeros. Missing FIPS codes receive stable identifiers based on the source state and reporting-area name. Every source reporting area remains accessible through the selector, including unmatched areas.

The nationwide snapshot includes 3,210 entities with matching map geometries and 68 unmatched reporting areas. The U.S. Albers view displays the 50 states and D.C.; Puerto Rico is available through the state selector, which switches to a fitted Mercator view. Other territories with no supplied boundary remain accessible through the area selector.

County boundaries are taken from the supplied GeoJSON and retain its historical geography. Alaska reporting-area changes and combined areas can differ from those shapes. Missouri's Kansas City and Joplin records are separate from affected surrounding county records, so those county counts can cover only the portion outside the separately reported city. The dashboard documents these source exceptions.

### Dates, gaps and revisions

- Counts are reported cumulative totals, including confirmed and probable cases or deaths where the source provides them.
- The map uses the last observation on or before the snapshot date and displays its actual reporting date in the tooltip.
- Dates before an area's first report appear as zero on the snapshot map and are marked “Before first report.”
- Missing numeric values are preserved as missing, including unavailable death counts.
- Time series use a complete daily calendar with gaps retained. They do not fill missing reporting days.
- Daily changes are calculated from consecutive calendar-day cumulative observations. The trailing mean requires seven non-missing daily changes and is calculated before restricting the visible range.
- Negative changes from reporting corrections remain visible.
- State totals come directly from NYT's state file. County/state shares use independently reported totals, which can differ because of geographic attribution and reporting practices.
- Reporting dates describe when counts were announced. They can differ from infection dates.
- The archive ends on March 23, 2023.

## Implementation

| File or directory | Purpose |
|---|---|
| `app.py` | Flask page, metadata, map, series and CSV routes |
| `prepare_data.py` | Download NYT archives and prepare the compact database and NYC boundary |
| `templates/index.html` | Dashboard markup and visible source credits |
| `static/app.js` | Plotly rendering, click handlers, filtering and CSV links |
| `static/style.css` | Layout, typography, color and responsive rules |
| `static/topojson/` | Local geographic background assets |
| `data/covid.sqlite` | Compressed per-area histories in SQLite |
| `data/map.geojson` | County GeoJSON with NYC's combined feature |
| `data/manifest.json` | Source URLs, record counts, archive range and preparation timestamp |
| `screenshots/` | Actual dashboard captures used above |

The browser requests data from Flask. SQLite stores compressed histories, and a bounded in-memory cache reuses decoded records. Snapshot results are cached by date and state. Input validation checks area identifiers, date ranges, display modes and measures. Request revision counters help prevent older responses from replacing a newer filter selection.


### Verification performed

The dashboard was exercised in a headless Chromium browser. Checks covered actual map hover and click, county/state dual axes, cases/deaths switching, custom date ranges, daily means, CSV contents, Maryland's independent-city distinction, NYC selection, Puerto Rico mapping, resetting controls, historical snapshots and linear colors. A 390-pixel mobile viewport was checked for horizontal overflow.

Backend checks covered valid responses, Connecticut FIPS preservation, geographic labels, state filtering, unknown identifiers and invalid dates/ranges. Screenshot files show actual browser-rendered interface states.
