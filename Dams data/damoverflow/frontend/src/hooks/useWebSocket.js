import * as React from 'react';
const { useState, useEffect } = React;
import { store } from '../store/index.js';

export const useWebSocket = () => {
  const [isConnected, setIsConnected] = useState(false);
  
  useEffect(() => {
    let ws;
    let reconnectTimer;
    
    const connect = () => {
      ws = new WebSocket('ws://localhost:8000/ws/sensors');
      
      ws.onopen = () => {
        setIsConnected(true);
        console.log('WS Connected');
      };
      
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'sensor_update') {
            store.setState(s => ({
              ...s,
              sensors: data.payload.sensors,
              systemStatus: data.payload.system_status,
              activeAlertsCount: data.payload.active_alerts,
              latestAlerts: data.payload.latest_alerts
            }));
          }
        } catch (e) {
          console.error('WS Parse Error', e);
        }
      };
      
      ws.onclose = () => {
        setIsConnected(false);
        console.log('WS Disconnected. Reconnecting in 3s...');
        reconnectTimer = setTimeout(connect, 3000);
      };
    };
    
    connect();
    
    return () => {
      clearTimeout(reconnectTimer);
      if (ws) ws.close();
    };
  }, []);
  
  return isConnected;
};
