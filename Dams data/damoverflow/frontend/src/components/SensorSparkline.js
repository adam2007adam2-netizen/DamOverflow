import * as React from 'react';
const { useEffect, useRef } = React;
import htm from 'htm';
const html = htm.bind(React.createElement);

export const SensorSparkline = ({ data, color, yMin, yMax }) => {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return;
    
    if (chartRef.current) {
      chartRef.current.data.labels = data.map(d => d.timestamp);
      chartRef.current.data.datasets[0].data = data.map(d => d.value);
      chartRef.current.update('none');
    } else {
      const ctx = canvasRef.current.getContext('2d');
      // @ts-ignore
      chartRef.current = new Chart(ctx, {
        type: 'line',
        data: {
          labels: data.map(d => d.timestamp),
          datasets: [{
            data: data.map(d => d.value),
            borderColor: color,
            borderWidth: 2,
            tension: 0.3,
            pointRadius: 0
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          animation: false,
          plugins: { legend: { display: false }, tooltip: { enabled: false } },
          scales: {
            x: { display: false },
            y: { display: false, min: yMin, max: yMax }
          }
        }
      });
    }
  }, [data, color, yMin, yMax]);

  return html`<canvas ref=${canvasRef}></canvas>`;
};
