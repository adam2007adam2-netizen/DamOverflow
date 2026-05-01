import * as React from 'react';
const { useEffect, useRef } = React;
import htm from 'htm';
import { useStore } from '../store/index.js';
import { api } from '../api/client.js';

const html = htm.bind(React.createElement);

export const FloodView = () => {
  const floodData = useStore(s => s.floodData);
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    api.fetchFloodPredictions();
  }, []);

  useEffect(() => {
    if (!canvasRef.current || !floodData) return;
    
    if (chartRef.current) chartRef.current.destroy();

    const ctx = canvasRef.current.getContext('2d');
    // @ts-ignore
    chartRef.current = new Chart(ctx, {
      type: 'bar',
      data: {
        labels: floodData.forecast.map(f => f.date.split('-').slice(1).join('-')),
        datasets: [{
          label: 'Flood Probability',
          data: floodData.forecast.map(f => f.flood_probability * 100),
          backgroundColor: floodData.forecast.map(f => {
            if (f.flood_probability > 0.7) return 'rgba(239, 68, 68, 0.8)';
            if (f.flood_probability > 0.4) return 'rgba(245, 158, 11, 0.8)';
            return 'rgba(34, 197, 94, 0.8)';
          }),
          borderRadius: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: { 
            beginAtZero: true, max: 100,
            title: { display: true, text: 'Probability (%)' }
          }
        }
      }
    });
  }, [floodData]);

  if (!floodData) return html`<div className="loading"><div className="spinner"></div></div>`;

  return html`
    <div className="page">
      <div style=${{maxWidth: '1200px', margin: '0 auto'}}>
        <div className="page-header">
          <div>
            <h2>Flood Risk Prediction</h2>
            <p style=${{color: 'var(--text-muted)'}}>Powered by Seq2Seq LSTM</p>
          </div>
          <div className="time-range">
            <button className="time-btn active">7 Days</button>
            <button className="time-btn">14 Days</button>
          </div>
        </div>

        <div className="page-grid-2">
          <div className="card chart-card">
            <div className="card-title">7-Day Flood Probability</div>
            <div className="chart-wrap">
              <canvas ref=${canvasRef}></canvas>
            </div>
          </div>

          <div className="card">
            <div className="card-title">Risk Assessment Summary</div>
            
            <div className="risk-gauge">
              <div className=${`gauge-value ${floodData.overall_risk}`}>
                ${(floodData.max_probability * 100).toFixed(1)}%
              </div>
              <div className="gauge-label">Maximum Probability</div>
            </div>

            <div style=${{marginTop: '30px', borderTop: '1px solid var(--border)', paddingTop: '20px'}}>
              <h4 style=${{marginBottom: '10px', fontSize: '13px'}}>Recommended Actions:</h4>
              ${floodData.max_probability > 0.7 ? html`
                <ul style=${{paddingLeft: '20px', color: 'var(--danger)', fontSize: '13px', lineHeight: 1.6}}>
                  <li>Activate emergency broadcast protocols immediately.</li>
                  <li>Prepare evacuation plans for Larache lowlands.</li>
                  <li>Dispatch ground teams to inspect primary dam structural integrity.</li>
                </ul>
              ` : floodData.max_probability > 0.4 ? html`
                <ul style=${{paddingLeft: '20px', color: 'var(--warning)', fontSize: '13px', lineHeight: 1.6}}>
                  <li>Increase sensor polling frequency.</li>
                  <li>Notify regional staff of potential flooding.</li>
                  <li>Review emergency resource allocation.</li>
                </ul>
              ` : html`
                <ul style=${{paddingLeft: '20px', color: 'var(--success)', fontSize: '13px', lineHeight: 1.6}}>
                  <li>Normal operations. Continue standard monitoring.</li>
                </ul>
              `}
            </div>
          </div>
        </div>
      </div>
    </div>
  `;
};
