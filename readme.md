<img width="1919" height="1079" alt="Screenshot 2026-01-21 151641" src="https://github.com/user-attachments/assets/752ec17a-bccf-41b3-af1d-302ad44e531c" />

# F1 Race Replay Visualization 

A Python tool that visualizes Formula 1 races using official telemetry data. It generates a "live" replay map with a working lap counter, driver positions, and a finishing order leaderboard.

## Features
* **Live Map:** visualizes driver positions on a track map.
* **Lap Counter:** Automatically tracks the current lap and laps remaining.
* **Auto-Sync:** Synchronizes 20 drivers to a single race clock.
* **Stable Mode:** Uses a hybrid fallback system to prevent crashes on races with bad sensor data (e.g., Las Vegas).

## Prerequisites
* Python 3.10 or newer

## Installation

1.  **Clone the repository** (or download files):
    ```bash
    git clone <your-repo-url>
    cd f1-tracker
    ```

2.  **Create a Virtual Environment:**
    * **Windows:**
        ```bash
        python -m venv .venv
        .venv\Scripts\activate
        ```
    * **Mac/Linux:**
        ```bash
        python3 -m venv .venv
        source .venv/bin/activate
        ```

3.  **Install Dependencies:**
    ```bash
    pip install fastf1 pandas matplotlib scipy python-dotenv
    ```

## Configuration

Create a file named `.env` in the root folder and add your race settings:

```env
# .env file
CACHE_DIR=cache_data

# Race Selection (Example: Las Vegas 2023)
SEASON=2023
GRAND_PRIX=Las Vegas
SESSION_TYPE=R

# Playback Settings
START_LAP=1
END_LAP=0               # Set to 0 to play until the end
ANIMATION_SPEED=50      # Lower = Faster (20=Fast, 50=Normal)
