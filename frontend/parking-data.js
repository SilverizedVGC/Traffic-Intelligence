(function () {
  const LIVE_DATA_URL = "https://sjsuparkingstatus.sjsu.edu/GarageStatusPlain";

  const DAYS_OF_WEEK = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];

  const DEFAULT_CAPACITY = 1000;

  const GARAGE_CAPACITY_OVERRIDES = {
    "north-garage": 1445,
    "west-garage": 1135,
    "south-garage": 1445,
    "south-campus-garage": 1480,
  };

  const REFRESH_INTERVAL_MS = 60 * 1000;

  const WORKER_PROXY_URL = "https://sjsu-parking-proxy.anthony-robinson.workers.dev";

  const FETCH_STRATEGIES = WORKER_PROXY_URL
    ? [() => WORKER_PROXY_URL]
    : [
        (url) => url,
        (url) => `https://corsproxy.io/?url=${encodeURIComponent(url)}`,
        (url) => `https://api.allorigins.win/raw?url=${encodeURIComponent(url)}`,
      ];


  // these are PLACEHOLDERS for now
  const PLACEHOLDER_FORECASTS = [
    [
      { timeWindow: "8:00 AM - 10:00 AM", expectedDemand: "Low", notes: "notes" },
      { timeWindow: "10:00 AM - 1:00 PM", expectedDemand: "Medium", notes: "notes" },
      { timeWindow: "1:00 PM - 5:00 PM", expectedDemand: "Medium", notes: "notes" },
    ],
    [
      { timeWindow: "8:00 AM - 10:00 AM", expectedDemand: "Medium", notes: "notes" },
      { timeWindow: "10:00 AM - 1:00 PM", expectedDemand: "Medium", notes: "notes" },
      { timeWindow: "1:00 PM - 5:00 PM", expectedDemand: "High", notes: "notes" },
    ],
    [
      { timeWindow: "8:00 AM - 10:00 AM", expectedDemand: "High", notes: "notes" },
      { timeWindow: "10:00 AM - 1:00 PM", expectedDemand: "High", notes: "notes" },
      { timeWindow: "1:00 PM - 5:00 PM", expectedDemand: "Very High", notes: "notes" },
    ],
  ];
  // Can we also have a forecast based on the day of the week? Note that Fridays are less busy than other weekdays.

  const PLACEHOLDER_FORECAST_BY_ID = {
    "north-garage": PLACEHOLDER_FORECASTS[1],
    "west-garage": PLACEHOLDER_FORECASTS[1],
    "south-garage": PLACEHOLDER_FORECASTS[2],
    "south-campus-garage": PLACEHOLDER_FORECASTS[0],
  };

  function forecastFor(id) {
    return PLACEHOLDER_FORECAST_BY_ID[id] || PLACEHOLDER_FORECASTS[0];
  }

  // this is a fallback while i get the live fetch working
  const FALLBACK_SNAPSHOT_TIME = "9/17/2026, 10:30 AM";
  const FALLBACK_PARKING_DATA = {
    defaultLotId: "north-garage",
    sourceTimestampText: FALLBACK_SNAPSHOT_TIME,
    lots: [
      buildLotFromFullness({
        name: "North Garage",
        pctFull: 93,
        address: "65 S. 10th St., San Jose, CA 95112",
        mapUrl: "https://www.google.com/maps/place/65%20S.%2010th%20St.,%20San%20Jose,%20CA%2095112",
      }),
      buildLotFromFullness({
        name: "West Garage",
        pctFull: 100,
        address: "350 S. 4th St., San Jose, CA 95112",
        mapUrl: "https://www.google.com/maps/place/350%20S.%204th%20St.,%20San%20Jose,%20CA%2095112",
      }),
      buildLotFromFullness({
        name: "South Garage",
        pctFull: 100,
        address: "377 S. 7th St., San Jose, CA 95112",
        mapUrl: "https://www.google.com/maps/place/377%20S.%207th%20St.,%20San%20Jose,%20CA%2095112",
      }),
      buildLotFromFullness({
        name: "South Campus Garage",
        pctFull: 26,
        address: "1278 S. 10th Street, San Jose, CA 95112",
        mapUrl: "https://www.google.com/maps/place/1278%20S.%2010th%20Street,%20San%20Jose,%20CA%2095112",
      }),
    ],
  };

  function slugify(name) {
    return (
      String(name)
        .toLowerCase()
        .trim()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/(^-+|-+$)/g, "") || "garage"
    );
  }

  function statusFor(openSpots, capacity) {
    if (openSpots == null || Number.isNaN(openSpots)) {
      return { status: "Unknown", statusClass: "moderate" };
    }
    if (openSpots <= 0) {
      return { status: "Full", statusClass: "limited" };
    }
    const pct = capacity > 0 ? openSpots / capacity : 0;
    if (pct >= 0.5) return { status: "High availability", statusClass: "available" };
    if (pct >= 0.15) return { status: "Moderate", statusClass: "moderate" };
    return { status: "Limited", statusClass: "limited" };
  }

  // builds the lot based on the fullness proportion reported on the sjsu website
  function buildLotFromFullness({ name, pctFull, rawStatusText, address, mapUrl }) {
    const trimmedName = String(name).trim();
    const id = slugify(trimmedName);
    const capacityConfirmed = Object.prototype.hasOwnProperty.call(GARAGE_CAPACITY_OVERRIDES, id);
    const capacity = capacityConfirmed ? GARAGE_CAPACITY_OVERRIDES[id] : DEFAULT_CAPACITY;

    let openSpots = null;
    if (pctFull != null && !Number.isNaN(pctFull)) {
      const clamped = Math.max(0, Math.min(100, pctFull));
      openSpots = Math.round(capacity * (1 - clamped / 100));
    }

    const { status, statusClass } =
      pctFull == null && rawStatusText
        ? { status: rawStatusText, statusClass: "moderate" }
        : statusFor(openSpots, capacity);

    const capacityNote = capacityConfirmed
      ? ""
      : " — capacity is a placeholder until confirmed";
    const availabilityLine =
      pctFull != null
        ? `estimated ${Math.round(pctFull)}% full`
        : `SJSU reports this garage as "${rawStatusText || "unknown"}".`;

    return {
      id,
      name: trimmedName,
      status,
      statusClass,
      openSpots,
      capacity,
      pctFull: pctFull ?? null,
      address: address || null,
      mapUrl: mapUrl || null,
      description: availabilityLine,
      forecast: forecastFor(id),
    };
  }

  // builds a lot from just the raw space count, may be useful in the future
  // or for other sources of data
  function buildLotFromOpenCount(rawName, openSpots) {
    const name = String(rawName).trim();
    const id = slugify(name);
    const capacityConfirmed = Object.prototype.hasOwnProperty.call(GARAGE_CAPACITY_OVERRIDES, id);
    const capacity = capacityConfirmed ? GARAGE_CAPACITY_OVERRIDES[id] : DEFAULT_CAPACITY;
    const { status, statusClass } = statusFor(openSpots, capacity);
    const description =
      openSpots == null || Number.isNaN(openSpots)
        ? "Live status unavailable for this garage."
        : `${openSpots} of ${capacity} spaces estimated open.${
            capacityConfirmed ? "" : ` Capacity is a placeholder (${DEFAULT_CAPACITY}) until confirmed.`
          }`;

    return {
      id,
      name,
      status,
      statusClass,
      openSpots: Number.isNaN(openSpots) ? null : openSpots,
      capacity,
      pctFull: null,
      address: null,
      mapUrl: null,
      description,
      forecast: forecastFor(id),
    };
  }

  function parseFullnessText(text) {
    const trimmed = String(text).trim();
    if (/full/i.test(trimmed)) return { pctFull: 100 };
    const match = trimmed.match(/(-?\d+(?:\.\d+)?)\s*%/);
    if (match) return { pctFull: parseFloat(match[1]) };
    return { pctFull: null, rawStatusText: trimmed || null };
  }

  function parseSourceTimestamp(doc) {
    const el = doc.querySelector(".timestamp");
    if (!el) return null;
    const match = el.textContent.match(/Last updated\s+([\d/]+,?\s*[\d:]+\s*[AaPp][Mm])/);
    return match ? match[1].trim() : null;
  }

  // this function i had help with claude on due to time constraints and frustration
  // it is a work in progress and needs refinement
  // - tony
  // Strategy 1 (most specific, matches the confirmed real markup): look for
  // .garage__name / .garage__fullness / .garage__address elements.
  function tryParseGarageBem(doc) {
    const nameEls = Array.from(doc.querySelectorAll(".garage__name"));
    if (!nameEls.length) return null;

    const lots = [];
    nameEls.forEach((nameEl) => {
      const name = nameEl.textContent.trim();
      if (!name) return;

      // Structure observed: <h2 class="garage__name">...</h2><p class="garage__text">...</p>
      // Fall back to searching the parent in case the structure nests differently.
      const container =
        nameEl.nextElementSibling && nameEl.nextElementSibling.classList.contains("garage__text")
          ? nameEl.nextElementSibling
          : nameEl.parentElement;

      const fullnessEl = container && container.querySelector(".garage__fullness");
      const addressEl = container && container.querySelector(".garage__address");

      if (!fullnessEl) return;

      const { pctFull, rawStatusText } = parseFullnessText(fullnessEl.textContent);
      lots.push(
        buildLotFromFullness({
          name,
          pctFull,
          rawStatusText,
          address: addressEl ? addressEl.textContent.trim() : null,
          mapUrl: addressEl ? addressEl.getAttribute("href") : null,
        })
      );
    });

    return lots.length ? { lots, sourceTimestampText: parseSourceTimestamp(doc) } : null;
  }

  // Strategy 2: the feed is JSON (an array of objects, or an object of objects).
  function tryParseJson(raw) {
    let data;
    try {
      data = JSON.parse(raw);
    } catch (err) {
      return null;
    }

    const items = Array.isArray(data) ? data : Object.values(data || {});
    const lots = [];

    items.forEach((item) => {
      if (!item || typeof item !== "object") return;
      const name =
        item.name ?? item.Name ?? item.garage ?? item.Garage ?? item.facility ?? item.Facility;
      const openRaw =
        item.open ??
        item.Open ??
        item.available ??
        item.Available ??
        item.spaces ??
        item.Spaces ??
        item.count ??
        item.Count ??
        item.openSpots;
      if (!name) return;
      const openSpots =
        openRaw == null ? null : parseInt(String(openRaw).replace(/[^\d-]/g, ""), 10);
      lots.push(buildLotFromOpenCount(name, openSpots));
    });

    return lots.length ? { lots, sourceTimestampText: null } : null;
  }

  // Strategy 3: a plain HTML table with two or more columns per row.
  function tryParseHtmlTable(doc) {
    const lots = [];
    doc.querySelectorAll("tr").forEach((row) => {
      const cells = Array.from(row.querySelectorAll("td,th")).map((cell) =>
        cell.textContent.trim()
      );
      if (cells.length >= 2 && cells[0] && /-?\d+/.test(cells[1])) {
        const openSpots = parseInt(cells[1].replace(/[^\d-]/g, ""), 10);
        lots.push(buildLotFromOpenCount(cells[0], openSpots));
      }
    });
    return lots.length ? { lots, sourceTimestampText: null } : null;
  }

  // Strategy 4: plain text, one garage per line, name and number separated
  // by common delimiters (comma, colon, dash, pipe, tab, or whitespace).
  function tryParseLines(raw) {
    const lots = [];

    String(raw)
      .split(/\r?\n/)
      .map((line) => line.trim())
      .filter(Boolean)
      .forEach((line) => {
        const match = line.match(/^(.*?)[\s:,\-|]+(-?\d+)\s*(?:spaces?|spots?|open)?\s*$/i);
        if (match && match[1].trim()) {
          lots.push(buildLotFromOpenCount(match[1], parseInt(match[2], 10)));
        }
      });

    return lots.length ? { lots, sourceTimestampText: null } : null;
  }

  function parseGarageStatus(raw) {
    const looksLikeHtml = /<[a-z][\s\S]*>/i.test(raw);

    if (looksLikeHtml) {
      let doc = null;
      try {
        doc = new DOMParser().parseFromString(raw, "text/html");
      } catch (err) {
        doc = null;
      }
      if (doc) {
        return tryParseGarageBem(doc) || tryParseHtmlTable(doc);
      }
    }

    return tryParseJson(raw) || tryParseLines(raw) || null;
  }

  async function fetchRawText(url) {
    const attempts = [];

    for (const buildUrl of FETCH_STRATEGIES) {
      const target = buildUrl(url);
      try {
        const response = await fetch(target, { cache: "no-store" });
        if (!response.ok) {
          attempts.push({ target, reason: `HTTP ${response.status}` });
          continue;
        }
        const text = await response.text();
        if (text && text.trim().length) return text;
        attempts.push({ target, reason: "Empty response body" });
      } catch (err) {
        // A direct cross-origin fetch that's blocked by CORS throws here as a
        // generic TypeError ("Failed to fetch" / "NetworkError..."); the
        // browser logs the actual CORS reason separately in the console,
        // not to this catch block, so check the console for a CORS warning
        // alongside this message.
        attempts.push({ target, reason: err && err.message ? err.message : String(err) });
      }
    }

    console.error(
      "[parking-data] All fetch attempts failed:\n" +
        attempts.map((a) => `  ${a.target}\n    -> ${a.reason}`).join("\n")
    );
    throw new Error("Unable to reach the live parking feed (see console for per-attempt detail).");
  }

  async function loadLiveParkingData() {
    const raw = await fetchRawText(LIVE_DATA_URL);
    const result = parseGarageStatus(raw);

    if (!result || !result.lots.length) {
      console.warn(
        "[parking-data] Could not parse the live feed into garages. Raw response was:\n",
        raw
      );
      throw new Error("Could not parse the live parking feed.");
    }

    console.info(
      "[parking-data] Loaded garages:",
      result.lots.map((lot) => `${lot.id} (${lot.name})`).join(", ")
    );

    return {
      lots: result.lots,
      defaultLotId: result.lots[0].id,
      fetchedAt: new Date(),
      sourceTimestampText: result.sourceTimestampText,
    };
  }

  window.ParkingLive = {
    load: loadLiveParkingData,
    REFRESH_INTERVAL_MS,
  };

  window.FALLBACK_PARKING_DATA = FALLBACK_PARKING_DATA;
})();