import * as React from 'react';
import htm from 'htm';
import { DamLevelChart } from '../components/DamLevelChart.js';
import { useStore } from '../store/index.js';

const html = htm.bind(React.createElement);

export const DamPredictionView = () => {
  const damLevelData = useStore(s => s.damLevelData);

  return html`
    <div className="page">
      <div style=${{maxWidth: '1200px', margin: '0 auto'}}>
        <div className="page-header">
          <div>
            <h2>Dam Water Level Prediction</h2>
            <p style=${{color: 'var(--text-muted)'}}>Larache Region Monitoring</p>
          </div>
          <div className="dam-selector">
            <button className="dam-btn active">Oued El Makhazine</button>
            <button className="dam-btn">Larache Dam</button>
            <button className="dam-btn">Leksar Lekbir</button>
          </div>
        </div>

        <div style=${{display: 'flex', flexDirection: 'column', gap: '20px'}}>
            <${DamLevelChart} />
            
            <div className="page-grid-2">
                <div className="card">
                    <div className="card-title">Technical Details</div>
                    <div style=${{display: 'flex', flexDirection: 'column', gap: '10px'}}>
                        <div style=${{display: 'flex', justifyContent: 'space-between'}}>
                            <span style=${{color: 'var(--text-muted)'}}>Model Architecture</span>
                            <span style=${{fontWeight: 600}}>Temporal Fusion Transformer</span>
                        </div>
                        <div style=${{display: 'flex', justifyContent: 'space-between'}}>
                            <span style=${{color: 'var(--text-muted)'}}>Inference Mode</span>
                            <span>${damLevelData?.model_mode || 'N/A'}</span>
                        </div>
                        <div style=${{display: 'flex', justifyContent: 'space-between'}}>
                            <span style=${{color: 'var(--text-muted)'}}>Prediction Window</span>
                            <span>7 Days</span>
                        </div>
                        <div style=${{display: 'flex', justifyContent: 'space-between'}}>
                            <span style=${{color: 'var(--text-muted)'}}>Last Training Date</span>
                            <span>2024-04-28</span>
                        </div>
                    </div>
                </div>

                <div className="card">
                    <div className="card-title">Actionable Insights</div>
                    <div style=${{fontSize: '13px', lineHeight: 1.6}}>
                        <p style=${{marginBottom: '10px'}}>Based on the current forecast, the water level is expected to remain stable below the 70% threshold.</p>
                        <p style=${{color: 'var(--success)', fontWeight: 600}}>No immediate discharge operations required.</p>
                        <div style=${{marginTop: '15px'}}>
                            <button className="btn btn-outline" style=${{width: '100%', justifyContent: 'center'}}>Download Full Prediction Report</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
      </div>
    </div>
  `;
};
