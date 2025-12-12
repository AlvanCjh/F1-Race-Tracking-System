import os
import fastf1
import fastf1.plotting
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from dotenv import load_dotenv

# --- 1. CONFIGURATION ---
load_dotenv()
fastf1.plotting.setup_mpl()

CACHE_DIR = os.getenv('CACHE_DIR', 'cache')
SEASON = int(os.getenv('SEASON', 2023))
GP = os.getenv('GRAND_PRIX', 'Las Vegas')
SESSION_TYPE = os.getenv('SESSION_TYPE', 'R')
START_LAP = int(os.getenv('START_LAP', 1))
target_end_lap = int(os.getenv('END_LAP', 0))
INTERVAL = int(os.getenv('ANIMATION_SPEED', 50))

if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)
fastf1.Cache.enable_cache(CACHE_DIR)

# --- 2. COLORS ---
TEAM_COLORS = {
    'Red Bull': '#0600EF', 'Mercedes': '#00D2BE', 'Ferrari': '#DC0000', 
    'McLaren': '#FF8700', 'Aston': '#006F62', 'Alpine': '#0090FF', 
    'Williams': '#005AFF', 'Haas': '#FFFFFF', 'Kick': '#52E252', 
    'Sauber': '#52E252', 'RB': '#1634CB', 'AlphaTauri': '#2B4562'
}
DRIVER_OVERRIDES = {
    'VER': '#FF0000', 'HAM': '#00D2BE', 'COL': '#005AFF', 'BEA': '#DC0000', 
    'LAW': '#1634CB', 'ANT': '#00D2BE', 'BOR': '#52E252', 'DOO': '#0090FF'
}

def get_driver_color(driver_abbr, session_results):
    if driver_abbr in DRIVER_OVERRIDES: return DRIVER_OVERRIDES[driver_abbr]
    try:
        driver_row = session_results.loc[session_results['Abbreviation'] == driver_abbr]
        if not driver_row.empty:
            team_name = driver_row.iloc[0]['TeamName']
            for key, color in TEAM_COLORS.items():
                if key in team_name: return color
        return fastf1.plotting.driver_color(driver_abbr)
    except: return '#FFFFFF'

# --- 3. DATA LOADING ---
print(f"Loading {GP} {SEASON}...")
try:
    session = fastf1.get_session(SEASON, GP, SESSION_TYPE)
    session.load()
except Exception as e:
    print(f"CRITICAL ERROR: {e}")
    exit()

drivers_list = session.results['Abbreviation'].tolist()
total_laps_race = session.laps['LapNumber'].max()
END_LAP = int(total_laps_race) if (target_end_lap == 0 or target_end_lap > total_laps_race) else target_end_lap

# --- 4. PROCESSING (FOOLPROOF MODE) ---
driver_data = {}
print("Processing data...")

# We need a reference for the Lap Counter.
# The winner (first in list) usually has the most complete data.
race_leader = drivers_list[0] 

for driver in drivers_list:
    try:
        laps = session.laps.pick_drivers(driver)
        mask = (laps['LapNumber'] >= START_LAP) & (laps['LapNumber'] <= END_LAP)
        laps_view = laps[mask]
        
        if not laps_view.empty:
            # Get Basic Position Data
            pos = laps_view.get_pos_data()
            
            # CRITICAL FIX: Save 'LapNumber' inside the position data
            # This allows us to know exactly which lap the car is on at any X/Y coordinate.
            # We merge the LapNumber from 'laps_view' into 'pos' based on time.
            # But get_pos_data() doesn't always have LapNumber, so we just use the reference from the loop.
            # Actually, a simpler way: We don't need it for everyone, JUST the leader.
            
            # Keep only essential columns to save memory
            subset = pos[['Date', 'X', 'Y']].copy()
            subset['Driver'] = driver
            
            # If this is the Race Leader, we attach the Lap Number column!
            if driver == race_leader:
                # We need to map timestamps to lap numbers.
                # get_pos_data returns data usually covering the whole session chunk.
                # The 'Source' column in pos data isn't LapNumber.
                # We will fix this in the "Sync" step below.
                pass 
                
            driver_data[driver] = subset
    except:
        continue

if not driver_data:
    print("Error: No data found.")
    exit()

# --- 5. SYNC & ADD LAP COUNTER ---
print("Synchronizing...")
all_pos = pd.concat(driver_data.values())
min_time = all_pos['Date'].min()
max_time = all_pos['Date'].max()
common_index = pd.date_range(start=min_time, end=max_time, freq='100ms')

synced_data = []

# Prepare Leader Lap Reference Table
# We look at the leader's laps to see when each lap started.
leader_laps_info = session.laps.pick_drivers(race_leader)[['LapNumber', 'LapStartTime']]
# Convert timedelta LapStartTime to actual Datetime
session_start_time = session.t0_date # Official session start
leader_laps_info['LapStartTimestamp'] = session_start_time + leader_laps_info['LapStartTime']

