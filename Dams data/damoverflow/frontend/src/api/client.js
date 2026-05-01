import { store } from '../store/index.js';

const API_BASE = 'http://localhost:8000/api';

export const api = {
  fetchDamPredictions: async () => {
    try {
      const res = await fetch(`${API_BASE}/predictions/dam-level`);
      if (!res.ok) throw new Error("Failed to fetch dam predictions");
      const data = await res.json();
      store.setState(s => ({ ...s, damLevelData: data }));
      return data;
    } catch (e) {
      console.error(e);
      return null;
    }
  },

  fetchFloodPredictions: async () => {
    try {
      const res = await fetch(`${API_BASE}/predictions/flood`);
      if (!res.ok) throw new Error("Failed to fetch flood predictions");
      const data = await res.json();
      store.setState(s => ({ ...s, floodData: data }));
      return data;
    } catch (e) {
      console.error(e);
      return null;
    }
  },

  fetchAlerts: async () => {
    try {
        const res = await fetch(`${API_BASE}/alerts`);
        if (!res.ok) throw new Error("Failed to fetch alerts");
        const data = await res.json();
        store.setState(s => ({ ...s, latestAlerts: data }));
        return data;
    } catch (e) {
        console.error(e);
        return [];
    }
  },

  fetchConfig: async () => {
    try {
        const res = await fetch(`${API_BASE}/alerts/config`);
        if (!res.ok) throw new Error("Failed to fetch config");
        const data = await res.json();
        store.setState(s => ({ ...s, alertConfig: data }));
        return data;
    } catch (e) {
        console.error(e);
        return null;
    }
  },

  updateConfig: async (config) => {
    try {
        const res = await fetch(`${API_BASE}/alerts/config`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config)
        });
        if (!res.ok) throw new Error("Failed to update config");
        const data = await res.json();
        store.setState(s => ({ ...s, alertConfig: data }));
        return data;
    } catch (e) {
        console.error(e);
        return null;
    }
  },

  ackAlert: async (id) => {
    try {
      const res = await fetch(`${API_BASE}/alerts/acknowledge`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ alert_id: id })
      });
      if (res.ok) {
          // Refresh alerts
          api.fetchAlerts();
      }
    } catch (e) {
      console.error(e);
    }
  }
};
