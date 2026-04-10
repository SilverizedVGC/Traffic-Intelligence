(function () {
  const parkingGrid = document.getElementById("parking-grid");
  const forecastTitle = document.getElementById("forecast-title");
  const forecastBody = document.getElementById("forecast-body");

  if (!parkingGrid || !forecastTitle || !forecastBody || !window.PARKING_DATA) {
    return;
  }

  const { lots, defaultLotId } = window.PARKING_DATA;
  let selectedLotId = defaultLotId;

  function getSelectedLot() {
    return lots.find((lot) => lot.id === selectedLotId) || lots[0];
  }

  function renderParkingCards() {
    parkingGrid.innerHTML = lots
      .map((lot) => {
        const isSelected = lot.id === selectedLotId;

        return `
          <button
            type="button"
            class="parking-card ${lot.statusClass} ${isSelected ? "selected" : ""}"
            data-lot-id="${lot.id}"
            aria-pressed="${isSelected}"
          >
            <div class="card-topline">
              <span class="lot-name">${lot.name}</span>
              <span class="badge">${lot.status}</span>
            </div>
            <p class="lot-meta">Estimated open spots</p>
            <h3>${lot.openSpots}</h3>
            <p class="card-description">${lot.description}</p>
          </button>
        `;
      })
      .join("");

    parkingGrid.querySelectorAll(".parking-card").forEach((card) => {
      card.addEventListener("click", () => {
        selectedLotId = card.dataset.lotId;
        renderParkingCards();
        renderForecastTable();
      });
    });
  }

  function renderForecastTable() {
    const selectedLot = getSelectedLot();

    forecastTitle.textContent = `Projected demand for ${selectedLot.name}`;

    forecastBody.innerHTML = selectedLot.forecast
      .map(
        (entry) => `
          <tr>
            <td>${entry.timeWindow}</td>
            <td>${entry.expectedDemand}</td>
            <td>${entry.notes}</td>
          </tr>
        `
      )
      .join("");
  }

  renderParkingCards();
  renderForecastTable();
})();
