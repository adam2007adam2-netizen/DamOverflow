import * as React from 'react';
import { createRoot } from 'react-dom/client';
import htm from 'htm';
import { App } from './src/App.js';

const html = htm.bind(React.createElement);

// Mount
try {
  console.log("Mounting DamOverflow Modular App...");
  const rootElement = document.getElementById('root');
  if (!rootElement) throw new Error("Root element not found");
  
  const root = createRoot(rootElement);
  root.render(html`<${App} />`);
  
  console.log("App mounted successfully");
} catch (error) {
  console.error("Failed to mount React app:", error);
  document.getElementById('root').innerHTML = `
    <div style="padding: 40px; color: #ef4444; background: #08101f; height: 100vh; font-family: sans-serif;">
      <h2 style="margin-bottom: 10px;">Critical: Application Failed to Load</h2>
      <p style="color: #8098b8; font-size: 14px;">Error: ${error.message}</p>
      <pre style="margin-top: 20px; padding: 15px; background: #0f1a2e; border-radius: 8px; font-size: 12px; overflow: auto;">${error.stack}</pre>
    </div>
  `;
}
