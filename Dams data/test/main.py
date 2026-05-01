import pandas as pd
import numpy as np

np.random.seed(42)

n = 25000  # dataset size

# ✅ realistic date pool (keeps seasonality)
base_dates = pd.date_range(start="2015-01-01", end="2024-12-31", freq="D")
dates = np.random.choice(base_dates, size=n)

data = []

morocco_dams = ["Al Wahda", "Oued El Makhazine", "Bin El Ouidane"]
global_dams = ["Three Gorges", "Hoover", "Aswan", "Itaipu"]

for i in range(n):

    date = dates[i]
    month = pd.to_datetime(date).month

    # 40% Morocco, 60% world
    if np.random.rand() < 0.4:
        dam = np.random.choice(morocco_dams)
    else:
        dam = np.random.choice(global_dams)

    # ✅ seasonality (very important realism)
    # Morocco floods mostly in winter (Nov–Feb)
    if month in [11, 12, 1, 2]:
        flood_prob = 0.35
    else:
        flood_prob = 0.1

    is_flood = np.random.rand() < flood_prob

    if is_flood:
        precipitation = np.random.uniform(60, 180)
        inflow = np.random.uniform(800, 3000)
        outflow = inflow * np.random.uniform(0.4, 0.85)
        water_level = np.random.uniform(85, 120)
        temp = np.random.uniform(5, 20)
    else:
        precipitation = np.random.uniform(0, 25)
        inflow = np.random.uniform(50, 600)
        outflow = inflow * np.random.uniform(0.8, 1.2)
        water_level = np.random.uniform(40, 85)
        temp = np.random.uniform(10, 35)

    data.append([
        date,
        water_level,
        inflow,
        outflow,
        precipitation,
        temp,
        dam
    ])

df = pd.DataFrame(data, columns=[
    'date',
    'water_level_m',
    'inflow_m3s',
    'outflow_m3s',
    'precipitation_mm',
    'temperature_c',
    'dam_name'
])

# ✅ sort for time-series realism
df = df.sort_values("date").reset_index(drop=True)

# ✅ save
df.to_csv("dam_dataset_clean.csv", index=False, float_format="%.2f")