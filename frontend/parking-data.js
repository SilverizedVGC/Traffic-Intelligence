window.PARKING_DATA = {
  defaultLotId: "garage-a",
  lots: [
    {
      id: "garage-a",
      name: "Garage A",
      status: "High availability",
      statusClass: "available",
      openSpots: 124,
      description: "desc/address",
      forecast: [
        {
          timeWindow: "8:00 AM - 10:00 AM",
          expectedDemand: "Low",
          notes: "notes"
        },
        {
          timeWindow: "10:00 AM - 1:00 PM",
          expectedDemand: "Medium",
          notes: "notes"
        },
        {
          timeWindow: "1:00 PM - 5:00 PM",
          expectedDemand: "Medium",
          notes: "notes"
        }
      ]
    },
    {
      id: "garage-b",
      name: "Garage B",
      status: "Moderate",
      statusClass: "moderate",
      openSpots: 46,
      description: "desc/address",
      forecast: [
        {
          timeWindow: "8:00 AM - 10:00 AM",
          expectedDemand: "Medium",
          notes: "notes"
        },
        {
          timeWindow: "10:00 AM - 1:00 PM",
          expectedDemand: "Medium",
          notes: "notes"
        },
        {
          timeWindow: "1:00 PM - 5:00 PM",
          expectedDemand: "High",
          notes: "notes"
        }
      ]
    },
    {
      id: "garage-c",
      name: "Garage C",
      status: "Limited",
      statusClass: "limited",
      openSpots: 12,
      description: "desc/address",
      forecast: [
        {
          timeWindow: "8:00 AM - 10:00 AM",
          expectedDemand: "High",
          notes: "notes"
        },
        {
          timeWindow: "10:00 AM - 1:00 PM",
          expectedDemand: "High",
          notes: "notes"
        },
        {
          timeWindow: "1:00 PM - 5:00 PM",
          expectedDemand: "Very High",
          notes: "notes"
        }
      ]
    }
  ]
};
