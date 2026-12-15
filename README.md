# RPI Weather Dashboard

A Raspberry Pi weather dashboard built with PyQt5. It combines forecasts from the
[National Weather Service API](https://www.weather.gov/documentation/services-web-api)
with indoor temperature, humidity, and air-quality readings from a Raspberry Pi
Pico W.

The dashboard is intended for a 7-inch touchscreen and was tested on a Raspberry
Pi 3B+.

## Features

- Full-screen PyQt5 weather display
- Multiple NOAA/NWS locations
- Hourly and daily forecast modes
- Current temperature, forecast icon, and detailed forecast text
- High and low temperatures for daily forecasts
- Local sensor readings for:
  - Temperature
  - Humidity
  - CO2 estimate
- Automatic weather refresh every 30 minutes
- Manual refresh and location selection
- Full-screen/minimized display controls
- Optional file logging

## Project Structure

```text
weather/
├── README.md
├── agent.md
├── log.txt
├── src/
│   ├── pico_w/
│   │   ├── Main.py
│   │   ├── Wifi.py
│   │   ├── Temp.py
│   │   ├── Gas.py
│   │   └── Constant.py
│   └── rpi/
│       ├── Main.py
│       ├── WeatherWidget.py
│       ├── WeatherDto.py
│       ├── LocationDto.py
│       ├── Constant.py
│       └── Secrets.py
└── test/
    ├── pico_w/
    │   └── test_pico_data.py
    └── rpi/
        ├── test_weatherDTO.py
        ├── test_weatherUI.py
        └── __init__.py
```

## Requirements

### Raspberry Pi application

- Python 3.9 or newer
- PyQt5
- `requests`
- Internet access
- A Pico W running the sensor server (optional)

### Pico W sensor server

- Raspberry Pi Pico W
- MicroPython
- DHT11 temperature and humidity sensor
- MQ135 gas sensor
- Microdot
- Wi-Fi network access

The Pico W sensor pins are configured in [Main.py](src/pico_w/Main.py):

- DHT11: GPIO 16
- MQ135: ADC-capable GPIO 27

## Raspberry Pi Setup

Install the Python dependencies:


Create or update [Secrets.py](src/rpi/Secrets.py) in `src/rpi`:

```python
from LocationDto import LocationDto

SSID = "ADD LATER"
WIFI_PASSWORD = "your_wifi_password"
API_KEY = "your_api_key"
HEADERS = {"User-Agent":"RPI4",
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "Pragma": "no-cache"}
location = [
    LocationDto("Wilmington DE", "PHI/39,67"),
]
PICO_IP="111.222.1.101"
```

`location_grid` must be an NWS grid-point path in `office/X,Y` format. This is
also known as the gridpoint from the NWS forecast API, not a latitude/longitude
coordinate.

Start the dashboard from the repository root:

```bash
python src/rpi/Main.py
```

The app opens full screen automatically. Use **Min** to leave full-screen mode,
**Quit** to close the app, or select an hourly/daily forecast using the time-frame
button.

## Pico W Setup

1. Install MicroPython on the Pico W.
2. Copy `Main.py`, `Wifi.py`, `Temp.py`, `Gas.py`, and `Constant.py` to the Pico.
3. Create `Secrets.py` on the Pico with your Wi-Fi credentials:

```python
SSID = "YOUR_WIFI_SSID"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"
```

4. Install the Microdot package on the Pico.
5. Reset or start the board. It listens on port 80 and prints its assigned IP
   address when Wi-Fi logging is enabled.

Set `PICO_IP` in the Raspberry Pi [Secrets.py](src/rpi/Secrets.py) to this address.
The local sensor request uses `http://<PICO_IP>:80/data`.

> The Pico and Raspberry Pi must be able to reach each other over the same
> network.

## Pico W API

| Endpoint | Response |
| --- | --- |
| `/temp` | Temperature in Fahrenheit and relative humidity |
| `/data` | Temperature, humidity, and CO2, alcohol, ammonia, smoke, and CO estimates |
| `/gas` | CO2, alcohol, ammonia, smoke, and CO estimates |
| `/warm` | Whether the MQ135 warm-up period has completed |

Example response:

```json
{
  "Temp": 72.5,
  "Humidity": 45,
  "co2_ppm": 420.25,
  "alcohol_ppm": 12.5,
  "ammonia_ppm": 8.5,
  "smoke_ppm": 18.75,
  "co_ppm": 3.2
}
```

The MQ135 sensor reports estimated values from the constants and calibration
settings in [Constant.py](src/pico_w/Constant.py) and [Gas.py](src/pico_w/Gas.py).
The default warm-up period is 60 seconds.

The dashboard classifies the CO2 estimate as Normal at 1000 ppm or less,
High from 1001 to 2000 ppm, and Elevated above 2000 ppm. Smoke estimates are
not classified by fixed thresholds because MQ135 smoke readings require
sensor-specific calibration.

## Configuration

Desktop UI settings are in [Constant.py](src/rpi/Constant.py):

- Weather refresh timeout and forecast units
- Hourly/daily labels
- Font sizes
- UI colors
- `LOCAL_SENSOR_ON`
- Console and file logging
- `LOG_FILE_PATH`

Set `LOCAL_SENSOR_ON = False` to hide and disable the Pico W sensor panel.
Set `FILE_LOGGING_ON = True` to write refresh and sensor errors to `log.txt`,
or change `LOG_FILE_PATH` to another location.

## Testing

Run the test suite from the repository root:

```bash
python -m pytest
```

Run a specific component:

```bash
python -m pytest test/rpi/test_weatherUI.py
python -m pytest test/pico_w/test_pico_data.py
```

The Pico W tests use fake `machine` and `dht` modules so the MicroPython code can
be tested on a regular Python environment.

## Troubleshooting

- **Weather data does not load:** Verify the NWS grid location and internet
  connection. `HEADERS["User-Agent"]` should identify the application.
- **Pico sensor shows unavailable:** Confirm `PICO_IP`, port 80 access, and that
  the Pico server is running.
- **Wi-Fi connection fails:** Check `SSID` and `WIFI_PASSWORD` in the Pico
  `Secrets.py`.
- **MQ135 values are inaccurate:** Allow the sensor to warm up and calibrate
  `RZERO_CALIBRATED` for the local environment.
- **PyQt5 import or startup errors:** Verify that the selected Python
  interpreter has PyQt5 installed.
