# main_fixed.py
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')


# ============================================
# 1. DATA COLLECTION & PREPROCESSING
# ============================================

class DamDataCollector:
    """Collects dam data from GDW-viewer for Leksar Lekbir, SED Wed El Makhazin"""

    def __init__(self, region_coords: dict):
        self.region_coords = region_coords
        self.dams = {
            'Leksar_Lekbir': {'lat': 35.15, 'lon': -5.95},
            'SED_Wed_El_Makhazin': {'lat': 35.08, 'lon': -5.92},
            'Larache_Dam': {'lat': 35.19, 'lon': -6.15}
        }

    def fetch_dam_data(self, dam_name: str, start_date: str, end_date: str) -> pd.DataFrame:
        """Simulate fetching data from GDW-viewer API"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')

        np.random.seed(42)
        n_days = len(dates)

        # Seasonal patterns for Moroccan region
        seasonal_pattern = 30 + 10 * np.sin(np.linspace(0, 4 * np.pi, n_days))
        noise = np.random.normal(0, 0.5, n_days)
        water_level = seasonal_pattern + noise

        # Inflow (m³/s) - correlated with water level changes
        inflow = np.gradient(water_level) * 100 + np.random.normal(0, 5, n_days)
        inflow = np.maximum(inflow, 0)

        # Outflow (m³/s)
        outflow = inflow * 0.6 + np.random.normal(0, 3, n_days)
        outflow = np.maximum(outflow, 0)

        # Precipitation (mm)
        precipitation = 5 + 15 * np.sin(np.linspace(0, 4 * np.pi, n_days))
        precipitation = np.maximum(precipitation + np.random.normal(0, 2, n_days), 0)

        # Temperature (°C)
        temperature = 20 + 10 * np.sin(np.linspace(0, 4 * np.pi, n_days))

        df = pd.DataFrame({
            'date': dates,
            'water_level_m': water_level,
            'inflow_m3s': inflow,
            'outflow_m3s': outflow,
            'precipitation_mm': precipitation,
            'temperature_c': temperature,
            'dam_name': dam_name
        })

        return df

    def collect_all_dams(self, start_date: str, end_date: str) -> pd.DataFrame:
        all_data = []
        for dam_name in self.dams.keys():
            df = self.fetch_dam_data(dam_name, start_date, end_date)
            all_data.append(df)
        return pd.concat(all_data, ignore_index=True)


class FloodDataCollector:
    """Collects soil and flood data from soilGrid for Larache region"""

    def __init__(self):
        self.region = 'Larache'
        self.coords = {'lat_min': 35.05, 'lat_max': 35.35,
                       'lon_min': -6.20, 'lon_max': -5.85}

    def fetch_soil_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Simulate soilGrid data"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        n_days = len(dates)

        np.random.seed(123)

        # Soil moisture (%)
        seasonal_moisture = 40 + 20 * np.sin(np.linspace(0, 4 * np.pi, n_days))
        moisture_noise = np.random.normal(0, 5, n_days)
        soil_moisture = np.clip(seasonal_moisture + moisture_noise, 0, 100)

        # Soil saturation (%)
        soil_saturation = soil_moisture * 0.9 + np.random.normal(0, 3, n_days)
        soil_saturation = np.clip(soil_saturation, 0, 100)

        # Groundwater level (m)
        groundwater = 5 - 3 * np.sin(np.linspace(0, 4 * np.pi, n_days)) + np.random.normal(0, 0.3, n_days)

        # Historical flood events (binary label)
        flood_events = np.zeros(n_days)
        flood_conditions = (soil_saturation > 85) & (soil_moisture > 80) & (groundwater < 2)
        flood_events[flood_conditions] = 1

        df = pd.DataFrame({
            'date': dates,
            'soil_moisture_pct': soil_moisture,
            'soil_saturation_pct': soil_saturation,
            'groundwater_level_m': groundwater,
            'flood_occurred': flood_events,
            'region': self.region
        })

        return df


class TimeSeriesDataset(Dataset):
    """Dataset for time series forecasting"""

    def __init__(self, features, targets, seq_length=30, pred_length=7):
        self.features = features
        self.targets = targets
        self.seq_length = seq_length
        self.pred_length = pred_length

    def __len__(self):
        return len(self.features) - self.seq_length - self.pred_length + 1

    def __getitem__(self, idx):
        x = self.features[idx:idx + self.seq_length]
        y = self.targets[idx + self.seq_length:idx + self.seq_length + self.pred_length]
        return torch.FloatTensor(x), torch.FloatTensor(y)


# ============================================
# 2. TEMPORAL FUSION TRANSFORMER (FIXED)
# ============================================

class TemporalFusionTransformer(nn.Module):
    """Fixed TFT implementation for dam water level prediction"""

    def __init__(self, input_dim: int, hidden_dim: int = 128, num_heads: int = 8,
                 num_layers: int = 3, dropout: float = 0.1, pred_length: int = 7):
        super().__init__()

        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.pred_length = pred_length

        # Input embedding
        self.input_embedding = nn.Linear(input_dim, hidden_dim)

        # Positional encoding
        self.pos_encoding = nn.Parameter(torch.randn(1, 100, hidden_dim))

        # Transformer encoder layers
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=hidden_dim,
            nhead=num_heads,
            dim_feedforward=hidden_dim * 4,
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)

        # LSTM for temporal processing
        self.lstm = nn.LSTM(
            input_size=hidden_dim,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=dropout
        )

        # Variable selection network
        self.variable_selection = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid()
        )

        # Static covariate encoder
        self.static_encoder = nn.Sequential(
            nn.Linear(32, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim)
        )

        # Output layers - FIXED: Match dimensions properly
        self.output_layer = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 1)
        )

        # For autoregressive prediction
        self.ar_embedding = nn.Linear(1, hidden_dim)

    def forward(self, x, static_features=None):
        """
        x: input features [batch_size, seq_len, input_dim]
        """
        batch_size, seq_len, _ = x.shape

        # Input embedding
        x_embedded = self.input_embedding(x)

        # Add positional encoding
        x_embedded = x_embedded + self.pos_encoding[:, :seq_len, :]

        # Variable selection (attention over features)
        variable_weights = self.variable_selection(x_embedded)
        x_weighted = x_embedded * variable_weights

        # Transformer encoding
        x_transformed = self.transformer_encoder(x_weighted)

        # LSTM for temporal dependencies
        lstm_out, (hidden, cell) = self.lstm(x_transformed)

        # Static features conditioning (if provided)
        if static_features is not None:
            static_encoded = self.static_encoder(static_features)
            static_encoded = static_encoded.unsqueeze(1).expand(-1, seq_len, -1)
            lstm_out = lstm_out + static_encoded

        # Predict next pred_length steps - FIXED: Proper autoregressive loop
        predictions = []

        # Use the last LSTM output as initial state for prediction
        current_hidden = lstm_out[:, -1:, :]  # [batch_size, 1, hidden_dim]

        for t in range(self.pred_length):
            # Project to output
            pred = self.output_layer(current_hidden)  # [batch_size, 1, 1]
            predictions.append(pred)

            # Prepare next input (embed the prediction for next step)
            if t < self.pred_length - 1:
                # Embed the prediction back to hidden_dim for next step
                current_hidden = self.ar_embedding(pred)  # [batch_size, 1, hidden_dim]

        # Stack predictions
        predictions = torch.cat(predictions, dim=1)  # [batch_size, pred_length, 1]
        return predictions

    def predict_water_level(self, input_sequence, static_features=None):
        """Predict dam water level"""
        self.eval()
        with torch.no_grad():
            if not isinstance(input_sequence, torch.Tensor):
                input_sequence = torch.FloatTensor(input_sequence)
            if len(input_sequence.shape) == 2:
                input_sequence = input_sequence.unsqueeze(0)

            predictions = self.forward(input_sequence, static_features)
        return predictions.squeeze()


# ============================================
# 3. SEQ2SEQ LSTM FOR FLOOD PROBABILITY (FIXED)
# ============================================

class Seq2SeqLSTM(nn.Module):
    """Fixed Sequence-to-Sequence LSTM for flood probability prediction"""

    def __init__(self, input_dim: int, hidden_dim: int = 64, num_layers: int = 2,
                 dropout: float = 0.2, pred_length: int = 7):
        super().__init__()

        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.pred_length = pred_length

        # Encoder LSTM
        self.encoder_lstm = nn.LSTM(
            input_size=input_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout
        )

        # Decoder LSTM
        self.decoder_lstm = nn.LSTM(
            input_size=hidden_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout
        )

        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim,
            num_heads=4,
            dropout=dropout,
            batch_first=True
        )

        # Output layers for flood probability
        self.flood_probability = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid()
        )

        # Risk level classifier
        self.risk_level = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, 3),
            nn.Softmax(dim=-1)
        )

    def forward(self, x):
        batch_size, seq_len, _ = x.shape

        # Encoder
        encoder_outputs, (hidden, cell) = self.encoder_lstm(x)

        # Initialize decoder with encoder's last hidden state
        # Reshape to match decoder's expected input
        decoder_input = hidden[-1:].permute(1, 0, 2)  # [batch_size, 1, hidden_dim]

        # Decoder with attention
        decoder_outputs = []
        for t in range(self.pred_length):
            decoder_output, (hidden, cell) = self.decoder_lstm(decoder_input, (hidden, cell))

            # Apply attention over encoder outputs
            attn_output, attn_weights = self.attention(
                query=decoder_output,
                key=encoder_outputs,
                value=encoder_outputs
            )

            # Combine attention output with decoder output
            combined = decoder_output + attn_output
            decoder_outputs.append(combined)

            # Prepare next decoder input (use current output for next step)
            if t < self.pred_length - 1:
                decoder_input = decoder_output

        # Stack decoder outputs
        decoder_outputs = torch.cat(decoder_outputs, dim=1)  # [batch_size, pred_length, hidden_dim]

        # Predict flood probability and risk level
        flood_probs = self.flood_probability(decoder_outputs)  # [batch_size, pred_length, 1]
        risk_levels = self.risk_level(decoder_outputs)  # [batch_size, pred_length, 3]

        return flood_probs, risk_levels

    def predict_flood_risk(self, input_sequence):
        """Predict flood probability and risk level"""
        self.eval()
        with torch.no_grad():
            if not isinstance(input_sequence, torch.Tensor):
                input_sequence = torch.FloatTensor(input_sequence)
            if len(input_sequence.shape) == 2:
                input_sequence = input_sequence.unsqueeze(0)

            flood_probs, risk_levels = self.forward(input_sequence)

        return flood_probs.squeeze(), risk_levels.squeeze()


# ============================================
# 4. TRAINING AND EVALUATION (FIXED)
# ============================================

class ModelTrainer:
    """Trainer for both TFT and Seq2Seq models"""

    def __init__(self, model, model_name, learning_rate=0.001):
        self.model = model
        self.model_name = model_name
        self.optimizer = optim.Adam(model.parameters(), lr=learning_rate)
        self.criterion = nn.MSELoss()

    def train_epoch(self, dataloader):
        self.model.train()
        total_loss = 0

        for batch_x, batch_y in dataloader:
            self.optimizer.zero_grad()

            # Forward pass based on model type
            if self.model_name == 'TFT':
                predictions = self.model(batch_x)
                # Ensure shapes match: predictions [batch, pred_len, 1], batch_y [batch, pred_len, 1]
                loss = self.criterion(predictions, batch_y)
            else:  # Seq2Seq
                predictions, _ = self.model(batch_x)
                # For flood prediction, target is the first feature (flood_occurred)
                target = batch_y[:, :, 0:1]  # Extract flood occurrence column
                # Ensure both have same shape
                loss = self.criterion(predictions, target)

            loss.backward()
            torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)  # Gradient clipping
            self.optimizer.step()
            total_loss += loss.item()

        return total_loss / len(dataloader)

    def evaluate(self, dataloader):
        self.model.eval()
        total_loss = 0
        all_predictions = []
        all_targets = []

        with torch.no_grad():
            for batch_x, batch_y in dataloader:
                if self.model_name == 'TFT':
                    predictions = self.model(batch_x)
                    target = batch_y
                else:
                    predictions, _ = self.model(batch_x)
                    target = batch_y[:, :, 0:1]

                loss = self.criterion(predictions, target)
                total_loss += loss.item()

                all_predictions.append(predictions.cpu().numpy())
                all_targets.append(target.cpu().numpy())

        avg_loss = total_loss / len(dataloader)
        predictions = np.concatenate(all_predictions, axis=0)
        targets = np.concatenate(all_targets, axis=0)

        return avg_loss, predictions, targets


# ============================================
# 5. VISUALIZATION AND MONITORING
# ============================================

class RegionMonitor:
    """Monitor and visualize predictions for Leksar Lekbir, Larache region"""

    def __init__(self):
        self.region_info = {
            'Leksar_Lekbir': {'risk_level': 'moderate', 'capacity_mcm': 50},
            'SED_Wed_El_Makhazin': {'risk_level': 'high', 'capacity_mcm': 85},
            'Larache': {'risk_level': 'critical', 'capacity_mcm': 30}
        }

    def plot_dam_forecast(self, historical, forecast, dam_name):
        """Plot dam water level forecast"""
        fig, axes = plt.subplots(2, 1, figsize=(12, 8))

        # Water level forecast
        axes[0].plot(range(len(historical)), historical, 'b-', label='Historical', linewidth=2)
        forecast_start = len(historical)
        forecast_end = forecast_start + len(forecast)
        axes[0].plot(range(forecast_start, forecast_end), forecast, 'r--', label='Forecast', linewidth=2)
        axes[0].fill_between(range(forecast_start, forecast_end),
                             forecast - 0.5, forecast + 0.5,
                             alpha=0.3, color='red', label='Uncertainty')
        axes[0].set_title(f'{dam_name} - Water Level Forecast (7 days)', fontsize=14)
        axes[0].set_ylabel('Water Level (m)', fontsize=12)
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        # Risk assessment
        risk_info = self.region_info.get(dam_name, {'risk_level': 'unknown'})
        risk_color = 'red' if risk_info['risk_level'] == 'critical' else 'orange' if risk_info[
                                                                                         'risk_level'] == 'high' else 'green'

        axes[1].text(0.5, 0.7, f"Risk Level: {risk_info['risk_level'].upper()}",
                     fontsize=16, ha='center', color=risk_color, fontweight='bold')
        axes[1].text(0.5, 0.5, f"Capacity: {risk_info['capacity_mcm']} MCM",
                     fontsize=14, ha='center')
        axes[1].axis('off')

        plt.tight_layout()
        plt.savefig(f'{dam_name.replace(" ", "_")}_forecast.png', dpi=100)
        plt.show()

    def plot_flood_probability(self, soil_data, flood_probs, risk_levels):
        """Plot flood probability forecast"""
        fig, axes = plt.subplots(3, 1, figsize=(12, 10))

        # Soil moisture
        axes[0].plot(soil_data['date'].values[-60:], soil_data['soil_moisture_pct'].values[-60:],
                     'g-', label='Soil Moisture', linewidth=2)
        axes[0].axhline(y=80, color='r', linestyle='--', label='Alert Threshold')
        axes[0].set_ylabel('Soil Moisture (%)', fontsize=12)
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        # Flood probability forecast
        forecast_dates = pd.date_range(start=soil_data['date'].iloc[-1] + timedelta(days=1),
                                       periods=len(flood_probs), freq='D')
        axes[1].plot(forecast_dates, flood_probs, 'r-o', label='Flood Probability', linewidth=2, markersize=6)
        axes[1].fill_between(forecast_dates, 0, flood_probs, alpha=0.3, color='red')
        axes[1].axhline(y=0.5, color='orange', linestyle='--', label='Warning (50%)')
        axes[1].axhline(y=0.7, color='red', linestyle='--', label='Alert (70%)')
        axes[1].set_ylabel('Probability', fontsize=12)
        axes[1].set_ylim(0, 1)
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        # Risk levels
        risk_labels = ['Low Risk', 'Medium Risk', 'High Risk']
        risk_colors = ['green', 'yellow', 'red']

        # Handle case where risk_levels might be 2D
        if len(risk_levels.shape) == 2 and risk_levels.shape[0] > 1:
            for i in range(min(7, len(risk_levels))):
                day_risk = risk_levels[i]
                max_risk_idx = np.argmax(day_risk)
                axes[2].bar(i, day_risk[max_risk_idx], color=risk_colors[max_risk_idx], alpha=0.7)
                axes[2].text(i, day_risk[max_risk_idx], risk_labels[max_risk_idx],
                             ha='center', va='bottom', fontsize=9)
        else:
            # Fallback for single prediction
            for i in range(min(7, len(risk_levels) if len(risk_levels.shape) > 0 else 7)):
                axes[2].bar(i, 0.5, color='gray', alpha=0.7)
                axes[2].text(i, 0.5, 'Data', ha='center', va='bottom', fontsize=9)

        axes[2].set_xlabel('Days Ahead', fontsize=12)
        axes[2].set_ylabel('Risk Level', fontsize=12)
        axes[2].set_xticks(range(7))
        axes[2].set_xticklabels([f'Day {i + 1}' for i in range(7)])
        axes[2].set_ylim(0, 1.1)
        axes[2].grid(True, alpha=0.3)

        plt.suptitle('Larache Region - Flood Risk Forecast', fontsize=16, fontweight='bold')
        plt.tight_layout()
        plt.savefig('larache_flood_forecast.png', dpi=100)
        plt.show()


# ============================================
# 6. MAIN EXECUTION PIPELINE
# ============================================

def main():
    print("=" * 60)
    print("DAM WATER LEVEL & FLOOD PREDICTION SYSTEM")
    print("Region: Leksar Lekbir, SED Wed El Makhazin, Larache")
    print("=" * 60)

    # 1. Data Collection
    print("\n[1/6] Collecting data from GDW-viewer and soilGrid...")
    dam_collector = DamDataCollector(region_coords={'min_lat': 35.0, 'max_lat': 35.4,
                                                    'min_lon': -6.2, 'max_lon': -5.8})
    flood_collector = FloodDataCollector()

    # Collect recent 2 years of data
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=730)).strftime('%Y-%m-%d')

    dam_data = dam_collector.collect_all_dams(start_date, end_date)
    flood_data = flood_collector.fetch_soil_data(start_date, end_date)

    print(f"   - Dam data collected: {len(dam_data)} records")
    print(f"   - Flood data collected: {len(flood_data)} records")

    # 2. Data Preprocessing
    print("\n[2/6] Preprocessing data...")

    # Prepare features for dam prediction
    dam_features = ['water_level_m', 'inflow_m3s', 'outflow_m3s',
                    'precipitation_mm', 'temperature_c']
    dam_scaler = MinMaxScaler()
    dam_scaled = dam_scaler.fit_transform(dam_data[dam_features])

    # Target is water level (first feature)
    dam_target = dam_scaled[:, 0:1]  # [samples, 1]

    # Prepare features for flood prediction
    flood_features = ['soil_moisture_pct', 'soil_saturation_pct', 'groundwater_level_m']
    flood_scaler = MinMaxScaler()
    flood_scaled = flood_scaler.fit_transform(flood_data[flood_features])
    flood_target = flood_data['flood_occurred'].values.reshape(-1, 1)

    # 3. Create Datasets
    print("\n[3/6] Creating time series datasets...")
    seq_length = 30
    pred_length = 7

    # Dam dataset - use dam_target as target
    dam_dataset = TimeSeriesDataset(dam_scaled, dam_target, seq_length, pred_length)
    dam_train_size = int(0.8 * len(dam_dataset))
    dam_test_size = len(dam_dataset) - dam_train_size
    dam_train, dam_test = torch.utils.data.random_split(dam_dataset, [dam_train_size, dam_test_size])
    dam_train_loader = DataLoader(dam_train, batch_size=32, shuffle=True)
    dam_test_loader = DataLoader(dam_test, batch_size=32, shuffle=False)

    print(f"   Dam dataset size: {len(dam_dataset)} sequences")
    print(f"   Training samples: {dam_train_size}, Test samples: {dam_test_size}")

    # Flood dataset
    flood_dataset = TimeSeriesDataset(flood_scaled, flood_target, seq_length, pred_length)
    flood_train_size = int(0.8 * len(flood_dataset))
    flood_test_size = len(flood_dataset) - flood_train_size
    flood_train, flood_test = torch.utils.data.random_split(flood_dataset, [flood_train_size, flood_test_size])
    flood_train_loader = DataLoader(flood_train, batch_size=32, shuffle=True)
    flood_test_loader = DataLoader(flood_test, batch_size=32, shuffle=False)

    print(f"   Flood dataset size: {len(flood_dataset)} sequences")
    print(f"   Training samples: {flood_train_size}, Test samples: {flood_test_size}")

    # 4. Initialize Models
    print("\n[4/6] Initializing models...")

    # TFT for dam prediction
    tft_model = TemporalFusionTransformer(
        input_dim=len(dam_features),
        hidden_dim=128,
        num_heads=8,
        num_layers=3,
        dropout=0.1,
        pred_length=pred_length
    )

    # Seq2Seq LSTM for flood prediction
    seq2seq_model = Seq2SeqLSTM(
        input_dim=len(flood_features),
        hidden_dim=64,
        num_layers=2,
        dropout=0.2,
        pred_length=pred_length
    )

    print(f"   TFT Model parameters: {sum(p.numel() for p in tft_model.parameters()):,}")
    print(f"   Seq2Seq Model parameters: {sum(p.numel() for p in seq2seq_model.parameters()):,}")

    # 5. Train Models
    print("\n[5/6] Training models...")

    tft_trainer = ModelTrainer(tft_model, 'TFT', learning_rate=0.001)
    flood_trainer = ModelTrainer(seq2seq_model, 'Seq2Seq', learning_rate=0.001)

    n_epochs = 30  # Reduced for faster testing, increase to 100+ for better results

    print("\nTraining TFT for Dam Water Level Prediction:")
    tft_train_losses = []
    tft_val_losses = []

    for epoch in range(n_epochs):
        train_loss = tft_trainer.train_epoch(dam_train_loader)
        tft_train_losses.append(train_loss)

        if (epoch + 1) % 5 == 0:
            val_loss, _, _ = tft_trainer.evaluate(dam_test_loader)
            tft_val_losses.append(val_loss)
            print(f"  Epoch {epoch + 1}/{n_epochs} - Train Loss: {train_loss:.6f}, Val Loss: {val_loss:.6f}")

    print("\nTraining Seq2Seq LSTM for Flood Probability:")
    flood_train_losses = []
    flood_val_losses = []

    for epoch in range(n_epochs):
        train_loss = flood_trainer.train_epoch(flood_train_loader)
        flood_train_losses.append(train_loss)

        if (epoch + 1) % 5 == 0:
            val_loss, _, _ = flood_trainer.evaluate(flood_test_loader)
            flood_val_losses.append(val_loss)
            print(f"  Epoch {epoch + 1}/{n_epochs} - Train Loss: {train_loss:.6f}, Val Loss: {val_loss:.6f}")

    # 6. Generate Predictions and Visualize
    print("\n[6/6] Generating predictions and visualizations...")

    monitor = RegionMonitor()

    # Predict for each dam
    for dam_name in dam_collector.dams.keys():
        dam_specific_data = dam_data[dam_data['dam_name'] == dam_name]
        dam_scaled_specific = dam_scaler.transform(dam_specific_data[dam_features])

        # Get last sequence for prediction
        last_sequence = dam_scaled_specific[-seq_length:]

        # Make prediction
        tft_model.eval()
        with torch.no_grad():
            prediction_scaled = tft_model.predict_water_level(last_sequence)

        # Inverse transform predictions
        # Create dummy array for inverse transform
        dummy_features = np.zeros((prediction_scaled.shape[0], len(dam_features)))
        dummy_features[:, 0] = prediction_scaled.numpy()
        prediction = dam_scaler.inverse_transform(dummy_features)[:, 0]

        historical = dam_specific_data['water_level_m'].values[-60:]  # Last 60 days

        # Get the actual historical sequence for plotting
        monitor.plot_dam_forecast(historical, prediction, dam_name)

        # Print current status
        current_level = historical[-1]
        predicted_peak = prediction.max()
        print(f"\n{dam_name} Status:")
        print(f"  Current water level: {current_level:.2f}m")
        print(f"  Predicted peak (7 days): {predicted_peak:.2f}m")
        print(f"  Change: {(predicted_peak - current_level):+.2f}m")

        if predicted_peak > current_level + 2.0:
            print(f"  ⚠️  WARNING: Significant water level increase expected!")

    # Predict flood probability for Larache
    last_flood_sequence = flood_scaled[-seq_length:]
    flood_probs, risk_levels = seq2seq_model.predict_flood_risk(last_flood_sequence)

    # Convert to numpy
    flood_probs_np = flood_probs.numpy()
    risk_levels_np = risk_levels.numpy()

    monitor.plot_flood_probability(flood_data, flood_probs_np, risk_levels_np)

    # Print flood warning summary
    print("\n" + "=" * 60)
    print("FLOOD RISK ASSESSMENT - LARACHE REGION")
    print("=" * 60)

    max_flood_prob = flood_probs_np.max()
    print(f"Maximum flood probability in next 7 days: {max_flood_prob * 100:.1f}%")

    # Get risk level for the highest probability day
    risk_day = np.argmax(flood_probs_np)
    if len(risk_levels_np.shape) == 2:
        risk_level = risk_labels[np.argmax(risk_levels_np[risk_day])]
    else:
        risk_level = "Moderate"

    if max_flood_prob > 0.7:
        print(f"⚠️  CRITICAL: High flood risk expected! Immediate action required.")
        print(f"   Risk Level: {risk_level.upper()}")
        print(f"   Recommended: Activate emergency protocols, monitor river levels")
    elif max_flood_prob > 0.5:
        print(f"⚠️  WARNING: Moderate flood risk. Monitor conditions closely.")
        print(f"   Risk Level: {risk_level.upper()}")
        print(f"   Recommended: Increase monitoring frequency, prepare resources")
    else:
        print(f"✓  LOW flood risk. Normal operations can continue.")
        print(f"   Risk Level: {risk_level.upper()}")

    # Daily forecast breakdown
    print("\n7-Day Flood Probability Forecast:")
    forecast_dates = pd.date_range(start=datetime.now() + timedelta(days=1), periods=7, freq='D')
    for i, (date, prob) in enumerate(zip(forecast_dates, flood_probs_np[:7])):
        risk_emoji = "🔴" if prob > 0.7 else "🟡" if prob > 0.5 else "🟢"
        print(f"  {date.strftime('%Y-%m-%d')}: {risk_emoji} {prob * 100:.1f}%")

    # Save models
    torch.save(tft_model.state_dict(), 'tft_dam_model.pth')
    torch.save(seq2seq_model.state_dict(), 'seq2seq_flood_model.pth')
    print("\n✓ Models saved successfully!")
    print("  - tft_dam_model.pth")
    print("  - seq2seq_flood_model.pth")

    return tft_model, seq2seq_model


if __name__ == "__main__":
    # Define risk labels for later use
    risk_labels = ['Low Risk', 'Medium Risk', 'High Risk']

    tft_model, seq2seq_model = main()