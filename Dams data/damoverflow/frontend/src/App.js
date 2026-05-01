import * as React from 'react';
import htm from 'htm';
import { useStore } from './store/index.js';
import { useWebSocket } from './hooks/useWebSocket.js';
import { Sidebar } from './components/Sidebar.js';
import { Topbar } from './components/Topbar.js';

// Pages
import { DashboardView } from './pages/DashboardView.js';
import { FloodView } from './pages/FloodView.js';
import { DamPredictionView } from './pages/DamPredictionView.js';
import { AlertsView } from './pages/AlertsView.js';
import { SettingsView } from './pages/SettingsView.js';

const html = htm.bind(React.createElement);

export const App = () => {
  const isConnected = useWebSocket();
  const activeTab = useStore(s => s.activeTab);
  
  const renderView = () => {
    switch(activeTab) {
      case 'dashboard': return html`<${DashboardView} />`;
      case 'dam':       return html`<${DamPredictionView} />`;
      case 'flood':     return html`<${FloodView} />`;
      case 'alerts':    return html`<${AlertsView} />`;
      case 'settings':  return html`<${SettingsView} />`;
      default:          return html`<${DashboardView} />`;
    }
  };

  return html`
    <div className="app">
      <${Sidebar} />
      
      <div className="main">
        <${Topbar} isConnected=${isConnected} />
        ${renderView()}
      </div>
    </div>
  `;
};
