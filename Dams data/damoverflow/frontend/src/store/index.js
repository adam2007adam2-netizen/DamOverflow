import * as React from 'react';
const { useState, useEffect } = React;

const createStore = () => {
  let state = {
    sensors: [],
    systemStatus: 'healthy',
    activeAlertsCount: 0,
    latestAlerts: [],
    damLevelData: null,
    floodData: null,
    alertConfig: {
        broadcast_radius_km: 10,
        capacity_threshold_pct: 70
    },
    theme: 'dark',
    activeTab: 'dashboard'
  };
  const listeners = new Set();
  
  return {
    getState: () => state,
    setState: (fn) => {
      state = typeof fn === 'function' ? fn(state) : { ...state, ...fn };
      listeners.forEach(l => l(state));
    },
    subscribe: (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    }
  };
};

export const store = createStore();

export const useStore = (selector = state => state) => {
  const [state, setState] = useState(selector(store.getState()));
  useEffect(() => store.subscribe((s) => setState(selector(s))), [selector]);
  return state;
};
