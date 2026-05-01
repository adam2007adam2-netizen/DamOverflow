import * as React from 'react';
import htm from 'htm';
import { useStore, store } from '../store/index.js';

const html = htm.bind(React.createElement);

export const Sidebar = () => {
  const activeTab = useStore(s => s.activeTab);
  const activeAlertsCount = useStore(s => s.activeAlertsCount);
  
  const setTab = (tab) => store.setState({ activeTab: tab });

  const navs = [
    { id: 'dashboard', icon: 'fa-table-columns', label: 'Dashboard' },
    { id: 'dam', icon: 'fa-water', label: 'Dam Prediction' },
    { id: 'flood', icon: 'fa-cloud-showers-water', label: 'Flood Risk' },
    { id: 'alerts', icon: 'fa-bell', label: 'Alerts History', badge: activeAlertsCount > 0 },
    { id: 'settings', icon: 'fa-gear', label: 'Settings' }
  ];

  return html`
    <div className="sidebar">
      <div className="sidebar-logo">
        <img src="/assets/logo.jpeg" alt="Logo" />
      </div>
      
      ${navs.map(nav => html`
        <div 
          key=${nav.id}
          className=${`nav-item ${activeTab === nav.id ? 'active' : ''}`}
          onClick=${() => setTab(nav.id)}
        >
          <i className=${`fa-solid ${nav.icon}`}></i>
          ${nav.badge && html`<span className="badge"></span>`}
          <div className="nav-tooltip">${nav.label}</div>
        </div>
      `)}
      
      <div className="sidebar-spacer"></div>
      
      <div className="nav-item">
        <i className="fa-solid fa-arrow-right-from-bracket"></i>
        <div className="nav-tooltip">Logout</div>
      </div>
    </div>
  `;
};
