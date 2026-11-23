const map = L.map("map", {
  scrollWheelZoom: true
});

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors"
}).addTo(map);

const parkingGarages = [
  {
    name: "North Garage",
    address: "65 S. 10th St., San Jose, CA 95112",
    coords: [37.3395, -121.88]
  },
  {
    name: "West Garage",
    address: "350 S. 4th St., San Jose, CA 95112",
    coords: [37.3322906, -121.8832803]
  },
  {
    name: "South Garage",
    address: "377 S. 7th St., San Jose, CA 95112",
    coords: [37.3335014, -121.880181]
  },
  {
    name: "South Campus Garage",
    address: "1278 S. 10th St., San Jose, CA 95112",
    coords: [37.3207678, -121.8655192]
  }
];

parkingGarages.forEach((garage) => {
  L.marker(garage.coords)
    .addTo(map)
    .bindTooltip(garage.name, { permanent: true, direction: "top" })
    .bindPopup(
      `<strong>${garage.name}</strong><br>${garage.address}<br><a href="parking.html">View parking availability</a>`
    );
});

map.fitBounds(
  L.latLngBounds(parkingGarages.map((garage) => garage.coords)).pad(0.15),
  { maxZoom: 14 }
);
