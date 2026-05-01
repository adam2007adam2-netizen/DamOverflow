import * as React from 'react';
import htm from 'htm';
import { useStore, store } from '../store/index.js';

const html = htm.bind(React.createElement);

export const Topbar = ({ isConnected }) => {
  const systemStatus = useStore(s => s.systemStatus);
  const theme = useStore(s => s.theme);
  const activeAlertsCount = useStore(s => s.activeAlertsCount);
  
  const toggleTheme = () => {
    const newTheme = theme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    store.setState(s => ({ ...s, theme: newTheme }));
  };

  return html`
    <div className="topbar">
      <div className="topbar-title">
        <h1>DamOverflow</h1>
        <p style=${{fontStyle: 'italic', color: 'var(--accent)', fontWeight: '600'}}>Deep learning influence prevents deep submergence !</p>
        <p style=${{fontSize: '11px', color: 'var(--text-muted)'}}>Mobilising agents, Humans & artificial to watch over your safety…</p>
      </div>
      
      <div className="topbar-actions">
        <div className=${`status-pill ${systemStatus}`}>
          <div className="status-dot"></div>
          ${systemStatus.toUpperCase()}
        </div>
        
        <div className="refresh-indicator">
          <div className=${`ws-dot ${isConnected ? 'connected' : 'disconnected'}`}></div>
          ${isConnected ? 'Live' : 'Offline'}
        </div>
        
        <div className="role-badge">Admin</div>
        
        <button className="icon-btn" onClick=${toggleTheme} title="Toggle Theme">
          <i className=${`fa-solid ${theme === 'dark' ? 'fa-sun' : 'fa-moon'}`}></i>
        </button>
        
        <button className="icon-btn" onClick=${() => store.setState({ activeTab: 'alerts' })} title="Alerts">
          <i className="fa-regular fa-bell"></i>
          ${activeAlertsCount > 0 && html`<span className="badge">${activeAlertsCount}</span>`}
        </button>
      </div>
    </div>
  `;
};
