import * as React from 'react';
const { useEffect } = React;
import htm from 'htm';
import { useStore } from '../store/index.js';
import { api } from '../api/client.js';

const html = htm.bind(React.createElement);

export const AlertsView = () => {
  const alerts = useStore(s => s.latestAlerts);

  useEffect(() => {
    api.fetchAlerts();
  }, []);

  return html`
    <div className="page">
      <div style=${{maxWidth: '1200px', margin: '0 auto'}}>
        <div className="page-header">
          <div>
            <h2>Alerts History</h2>
            <p style=${{color: 'var(--text-muted)'}}>System-wide notifications and incident log</p>
          </div>
          <div className="topbar-actions">
            <button className="btn btn-outline" onClick=${() => api.fetchAlerts()}>
                <i className="fa-solid fa-rotate"></i> Refresh
            </button>
            <button className="export-btn">
                <i className="fa-solid fa-file-export"></i> Export CSV
            </button>
          </div>
        </div>

        <div className="card" style=${{padding: 0, overflow: 'hidden'}}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Level</th>
                <th>Scope</th>
                <th>Title / Message</th>
                <th>Time</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              ${alerts.length === 0 ? html`
                <tr>
                    <td colSpan="6" style=${{textAlign: 'center', padding: '40px', color: 'var(--text-muted)'}}>No alerts found in the system log.</td>
                </tr>
              ` : alerts.map(alert => html`
                <tr key=${alert.id}>
                  <td>
                    <div className=${`status-badge ${alert.level}`}>
                        <div className="dot"></div>
                        ${alert.level.toUpperCase()}
                    </div>
                  </td>
                  <td><span style=${{textTransform: 'capitalize'}}>${alert.scope}</span></td>
                  <td>
                    <div style=${{fontWeight: 600}}>${alert.title}</div>
                    <div style=${{fontSize: '11px', color: 'var(--text-muted)'}}>${alert.message}</div>
                  </td>
                  <td style=${{whiteSpace: 'nowrap'}}>${new Date(alert.triggered_at).toLocaleString()}</td>
                  <td>
                    ${alert.acknowledged 
                        ? html`<span style=${{color: 'var(--success)', fontSize: '11px'}}><i className="fa-solid fa-check"></i> Ack</span>`
                        : html`<span style=${{color: 'var(--warning)', fontSize: '11px'}}><i className="fa-solid fa-clock"></i> Pending</span>`
                    }
                  </td>
                  <td>
                    ${!alert.acknowledged && html`
                        <button 
                            className="btn btn-outline" 
                            style=${{padding: '4px 8px', fontSize: '11px'}}
                            onClick=${() => api.ackAlert(alert.id)}
                        >
                            Ack
                        </button>
                    `}
                  </td>
                </tr>
              `)}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  `;
};