for driver, data in driver_data.items():
    d_pos = data.set_index('Date')
    
    # Interpolate X and Y
    d_res = d_pos[['X', 'Y']].reindex(common_index).interpolate(method='linear').ffill().bfill()
    d_res['Driver'] = driver
    
    # If this is the leader, we add the Lap Number column to the synchronized data
    if driver == race_leader:
        # Create a blank column
        d_res['CurrentLap'] = 1
        # For each lap in the schedule, update the rows that happen AFTER that start time
        for _, row in leader_laps_info.iterrows():
            lap_num = row['LapNumber']
            start_time = row['LapStartTimestamp']
            # Set all rows after this time to this lap number
            d_res.loc[d_res.index >= start_time, 'CurrentLap'] = lap_num
            
    synced_data.append(d_res)

df_final = pd.concat(synced_data)

# --- 6. VISUALIZATION ---
try:
    circuit = session.laps.pick_fastest().get_pos_data()
except:
    circuit = df_final[df_final['Driver'] == race_leader]

fig, ax = plt.subplots(figsize=(14, 9), facecolor='black')
ax.set_facecolor('black')
ax.axis('equal')
ax.axis('off')

# Track Map
ax.plot(circuit['X'], circuit['Y'], color='#222222', linewidth=14, alpha=0.8, zorder=1)
ax.plot(circuit['X'], circuit['Y'], color='#444444', linewidth=1, linestyle='--', alpha=0.5, zorder=2)
ax.set_title(f"{GP} {SEASON} - Race Replay", color='white', fontsize=16)

dots = {}
labels = {}
legend_handles = []

for driver in drivers_list:
    if driver in driver_data:
        c = get_driver_color(driver, session.results)
        dot, = ax.plot([], [], 'o', color=c, markersize=8, markeredgecolor='black', label=driver, zorder=5)
        dots[driver] = dot
        txt = ax.text(0, 0, driver, color='white', fontsize=7, fontweight='bold', zorder=6)
        labels[driver] = txt
        legend_handles.append(plt.Line2D([0], [0], marker='o', color='w', markerfacecolor=c, label=driver, markersize=8))

# Static Legend
ax.legend(handles=legend_handles, loc='upper right', facecolor='black', edgecolor='#333333', labelcolor='white', ncol=2, fontsize=8)

# Leaderboard (Static)
leaderboard_box = ax.text(0.02, 0.95, "FINISHING ORDER\n---------------", transform=ax.transAxes, 
                          color='white', fontsize=10, verticalalignment='top', family='monospace',
                          bbox=dict(facecolor='black', alpha=0.6, edgecolor='white', boxstyle='round,pad=0.5'))

lb_text = "FINISHING ORDER\n---------------\n"
for i, name in enumerate(drivers_list[:12]):
    lb_text += f"{i+1:2}. {name}\n"
leaderboard_box.set_text(lb_text)

# LAP COUNTER
lap_box = ax.text(0.02, 0.05, "LAP 1", transform=ax.transAxes,
                  color='#FFFF00', fontsize=16, fontweight='bold', verticalalignment='bottom', family='sans-serif')

def on_scroll(event):
    if event.inaxes != ax: return
    x_min, x_max = ax.get_xlim()
    y_min, y_max = ax.get_ylim()
    scale = 0.8 if event.button == 'up' else 1.2
    ax.set_xlim(x_min * scale, x_max * scale)
    ax.set_ylim(y_min * scale, y_max * scale)
    fig.canvas.draw_idle()
fig.canvas.mpl_connect('scroll_event', on_scroll)

def update(current_time):
    # Slice data for this frame
    slice_data = df_final[df_final.index == current_time]
    
    # 1. Update Dots
    for driver in drivers_list:
        if driver in dots and driver in slice_data['Driver'].values:
            row = slice_data[slice_data['Driver'] == driver].iloc[0]
            x, y = row['X'], row['Y']
            dots[driver].set_data([x], [y])
            labels[driver].set_position((x + 100, y + 100))
    
    # 2. Update Lap Counter (The "Follow Leader" Fix)
    # We find the row belonging to the Race Leader
    if race_leader in slice_data['Driver'].values:
        leader_row = slice_data[slice_data['Driver'] == race_leader].iloc[0]
        # Read the 'CurrentLap' column we calculated earlier
        current_lap = int(leader_row['CurrentLap'])
        
        # Display
        laps_left = total_laps_race - current_lap
        lap_text = f"LAP {current_lap} / {total_laps_race}\nLAPS LEFT: {laps_left}"
        lap_box.set_text(lap_text)
        
    return list(dots.values()) + list(labels.values()) + [lap_box]  

print("Starting Replay...")
anim = FuncAnimation(fig, update, frames=common_index, interval=INTERVAL, blit=True)
plt.show()