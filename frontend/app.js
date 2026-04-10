const map = L.map('map', {
  scrollWheelZoom: true
}).setView([37.3382, -121.8863], 14);

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '&copy; OpenStreetMap contributors'
}).addTo(map);

const locations = [
  {
    name: 'Downtown',
    coords: [37.3382, -121.8863],
    description: 'Placeholder node'
  },
  {
    name: 'Garage A',
    coords: [37.3336, -121.8904],
    description: 'placeholder node'
  },
  {
    name: 'North Lot',
    coords: [37.3448, -121.8852],
    description: 'placeholder node'
  }
];

locations.forEach((location) => {
  L.marker(location.coords)
    .addTo(map)
    .bindPopup(`<strong>${location.name}</strong><br>${location.description}`);
});
