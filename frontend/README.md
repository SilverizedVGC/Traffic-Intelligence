# Traffic Intelligence Frontend Web APp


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

The parking page requests predictions from `/api/predictions`. The server loads
`src/prediction NeuralNetwork/predictv2_weights.pth` using PyTorch, so install
PyTorch in the Python environment used to start the server. The endpoint accepts
an optional `time` query parameter in HHMM format (for example,
`/api/predictions?time=1315`); without it, it predicts for the server's current
time rounded to the nearest five minutes. The model returns outputs for CSV
target columns 201–205. Since the CSV does not map those columns to named
garages, the page displays them as generic model targets rather than tying them
to the selected garage.
