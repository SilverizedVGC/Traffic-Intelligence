# TrafficIntelligence Placeholder Frontend

This is a lightweight placeholder frontend for the TrafficIntelligence concept.

## Included pages

- `index.html` — home page with the working title **TrafficIntelligence** and an OpenStreetMap-based map using Leaflet
- `parking.html` — parking availability placeholder page with clickable lot cards and a forecast table that updates by selected garage
- `parking-data.js` — centralized placeholder parking data so future API integration can replace one data source more easily
- `parking.js` — rendering logic for the parking page

## Run locally

Because the app is static, you can open `index.html` directly in a browser.

For a local server, from this folder you can also run:

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000` in your browser.
