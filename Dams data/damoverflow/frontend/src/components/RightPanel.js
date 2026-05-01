import * as React from 'react';
import htm from 'htm';
import { useStore } from '../store/index.js';
import { api } from '../api/client.js';

const html = htm.bind(React.createElement);

export const RightPanel = () => {
  const damLevelData = useStore(s => s.damLevelData);
  const latestAlerts = useStore(s => s.latestAlerts);

  return html`
    <div className="right-panel">
      ${damLevelData && html`
        <div className="card">
          <div className="card-title">Forecast Summary</div>
          <div style=${{display: 'flex', flexDirection: 'column', gap: '14px'}}>
            <div>
              <div style=${{fontSize: '12px', color: 'var(--text-muted)'}}>Peak Prediction</div>
              <div style=${{fontSize: '24px', fontWeight: 800}}>
                ${Math.max(...damLevelData.forecast.map(f => f.predicted_level)).toFixed(1)}m
              </div>
              <div className="metric-change up">
                <i className="fa-solid fa-arrow-trend-up"></i>
                +${damLevelData.trend.toFixed(1)}m over 7 days
              </div>
            </div>
            
            <div>
              <div style=${{fontSize: '12px', color: 'var(--text-muted)'}}>Current Capacity</div>
              <div style=${{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end'}}>
                <div style=${{fontSize: '20px', fontWeight: 700}}>${damLevelData.current_capacity_pct}%</div>
                <div style=${{fontSize: '11px', color: 'var(--text-muted)'}}>Max: ${damLevelData.total_capacity_mcm} MCM</div>
              </div>
              <div className="capacity-bar">
                <div className=${`capacity-fill ${damLevelData.current_capacity_pct > 70 ? 'danger' : 'safe'}`} style=${{width: `${damLevelData.current_capacity_pct}%`}}></div>
              </div>
            </div>
          </div>
        </div>
      `}
      
      <div className="card" style=${{flex: 1, display: 'flex', flexDirection: 'column'}}>
        <div className="card-title">Recent Alerts</div>
        <div style=${{flex: 1, overflowY: 'auto'}}>
          ${latestAlerts.length === 0 ? html`
            <div style=${{padding: '20px', textAlign: 'center', color: 'var(--text-muted)'}}>
              No active alerts.
            </div>
          ` : latestAlerts.slice(0, 5).map(alert => html`
            <div key=${alert.id} className=${`alert-item ${alert.level}`}>
              <div className="alert-title">${alert.title}</div>
              <div className="alert-msg">${alert.message}</div>
              <div className="alert-time">${new Date(alert.triggered_at).toLocaleTimeString()}</div>
              <div className="alert-actions">
                ${!alert.acknowledged && html`
                    <button 
                        className="btn btn-outline" 
                        style=${{padding: '4px 8px', fontSize: '11px'}}
                        onClick=${() => api.ackAlert(alert.id)}
                    >
                        Acknowledge
                    </button>
                `}
              </div>
            </div>
          `)}
        </div>
      </div>
    </div>
  `;
};
