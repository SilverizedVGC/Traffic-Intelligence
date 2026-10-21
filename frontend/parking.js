(function () {
  const parkingGrid = document.getElementById("parking-grid");
  const liveStatusEl = document.getElementById("live-status");
  const refreshBtn = document.getElementById("refresh-btn");
  const forecastTitle = document.getElementById("forecast-title");
  const forecastBody = document.getElementById("forecast-body");

  if (!parkingGrid || !window.ParkingLive) {
    return;
  }

  const state = {
    lots: [],
    selectedLotId: null,
    fetchedAt: null,
    sourceTimestampText: null,
    usingFallback: false,
  };

  function renderParkingCards() {
    parkingGrid.innerHTML = state.lots
      .map((lot) => {
        const isSelected = lot.id === state.selectedLotId;
        const mapLink = lot.mapUrl
          ? `<a class="lot-address" href="${lot.mapUrl}" target="_blank" rel="noopener noreferrer" onclick="event.stopPropagation();">${lot.address}</a>`
          : lot.address
          ? `<span class="lot-address">${lot.address}</span>`
          : "";

        return `
          <div
            class="parking-card ${lot.statusClass} ${isSelected ? "selected" : ""}"
            data-lot-id="${lot.id}"
            role="button"
            tabindex="0"
            aria-pressed="${isSelected}"
          >
            <div class="card-topline">
              <span class="lot-name">${lot.name}</span>
              <span class="badge">${lot.status}</span>
            </div>
            <p class="lot-meta">Estimated open spots</p>
            <h3>${lot.openSpots ?? "—"}</h3>
            <p class="card-description">${lot.description}</p>
            ${mapLink}
          </div>
        `;
      })
      .join("");

    parkingGrid.querySelectorAll(".parking-card").forEach((card) => {
      card.addEventListener("click", () => {
        state.selectedLotId = card.dataset.lotId;
        renderParkingCards();
      });
      card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          state.selectedLotId = card.dataset.lotId;
          renderParkingCards();
        }
      });
    });
  }

  async function renderForecast() {
    if (!forecastTitle || !forecastBody) return;

    forecastTitle.textContent = "Model prediction results";
    forecastBody.replaceChildren();

    const statusRow = document.createElement("tr");
    const statusCell = document.createElement("td");
    statusCell.colSpan = 3;
    statusCell.textContent = "Loading predictions…";
    statusRow.appendChild(statusCell);
    forecastBody.appendChild(statusRow);

    try {
      const response = await fetch("/api/predictions", { cache: "no-store" });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || `Prediction API returned HTTP ${response.status}`);
      }
      if (!Array.isArray(data.predictions) || data.predictions.length === 0) {
        throw new Error("Prediction API returned no predictions.");
      }

      forecastBody.replaceChildren();
      data.predictions.forEach((prediction) => {
        const row = document.createElement("tr");
        [
          `Target ${prediction.targetColumn}`,
          `${prediction.occupancyPercent}%`,
          data.inputTime,
        ].forEach((value) => {
          const cell = document.createElement("td");
          cell.textContent = value ?? "—";
          row.appendChild(cell);
        });
        forecastBody.appendChild(row);
      });
    } catch (error) {
      console.error("[parking] Could not load model predictions.", error);
      forecastBody.replaceChildren();
      const row = document.createElement("tr");
      const cell = document.createElement("td");
      cell.colSpan = 3;
      cell.textContent = "Predictions unavailable. Check the server and model setup.";
      row.appendChild(cell);
      forecastBody.appendChild(row);
    }
  }

  function renderLiveStatus() {
    if (!liveStatusEl) return;

    if (state.usingFallback) {
      const snapshotNote = state.sourceTimestampText
        ? `snapshot from ${state.sourceTimestampText}`
        : "";
      liveStatusEl.textContent = `Live feed unavailable. Showing demo data${
        snapshotNote ? ` (${snapshotNote})` : ""
      }; it will retry automatically.`;
      liveStatusEl.classList.add("error");
      return;
    }

    liveStatusEl.classList.remove("error");
    const time =
      state.sourceTimestampText ||
      (state.fetchedAt ? state.fetchedAt.toLocaleTimeString() : "unknown time");
    const label = state.sourceTimestampText ? time : `${time} (this device's clock)`;
    liveStatusEl.textContent = `Live data as of ${label}.`;
  }

  function applyData(data, usingFallback) {
    state.lots = data.lots;
    state.fetchedAt = data.fetchedAt || new Date();
    state.sourceTimestampText = data.sourceTimestampText || null;
    state.usingFallback = !!usingFallback;

    const stillExists = state.lots.some((lot) => lot.id === state.selectedLotId);
    if (!state.selectedLotId || !stillExists) {
      state.selectedLotId = data.defaultLotId || (state.lots[0] && state.lots[0].id) || null;
    }

    renderParkingCards();
    renderLiveStatus();
    renderForecast();
  }

  // Commented out, but good to add this because some students may not know about South Campus garage as that tends to be empty.
  /*
  function renderTransitHint() {
    const southCampus = state.lots.find((lot) => lot.id === "south-campus-garage");
    const otherLots = state.lots.filter((lot) => lot.id !== "south-campus-garage");

    const otherLotsAreFull =
      otherLots.length > 0 &&
      otherLots.every((lot) => (lot.openSpots ?? 0) <= 10 || lot.status === "Full" || lot.statusClass === "limited");

    if (southCampus && southCampus.openSpots > 0 && otherLotsAreFull) {
      liveStatusEl.innerHTML =
        '<div class="transit-tip">Most garages are full or nearly full. Best option: park at South Campus Garage and take the SJSU shuttle or VTA bus 73 to campus.</div>';
    }
  }
  */

  async function refresh() {
    if (refreshBtn) refreshBtn.disabled = true;

    // A page opened directly from disk (file:///...) has no real origin, so
    // every cross-origin fetch — the direct request and both proxy
    // fallbacks — is guaranteed to fail with a generic "Failed to fetch"
    // error, every time. Rather than let that show up as a cryptic console
    // stack trace, say so directly and skip the pointless network attempt.
    if (location.protocol === "file:") {
      if (window.FALLBACK_PARKING_DATA) {
        applyData(window.FALLBACK_PARKING_DATA, true);
      }
      if (liveStatusEl) {
        liveStatusEl.textContent =
          'This page is open via file:// — live data cannot load from a file URL. Start the project server with "py frontend\\server.py" from the repository folder, open http://127.0.0.1:8001/parking.html, and reload. Showing demo data until then.';
        liveStatusEl.classList.add("error");
      }
      if (refreshBtn) refreshBtn.disabled = false;
      return;
    }

    if (liveStatusEl && !state.fetchedAt) {
      liveStatusEl.textContent = "Loading live garage data…";
      liveStatusEl.classList.remove("error");
    }

    if (!state.lots.length && window.FALLBACK_PARKING_DATA) {
      applyData(window.FALLBACK_PARKING_DATA, true);
      if (liveStatusEl) {
        liveStatusEl.textContent =
          "Loading live garage data; showing the saved snapshot in the meantime.";
      }
    }

    try {
      const data = await window.ParkingLive.load();
      applyData(data, false);
    } catch (err) {
      console.error("[parking] Live fetch failed, falling back to demo data.", err);
      if (window.FALLBACK_PARKING_DATA) {
        applyData(window.FALLBACK_PARKING_DATA, true);
      } else if (liveStatusEl) {
        liveStatusEl.textContent = "Live data unavailable and no fallback data is configured.";
        liveStatusEl.classList.add("error");
      }
    } finally {
      if (refreshBtn) refreshBtn.disabled = false;
    }
  }

  if (refreshBtn) {
    refreshBtn.addEventListener("click", refresh);
  }

  refresh();
  setInterval(refresh, window.ParkingLive.REFRESH_INTERVAL_MS || 60000);
})();