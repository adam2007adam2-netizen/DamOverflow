import * as React from 'react';
import htm from 'htm';
import { useStore } from '../store/index.js';
import { SensorSparkline } from './SensorSparkline.js';

const html = htm.bind(React.createElement);

export const SensorPanel = () => {
  const sensors = useStore(s => s.sensors);
  
  if (!sensors.length) {
    return html`
      <div className="sensor-panel">
        ${[1,2,3,4,5].map(i => html`<div key=${i} className="sensor-card skeleton" style=${{height: '110px'}}></div>`)}
      </div>
    `;
  }
  
  return html`
    <div className="sensor-panel">
      ${sensors.map(s => {
        let color = '#22c55e';
        if (s.status === 'warning') color = '#f59e0b';
        if (s.status === 'out_of_service') color = '#ef4444';
        
        return html`
          <div key=${s.id} className=${`sensor-card ${s.status}`}>
            <div className="sensor-header">
              <div className="sensor-name">${s.name}</div>
              <div className=${`status-badge ${s.status}`}>
                <div className="dot"></div>
                ${s.status.replace('_', ' ').toUpperCase()}
              </div>
            </div>
            <div className="sensor-value">${s.current_value.toFixed(1)} <span className="sensor-unit">${s.unit}</span></div>
            <div className="sensor-chart">
              <${SensorSparkline} 
                data=${s.history} 
                color=${color} 
                yMin=${s.min_value} 
                yMax=${s.max_value} 
              />
            </div>
          </div>
        `
      })}
    </div>
  `;
};
