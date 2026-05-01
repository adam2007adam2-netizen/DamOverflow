import * as React from 'react';
const { useEffect, useState } = React;
import htm from 'htm';
import { useStore } from '../store/index.js';
import { api } from '../api/client.js';

const html = htm.bind(React.createElement);

export const SettingsView = () => {
  const alertConfig = useStore(s => s.alertConfig);
  const theme = useStore(s => s.theme);
  
  const [radius, setRadius] = useState(alertConfig.broadcast_radius_km);
  const [threshold, setThreshold] = useState(alertConfig.capacity_threshold_pct);

  useEffect(() => {
      api.fetchConfig();
  }, []);

  useEffect(() => {
    setRadius(alertConfig.broadcast_radius_km);
    setThreshold(alertConfig.capacity_threshold_pct);
  }, [alertConfig]);

  const saveSettings = () => {
    api.updateConfig({
        broadcast_radius_km: parseFloat(radius),
        capacity_threshold_pct: parseFloat(threshold)
    });
    alert('Settings saved successfully!');
  };

  return html`
    <div className="page">
      <div style=${{maxWidth: '800px', margin: '0 auto'}}>
        <div className="page-header">
          <h2>System Settings</h2>
          <button className="btn btn-primary" onClick=${saveSettings}>Save Changes</button>
        </div>

        <div style=${{display: 'flex', flexDirection: 'column', gap: '20px'}}>
            <div className="card">
                <div className="card-title">Alert & Notification Configuration</div>
                <div className="setting-row">
                    <div>
                        <div className="setting-label">Broadcast Radius</div>
                        <div className="setting-desc">Radius (km) for public emergency alerts around the dam.</div>
                    </div>
                    <div style=${{display: 'flex', alignItems: 'center', gap: '10px'}}>
                        <input 
                            type="range" 
                            className="range-input" 
                            min="1" max="50" 
                            value=${radius} 
                            onChange=${(e) => setRadius(e.target.value)} 
                        />
                        <span style=${{width: '40px', fontWeight: 600}}>${radius}km</span>
                    </div>
                </div>
                
                <div className="setting-row">
                    <div>
                        <div className="setting-label">Capacity Alert Threshold</div>
                        <div className="setting-desc">Trigger staff warnings when predicted dam capacity exceeds this %.</div>
                    </div>
                    <div style=${{display: 'flex', alignItems: 'center', gap: '10px'}}>
                        <input 
                            type="number" 
                            className="select-input" 
                            style=${{width: '80px'}}
                            value=${threshold} 
                            onChange=${(e) => setThreshold(e.target.value)} 
                        />
                        <span style=${{fontWeight: 600}}>%</span>
                    </div>
                </div>
            </div>

            <div className="card">
                <div className="card-title">User Interface</div>
                <div className="setting-row">
                    <div>
                        <div className="setting-label">Dark Mode</div>
                        <div className="setting-desc">Toggle high-contrast dark interface theme.</div>
                    </div>
                    <div 
                        className=${`toggle ${theme === 'dark' ? 'on' : ''}`}
                        onClick=${() => {
                            const nt = theme === 'dark' ? 'light' : 'dark';
                            document.documentElement.setAttribute('data-theme', nt);
                            import('../store/index.js').then(m => m.store.setState({ theme: nt }));
                        }}
                    >
                        <div className="toggle-thumb"></div>
                    </div>
                </div>
                
                <div className="setting-row">
                    <div>
                        <div className="setting-label">Auto-Refresh Interval</div>
                        <div className="setting-desc">How often the dashboard polls for new non-streaming data.</div>
                    </div>
                    <select className="select-input">
                        <option>30 Seconds</option>
                        <option>1 Minute</option>
                        <option>5 Minutes</option>
                    </select>
                </div>
            </div>

            <div className="card">
                <div className="card-title">Account & Security</div>
                <div className="setting-row">
                    <div>
                        <div className="setting-label">User Role</div>
                        <div className="setting-desc">Your current system access level.</div>
                    </div>
                    <div className="role-badge">System Administrator</div>
                </div>
                <div style=${{marginTop: '10px'}}>
                    <button className="btn btn-danger" style=${{width: '100%', justifyContent: 'center'}}>Reset All System Sensors</button>
                </div>
            </div>
        </div>
      </div>
    </div>
  `;
};
