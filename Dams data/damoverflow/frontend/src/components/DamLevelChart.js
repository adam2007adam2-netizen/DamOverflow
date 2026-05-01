import * as React from 'react';
const { useEffect, useRef } = React;
import htm from 'htm';
import { useStore } from '../store/index.js';
import { api } from '../api/client.js';

const html = htm.bind(React.createElement);

export const DamLevelChart = () => {
  const damLevelData = useStore(s => s.damLevelData);
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    api.fetchDamPredictions();
  }, []);

  useEffect(() => {
    if (!canvasRef.current || !damLevelData) return;
    
    const { historical, forecast, total_capacity_mcm } = damLevelData;
    const thresholdVal = total_capacity_mcm * 0.7;

    const labels = [
      ...historical.map(d => d.date.split('-').slice(1).join('-')),
      ...forecast.map(d => d.date.split('-').slice(1).join('-'))
    ];
    
    const histData = [
      ...historical.map(d => d.value),
      ...Array(forecast.length).fill(null)
    ];
    
    const forecastData = [
      ...Array(historical.length - 1).fill(null),
      historical[historical.length - 1].value,
      ...forecast.map(d => d.predicted_level)
    ];

    if (chartRef.current) {
      chartRef.current.destroy();
    }

    const ctx = canvasRef.current.getContext('2d');
    // @ts-ignore
    chartRef.current = new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Historical',
            data: histData,
            borderColor: '#3b82f6',
            borderWidth: 2,
            tension: 0.1,
            pointRadius: 0
          },
          {
            label: 'TFT Forecast (7-day)',
            data: forecastData,
            borderColor: '#ef4444',
            borderWidth: 2,
            borderDash: [5, 5],
            tension: 0.1,
            pointRadius: 3,
            pointBackgroundColor: '#ef4444'
          },
          {
            label: '70% Threshold Alert',
            data: Array(labels.length).fill(thresholdVal),
            borderColor: 'rgba(245, 158, 11, 0.5)',
            borderWidth: 1,
            borderDash: [2, 2],
            pointRadius: 0,
            fill: false
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: 'index', intersect: false },
        plugins: { legend: { display: false } },
        scales: {
          y: { 
            grid: { color: 'rgba(255,255,255,0.05)' },
            title: { display: true, text: 'Water Level (m)' }
          },
          x: { 
            grid: { display: false },
            ticks: { maxTicksLimit: 10 }
          }
        }
      }
    });

  }, [damLevelData]);

  if (!damLevelData) {
    return html`
      <div className="card chart-card">
        <div className="loading"><div className="spinner"></div></div>
      </div>
    `;
  }

  return html`
    <div className="card chart-card">
      <div className="page-header" style=${{marginBottom: '10px'}}>
        <div>
          <h3 style=${{fontSize: '16px', fontWeight: 600}}>${damLevelData.dam_name} Prediction</h3>
          <p style=${{fontSize: '12px', color: 'var(--text-muted)'}}>Powered by Temporal Fusion Transformer</p>
        </div>
        <div className=${`status-pill ${damLevelData.risk_level === 'critical' ? 'critical' : 'healthy'}`}>
          Risk: ${damLevelData.risk_level.toUpperCase()}
        </div>
      </div>
      
      <div className="chart-legend">
        <div className="legend-item"><div className="legend-dot" style=${{background: '#3b82f6'}}></div>Historical</div>
        <div className="legend-item"><div className="legend-dot" style=${{background: '#ef4444'}}></div>7-Day Forecast</div>
        <div className="legend-item"><div className="legend-dot" style=${{background: '#f59e0b'}}></div>Threshold</div>
      </div>
      
      <div className="chart-wrap">
        <canvas ref=${canvasRef}></canvas>
      </div>
    </div>
  `;
};
