import * as React from 'react';
import htm from 'htm';
import { SensorPanel } from '../components/SensorPanel.js';
import { RegionMap } from '../components/RegionMap.js';
import { RightPanel } from '../components/RightPanel.js';
import { DamLevelChart } from '../components/DamLevelChart.js';

const html = htm.bind(React.createElement);

export const DashboardView = () => {
  return html`
    <div className="page">
      <div className="page-grid">
        <${SensorPanel} />
        
        <div style=${{display: 'flex', flexDirection: 'column', gap: '20px'}}>
          <div className="metrics-row">
            <div className="metric-card">
              <div className="metric-label">Total Outflow</div>
              <div className="metric-value">1,420</div>
              <div className="metric-change down"><i className="fa-solid fa-arrow-down"></i> -2.4%</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Precipitation (24h)</div>
              <div className="metric-value">12.5mm</div>
              <div className="metric-change up"><i className="fa-solid fa-arrow-up"></i> +4.1mm</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">System Uptime</div>
              <div className="metric-value">99.9%</div>
              <div className="metric-change neutral">Stable</div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Active Sensors</div>
              <div className="metric-value">12/15</div>
              <div className="metric-change up"><i className="fa-solid fa-triangle-exclamation"></i> 3 Warnings</div>
            </div>
          </div>
          
          <${DamLevelChart} />
          <${RegionMap} />
        </div>
        
        <${RightPanel} />
      </div>
    </div>
  `;
};
