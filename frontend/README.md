# TrafficIntelligence Frontend Web APp


## Included pages

- `index.html` -- home page and OpenStreetMap-based map using Leaflet
- `parking.html` -- parking availability placeholder page
- `parking-data.js` -- centralized parking data for automated display on the parking page
- `parking.js` -- rendering logic for the parking page
- `app.js` -- data and such for openstreetmap

## Run

Run the frontend through the included local server. It serves the pages and
proxies the SJSU parking feed to avoid browser cross-origin restrictions.
From PowerShell at the repository root:

```powershell
py frontend\server.py
```

Then open `http://127.0.0.1:8001/` for the map or
`http://127.0.0.1:8001/parking.html` for parking. The dedicated port avoids
conflicts with a basic static server that may already be using port 8000. Keep
the server running while using the site; stop it with `Ctrl+C`.
