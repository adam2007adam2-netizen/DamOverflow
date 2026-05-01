import * as React from 'react';
const { useEffect, useRef } = React;
import htm from 'htm';

const html = htm.bind(React.createElement);

export const RegionMap = () => {
  const mapRef = useRef(null);
  const containerRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    
    // @ts-ignore
    const map = L.map(containerRef.current).setView([35.15, -5.95], 11);
    
    // @ts-ignore
    L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
      attribution: '&copy; OpenStreetMap &copy; CARTO'
    }).addTo(map);

    const dams = [
      { name: "Oued El Makhazine", coords: [35.08, -5.92], color: "#ef4444" },
      { name: "Leksar Lekbir", coords: [35.15, -5.95], color: "#f59e0b" },
      { name: "Larache Dam", coords: [35.19, -6.15], color: "#22c55e" }
    ];

    dams.forEach(dam => {
      // @ts-ignore
      const circle = L.circleMarker(dam.coords, {
        radius: 8,
        fillColor: dam.color,
        color: "#fff",
        weight: 2,
        opacity: 1,
        fillOpacity: 0.8
      }).addTo(map);
      
      circle.bindPopup(`<b>${dam.name}</b><br>Monitoring active`);
    });

    mapRef.current = map;
    
    return () => {
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, []);

  return html`
    <div className="card map-card">
      <div className="map-header">
        <h3 style=${{fontSize: '14px', fontWeight: 600}}>Larache Region Map</h3>
      </div>
      <div id="region-map" ref=${containerRef}></div>
    </div>
  `;
};
