(function () {
  const parkingGrid = document.getElementById("parking-grid");
  const liveStatusEl = document.getElementById("live-status");
  const refreshBtn = document.getElementById("refresh-btn");
  const forecastTitle = document.getElementById("forecast-title");
  const forecastDescription = document.getElementById("forecast-description");
  const forecastTableWrap = document.getElementById("forecast-table-wrap");
  const forecastBody = document.getElementById("forecast-body");
  const forecastControls = document.getElementById("forecast-controls");
  const forecastTimeSelect = document.getElementById("forecast-time");

  // Predictions come from a model trained on North Garage data only.
  const NORTH_GARAGE_ID = "north-garage";

  // Model outputs (CSV columns 201-205) are Monday-Friday occupancy percentages.
  const DAY_BY_TARGET_COLUMN = {
    "201": "Monday",
    "202": "Tuesday",
    "203": "Wednesday",
    "204": "Thursday",
    "205": "Friday",
  };

  // JavaScript's Date.getDay() numbers for each weekday the model predicts.
  const WEEKDAY_NUMBER = { Monday: 1, Tuesday: 2, Wednesday: 3, Thursday: 4, Friday: 5 };

  // The next date that falls on dayName. Today counts unless a picked time
  // (timeMinutes, minutes after midnight) has already passed, in which case
  // it's next week's date. timeMinutes is null for "Now", which is always today.
  function nextDateFor(dayName, timeMinutes) {
    const now = new Date();
    let daysAhead = (WEEKDAY_NUMBER[dayName] - now.getDay() + 7) % 7;
    const nowMinutes = now.getHours() * 60 + now.getMinutes();
    if (daysAhead === 0 && timeMinutes !== null && timeMinutes < nowMinutes) daysAhead = 7;
    return {
      date: new Date(now.getFullYear(), now.getMonth(), now.getDate() + daysAhead),
      isToday: daysAhead === 0,
    };
  }

  // The model covers 7:00 AM-9:00 PM (the hours in parkingdata.csv).
  const FIRST_MINUTE = 7 * 60;
  const LAST_MINUTE = 21 * 60;
  const PICKER_STEP_MINUTES = 30;
  // Shown when "Now" is outside the model's hours, e.g. late at night.
  const OUT_OF_HOURS_TIME = "0800";

  if (!parkingGrid || !window.ParkingLive) {
    return;
  }

  const state = {
    lots: [],
    selectedLotId: null,
    fetchedAt: null,
    sourceTimestampText: null,
    usingFallback: false,
    predictions: null,
    predictionError: null,
    predictionsLoading: false,
    // "now", or an HHMM string such as "0830".
    selectedTime: "now",
  };
  let predictionRequestId = 0;

  function formatClock(totalMinutes) {
    const hour24 = Math.floor(totalMinutes / 60);
    const minute = totalMinutes % 60;
    const suffix = hour24 >= 12 ? "PM" : "AM";
    const hour12 = hour24 % 12 === 0 ? 12 : hour24 % 12;
    return `${hour12}:${String(minute).padStart(2, "0")} ${suffix}`;
  }

  function hhmmToMinutes(hhmm) {
    const value = Number(String(hhmm).replace(":", ""));
    return Math.floor(value / 100) * 60 + (value % 100);
  }

  function minutesToHhmm(totalMinutes) {
    return String(Math.floor(totalMinutes / 60) * 100 + (totalMinutes % 60)).padStart(4, "0");
  }

  // Matches server.py: the current time rounded to the nearest 5 minutes.
  function nowRoundedMinutes() {
    const now = new Date();
    return Math.round((now.getHours() * 60 + now.getMinutes()) / 5) * 5;
  }

  function isNowInModelHours() {
    const minutes = nowRoundedMinutes();
    return minutes >= FIRST_MINUTE && minutes <= LAST_MINUTE;
  }

  // The time actually sent to the server: "now" falls back to the morning when it's out of hours.
  function effectiveTime() {
    if (state.selectedTime === "now" && !isNowInModelHours()) return OUT_OF_HOURS_TIME;
    return state.selectedTime;
  }

  function buildTimeOptions() {
    if (!forecastTimeSelect) return;
    // "Now" is only offered when the model has a prediction for the current time.
    const options = isNowInModelHours()
      ? [{ value: "now", label: `Now (${formatClock(nowRoundedMinutes())})`, disabled: false }]
      : [];
    for (let minute = FIRST_MINUTE; minute <= LAST_MINUTE; minute += PICKER_STEP_MINUTES) {
      options.push({ value: minutesToHhmm(minute), label: formatClock(minute), disabled: false });
    }

    forecastTimeSelect.replaceChildren(
      ...options.map((option) => {
        const element = document.createElement("option");
        element.value = option.value;
        element.textContent = option.label;
        element.disabled = option.disabled;
        return element;
      })
    );
    forecastTimeSelect.value = effectiveTime();
  }

  function demandLabel(percent) {
    if (percent >= 90) return "Very high, likely full";
    if (percent >= 70) return "High";
    if (percent >= 40) return "Medium";
    return "Low";
  }

  function selectLot(lotId) {
    state.selectedLotId = lotId;
    renderParkingCards();
    if (lotId === NORTH_GARAGE_ID && !state.predictions && !state.predictionsLoading) {
      loadPredictions();
    } else {
      renderForecast();
    }
  }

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
        selectLot(card.dataset.lotId);
      });
      card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          selectLot(card.dataset.lotId);
        }
      });
    });
  }

  function setForecastMessage(message) {
    forecastBody.replaceChildren();
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 3;
    cell.textContent = message;
    row.appendChild(cell);
    forecastBody.appendChild(row);
  }

  async function loadPredictions() {
    const requestId = ++predictionRequestId;
    state.predictionsLoading = true;
    state.predictionError = null;
    renderForecast();

    const time = effectiveTime();
    const url = time === "now" ? "/api/predictions" : `/api/predictions?time=${time}`;

    try {
      let response;
      try {
        response = await fetch(url, { cache: "no-store" });
      } catch (networkError) {
        throw new Error(
          "the prediction server isn't responding. Check that python3 frontend/server.py is still running."
        );
      }

      const contentType = response.headers.get("content-type") || "";
      if (!contentType.includes("application/json")) {
        // VS Code Live Server and other static servers answer /api/... with an HTML 404 page.
        throw new Error(
          response.status === 404
            ? "this page isn't being served by frontend/server.py. Run python3 frontend/server.py and open http://127.0.0.1:8001/parking.html."
            : `the prediction API returned HTTP ${response.status}.`
        );
      }

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || `Prediction API returned HTTP ${response.status}`);
      }
      if (!Array.isArray(data.predictions) || data.predictions.length === 0) {
        throw new Error("Prediction API returned no predictions.");
      }
      if (requestId !== predictionRequestId) return;
      state.predictions = data;
    } catch (error) {
      if (requestId !== predictionRequestId) return;
      console.error("[parking] Could not load model predictions.", error);
      state.predictions = null;
      state.predictionError = error.message;
    } finally {
      if (requestId === predictionRequestId) {
        state.predictionsLoading = false;
        renderForecast();
      }
    }
  }

  // Shows the weekday predictions only while North Garage is the selected garage.
  function renderForecast() {
    if (!forecastTitle || !forecastBody) return;

    const isNorth = state.selectedLotId === NORTH_GARAGE_ID;

    if (!isNorth) {
      forecastTitle.textContent = "Predicted occupancy";
      if (forecastDescription) {
        forecastDescription.textContent = "Predictions are only available for North Garage.";
        forecastDescription.hidden = false;
      }
      if (forecastTableWrap) forecastTableWrap.hidden = true;
      if (forecastControls) forecastControls.hidden = true;
      return;
    }

    if (forecastTableWrap) forecastTableWrap.hidden = false;
    if (forecastControls) forecastControls.hidden = false;

    const time = effectiveTime();
    forecastTitle.textContent = "Predicted occupancy";

    const notes = [];
    const data = state.predictions;
    const liveRow = data && data.predictions.find((prediction) => prediction.usesLiveCount);
    if (liveRow) {
      notes.push(
        `Today's row blends in the live camera count of ${liveRow.liveOccupiedSpaces} spaces taken; the model alone predicts ${Math.round(liveRow.forecastPercent)}%.`
      );
    } else if (data && data.liveCountMissing) {
      notes.push("No camera count was found in spaces_occupied.txt, so today's row is the model forecast only.");
    }
    // Only shown when there's something to point out about today's camera count.
    if (forecastDescription) {
      forecastDescription.textContent = notes.join(" ");
      forecastDescription.hidden = notes.length === 0;
    }

    if (state.predictionsLoading && !state.predictions) {
      setForecastMessage("Loading predictions…");
      return;
    }
    if (!state.predictions) {
      setForecastMessage(
        state.predictionError
          ? `Predictions unavailable: ${state.predictionError}`
          : "Predictions unavailable. Check the server and model setup."
      );
      return;
    }

    // Each weekday forecast is shown against the next date that weekday falls on, in date order.
    const timeMinutes = time === "now" ? null : hhmmToMinutes(time);
    const rows = state.predictions.predictions
      .map((prediction) => {
        const day = prediction.day || DAY_BY_TARGET_COLUMN[String(prediction.targetColumn)];
        return { prediction, ...nextDateFor(day, timeMinutes) };
      })
      .sort((a, b) => a.date - b.date);

    forecastBody.replaceChildren();
    rows.forEach(({ prediction, date, isToday }) => {
      const dateLabel = date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
      const row = document.createElement("tr");
      [
        isToday ? `${dateLabel} (today)` : dateLabel,
        `${Math.round(prediction.occupancyPercent)}%`,
        demandLabel(prediction.occupancyPercent),
      ].forEach((value) => {
        const cell = document.createElement("td");
        cell.textContent = value ?? "—";
        row.appendChild(cell);
      });
      forecastBody.appendChild(row);
    });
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
    // Keeps the "Now" option's clock current on each refresh.
    buildTimeOptions();
    if (state.selectedLotId === NORTH_GARAGE_ID) {
      if (!state.predictionsLoading) loadPredictions();
    } else {
      renderForecast();
    }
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

  if (forecastTimeSelect) {
    buildTimeOptions();
    forecastTimeSelect.addEventListener("change", () => {
      state.selectedTime = forecastTimeSelect.value;
      // Clear the previous time's numbers so they aren't shown under the new title.
      state.predictions = null;
      if (state.selectedLotId === NORTH_GARAGE_ID) loadPredictions();
    });
  }

  refresh();
  setInterval(refresh, window.ParkingLive.REFRESH_INTERVAL_MS || 60000);
})();