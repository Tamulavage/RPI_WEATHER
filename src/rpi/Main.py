import sys
import logging
import math
import numbers
import requests
import warnings
from datetime import datetime

warnings.filterwarnings(
    "ignore",
    message=r"sipPyTypeDict\(\) is deprecated, the extension module should use sipPyTypeDictRef\(\) instead",
    category=DeprecationWarning,
)

from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget
)

import Constant
import Secrets as Secrets
from LocationDto import LocationDto
from WeatherDto import WeatherDto
from WeatherWidget import WeatherWidget

# Location could be loaded from a config class in the future.
def get_weather_url_hourly(location_code):
    return f"https://api.weather.gov/gridpoints/{location_code}/forecast/hourly"

def get_weather_url_forecast(location_code):
    return f"https://api.weather.gov/gridpoints/{location_code}/forecast"

HEADERS = Secrets.HEADERS
PICO_URL = f"http://{Secrets.PICO_IP}:80/data"
LOGGER = logging.getLogger(__name__)


def configure_logging():
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False

    while LOGGER.handlers:
        handler = LOGGER.handlers[0]
        LOGGER.removeHandler(handler)
        handler.close()

    file_logging_enabled = Constant.LOGGING_ON and Constant.FILE_LOGGING_ON
    LOGGER.disabled = not file_logging_enabled
    if file_logging_enabled:
        handler = logging.FileHandler(Constant.LOG_FILE_PATH)
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        LOGGER.addHandler(handler)

class WeatherUI(QWidget):
    def __init__(self):
        super().__init__()
        configure_logging()
        self.main_period = "1"
        self.current_location: LocationDto = Secrets.location[0]
        self.period_dtos = [WeatherDto(str(index)) for index in range(1, 8)]
        self.period_widgets = []
        
        self.init_Weather_UI()
        
        # Refresh timer: 30 min (1800000)
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1800000)

        self.time_frame=Constant.DAILY
                                 
        self.refresh()
        self.showFullScreen()
        
    def init_Weather_UI(self):
        
        quit_button = QPushButton('Quit', self)
        quit_button.clicked.connect(QApplication.instance().quit)
        quit_button.setMaximumWidth(80) 
        quit_button.setMaximumHeight(40)
        
        self.btn_toggle_size = QPushButton('Min', self)
        self.btn_toggle_size.setCheckable(True)
        self.btn_toggle_size.clicked.connect(self.on_btn_toggle_size)
        self.btn_toggle_size.setMaximumWidth(80) 
        self.btn_toggle_size.setMaximumHeight(40)
        
        self.location_combo = QComboBox(self)
        for location_dto in Secrets.location:
            self.location_combo.addItem(location_dto.display_text, location_dto)
        self.location_combo.setCurrentIndex(0)
        self.location_combo.currentIndexChanged.connect(self.on_location_changed)
        self.location_combo.setMaximumHeight(40)
        self.location_combo.setFont(Constant.NORMAL_FONT)

        self.btn_time_frame = QPushButton(Constant.HOURLY, self)
        self.btn_time_frame.setCheckable(True)
        self.btn_time_frame.clicked.connect(self.on_btn_time_frame)
        self.btn_time_frame.setMaximumHeight(400)
        self.btn_time_frame.setFont(Constant.NORMAL_FONT)
        self.btn_time_frame.setStyleSheet("text-align: left;") 

        self.current_desc = QPushButton("Current :", self)
        self.current_desc.clicked.connect(self.on_current_desc_clicked)
        self.current_desc.setFont(Constant.LARGE_FONT)
        
        self.current_temp_label = QLabel("--°F")
        self.current_temp_label.setFont(Constant.XL_FONT_BOLD)
        
        self.main_period_desc = QLabel("Time Frame :")
        self.main_period_desc.setFont(Constant.LARGE_FONT)
        
        self.main_forecast_label = QLabel("----")
        self.main_forecast_label.setFont(Constant.LARGE_FONT)
        self.main_forecast_label.setWordWrap(True)
        self.main_forecast_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        
        self.main_temp_label = QLabel("--°F")
        self.main_temp_label.setFont(Constant.XL_FONT_BOLD)        
        self.main_high_low_label = QLabel("--°F")
        self.main_high_low_label.setFont(Constant.NORMAL_FONT_BOLD)
        self.main_high_low_label.hide() # only show for daily forecast with high/low data

        self.indoor_label_desc = QLabel("Indoors :")
        self.indoor_label_desc.setFont(Constant.LARGE_FONT)
        self.indoor_temp = QLabel("Connecting...")
        self.indoor_temp.setFont(Constant.XL_FONT_BOLD)
        self.indoor_temp.setStyleSheet(Constant.LIGHT_BLUE)
        self.indoor_humidity = QLabel("...")
        self.indoor_humidity.setFont(Constant.NORMAL_FONT)
        self.indoor_humidity.setStyleSheet(Constant.LIGHT_BLUE)
        self.indoor_air_qlty = QLabel("...")
        self.indoor_air_qlty.setFont(Constant.NORMAL_FONT)
        self.indoor_air_qlty.setStyleSheet(Constant.LIGHT_BLUE)
        
        lower_box = QHBoxLayout()

        self.period_widgets = []
        for period_dto in self.period_dtos[1:]:
            period_widget = WeatherWidget()
            period_widget.clickedValue.connect(self.period_clicked)
            period_widget.update_dataset(period_dto)
            self.period_widgets.append(period_widget)
            lower_box.addLayout(period_widget.get_layout())
        
        self.icon_label = QLabel()
    
        vbox = QVBoxLayout()
        upper_box= QHBoxLayout()
        vbox_top_left = QVBoxLayout()
        vbox_top_right = QVBoxLayout()

        vbox_top_left.addWidget(self.location_combo, alignment=Qt.AlignTop | Qt.AlignLeft)
        vbox_top_left.addWidget(self.btn_time_frame, alignment=Qt.AlignTop | Qt.AlignLeft)
        vbox_top_right.addWidget(quit_button, alignment=Qt.AlignTop | Qt.AlignRight)
        vbox_top_right.addWidget(self.btn_toggle_size, alignment=Qt.AlignTop | Qt.AlignRight)
        upper_box.addLayout(vbox_top_left)
        upper_box.addLayout(vbox_top_right)
        vbox.addLayout(upper_box)
        
        inner_middle_layout = QHBoxLayout()

        inner_current_layout = QVBoxLayout()
        inner_current_layout.addWidget(self.current_desc, alignment=Qt.AlignCenter)
        inner_current_layout.addWidget(self.current_temp_label, alignment=Qt.AlignCenter)

        inner_main_layout = QVBoxLayout()
        inner_main_layout.addWidget(self.main_period_desc, alignment=Qt.AlignCenter)
        inner_main_layout.addWidget(self.icon_label, alignment=Qt.AlignCenter)
        inner_main_layout.addWidget(self.main_temp_label, alignment=Qt.AlignCenter)
        inner_main_layout.addWidget(self.main_high_low_label, alignment=Qt.AlignCenter)

        inner_middle_layout.addLayout(inner_current_layout)
        inner_middle_layout.addLayout(inner_main_layout)
             
        if(Constant.LOCAL_SENSOR_ON):
            inner_local_sensor_layout = QVBoxLayout()
            inner_local_sensor_layout.addWidget(self.indoor_label_desc)
            inner_local_sensor_layout.addWidget(self.indoor_temp)
            inner_local_sensor_layout.addWidget(self.indoor_humidity)
            inner_local_sensor_layout.addWidget(self.indoor_air_qlty)
            inner_middle_layout.addLayout(inner_local_sensor_layout)

        vbox.addLayout(inner_middle_layout)

        vbox.addWidget(self.main_forecast_label)
        
        forecast_bar = QWidget()
        forecast_bar.setAutoFillBackground(True)
        forecast_bar.setStyleSheet("background-color: #221252;")
        forecast_bar.setMinimumHeight(3)
        vbox.addWidget(forecast_bar)

        vbox.addLayout(lower_box)
        self.setLayout(vbox)

        self.setWindowTitle('Weather')
        self.setStyleSheet("background-color: #121212; color: white;")
                
    def on_btn_toggle_size(self, full_screen):
        self.toggle_full_screen(full_screen)

    def toggle_full_screen(self, full_screen):
        if full_screen:
            self.showNormal()
            self.btn_toggle_size.setText('Max')
        else:
            self.showFullScreen()
            self.btn_toggle_size.setText('Min')
        self.refresh()

    def on_location_changed(self, selection):
        self.main_period_desc.setText("Main :")
        self.current_location = self.location_combo.itemData(selection)
        self.main_period = "1"
        self.refresh()

    def on_current_desc_clicked(self):
        self.refresh()

    def on_btn_time_frame(self):
        self.toggle_time_frame()

    def toggle_time_frame(self):
        if self.time_frame == Constant.HOURLY:
            self.main_period = "1"
            self.btn_time_frame.setText(Constant.HOURLY)
            self.time_frame = Constant.DAILY
        elif self.time_frame == Constant.DAILY:
            self.main_period = "1"
            self.btn_time_frame.setText(Constant.DAILY)
            self.time_frame = Constant.HOURLY
        self.refresh()        
            
    def refresh(self):
        try:
            self.update_current_conditions()
            self.update_forecast_periods()
            if Constant.LOCAL_SENSOR_ON:
                self.update_local_sensor_data()
        except Exception as e:
            if Constant.LOGGING_ON:
                if Constant.FILE_LOGGING_ON:
                    LOGGER.exception("Refresh error: %s", e)
                else:
                    print(f"Refresh error: {e}")
            self.main_period_desc.setText("Error fetching data")
            
    def update_current_conditions(self):
        response_hourly = requests.get(get_weather_url_hourly(self.current_location.location_grid), headers=HEADERS, timeout=Constant.REQUEST_TIMEOUT_SECONDS)
        response_daily = requests.get(get_weather_url_forecast(self.current_location.location_grid), headers=HEADERS, timeout=Constant.REQUEST_TIMEOUT_SECONDS)
        if response_hourly.status_code != 200 or response_daily.status_code != 200:
            if Constant.LOGGING_ON:    
                if Constant.FILE_LOGGING_ON:
                    LOGGER.error(
                        "Weather request failed: hourly status=%s, daily status=%s",
                        response_hourly.status_code,
                        response_daily.status_code,
                    )
                else:
                    print(f"Weather request failed: hourly status={response_hourly.status_code}, daily status={response_daily.status_code}")
            return
        if Constant.LOGGING_ON:
            if Constant.FILE_LOGGING_ON:
                LOGGER.info(
                    "Weather request success: hourly status=%s, daily status=%s",
                    response_hourly.status_code,
                    response_daily.status_code,
                )
            else:
                print(f"Weather request success: hourly status={response_hourly.status_code}, daily status={response_daily.status_code}")

        forecast_json = response_hourly.json()
        forecast_daily_json = response_daily.json()
        temp = self.parse_response_single_field(forecast_json)
        self.current_temp_label.setText(f"{temp} °F")
        if str(self.main_period) == "1":
            self.main_forecast_label.setText(self.parse_response_single_field(forecast_daily_json, item_value="detailedForecast"))
            # TODO: add current current_icon_label
            icon = self.parse_response_single_field(forecast_json, item_value="icon")
            self.update_icon(icon)

    def update_forecast_periods(self):
        response = self._fetch_forecast()
        if not response:
            return
        
        forecast_json = response.json()
        
        if self.time_frame == Constant.DAILY:
            self._update_daily_high_low(forecast_json)
        else:
            self._update_standard_forecast(forecast_json)
        
        self.update_main(self.period_dtos[0])
    
    def _fetch_forecast(self):
        """Fetch forecast data from appropriate URL."""
        forecast_url = get_weather_url_forecast(self.current_location.location_grid) if self.time_frame == Constant.DAILY else get_weather_url_hourly(self.current_location.location_grid)
        response = requests.get(forecast_url, headers=HEADERS, timeout=Constant.REQUEST_TIMEOUT_SECONDS)
        if response.status_code != 200:
            if Constant.LOGGING_ON:       
                if Constant.FILE_LOGGING_ON:
                    LOGGER.error("Forecast request failed with status=%s", response.status_code)
                else:
                    print(f"Forecast request failed with status={response.status_code}")
            return None
        if str(self.main_period) != "1":
            return None
        return response
    
    def _update_daily_high_low(self, forecast_json):
        """Update periods with daily high/low from hourly data."""
        daily_data = self.parse_hourly_for_daily_high_low(forecast_json)
        sorted_dates = sorted(daily_data.keys())
        for index, period_dto in enumerate(self.period_dtos):
            if index < len(sorted_dates):
                date_key = sorted_dates[index]
                data = daily_data[date_key]
                day_name = data["name"] if data["name"] else ""
                period_dto.update(
                    day=day_name,
                    temp_high=str(data["high"]),
                    temp_low=str(data["low"]),
                    temp=str(data["temp"]),
                    short=data["shortForecast"],
                    icon=data["icon"],
                    start_time=data["startTime"]
                )
                if "detailedForecast" in data:
                    period_dto.long_forecast = data["detailedForecast"]
                self.period_dtos[index] = period_dto
                if index > 0:
                    self.period_widgets[index - 1].update_dataset(period_dto)
    
    def _update_standard_forecast(self, forecast_json):
        """Update periods with standard forecast data."""
        for index, period_dto in enumerate(self.period_dtos, start=1):
            updated_dto = self.update_dto(period_dto, index, forecast_json)
            self.period_dtos[index - 1] = updated_dto
            if index > 1:
                self.period_widgets[index - 2].update_dataset(updated_dto)

    def update_local_sensor_data(self):
        try:
            local_temp_response = requests.get(PICO_URL, timeout=Constant.REQUEST_TIMEOUT_SECONDS)
            local_temp_response.raise_for_status()
            local_temp_json = local_temp_response.json()
            temperature, humidity, gas_readings = self._parse_local_sensor_payload(local_temp_json)
        except (requests.RequestException, ValueError, TypeError) as exc:
            if Constant.LOGGING_ON:             
                if Constant.FILE_LOGGING_ON:
                    LOGGER.exception("Local sensor update error: %s", exc)
                else:
                    print(f"Local sensor update error: {exc}")
            self.indoor_label_desc.setText("Sensor unavailable:")
            self.indoor_temp.setText("--°F")
            self.indoor_humidity.setText("Humidity: -- %")
            self.indoor_air_qlty.setText("Gas data unavailable")
            self.indoor_air_qlty.setStyleSheet(Constant.LIGHT_BLUE)
            return

        self.indoor_label_desc.setText("Indoors :")
        self.indoor_temp.setText(f"{temperature:g} °F" if temperature is not None else "--°F")
        self.indoor_humidity.setText(
            f"Humidity: {humidity:g} %" if humidity is not None else "Humidity: -- %"
        )
        if not gas_readings:
            self.indoor_air_qlty.setText("Gas data unavailable")
            self.indoor_air_qlty.setStyleSheet(Constant.LIGHT_BLUE)
        else:
            self.determine_air_quality(gas_readings)

    def _parse_local_sensor_payload(self, payload):
        if not isinstance(payload, dict):
            raise ValueError("Local sensor response must be a JSON object")

        temperature = self._sensor_number(payload.get("Temp"))
        temperature_unit = payload.get("TempUnit", payload.get("temperature_unit", "F"))
        if not isinstance(temperature_unit, str):
            temperature = None
        elif temperature is not None:
            unit = temperature_unit.strip().upper().replace("°", "")
            if unit in ("C", "CELSIUS"):
                temperature = temperature * 9 / 5 + 32
            elif unit not in ("F", "FAHRENHEIT"):
                temperature = None

        humidity = self._sensor_number(payload.get("Humidity"))
        if humidity is not None and not 0 <= humidity <= 100:
            humidity = None
        gas_fields = (
            "co2_ppm",
            "alcohol_ppm",
            "ammonia_ppm",
            "smoke_ppm",
            "co_ppm",
        )
        gas_readings = {}
        for field in gas_fields:
            value = self._sensor_number(payload.get(field))
            if value is not None and value >= 0:
                gas_readings[field] = value
        return temperature, humidity, gas_readings

    @staticmethod
    def _sensor_number(value):
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            return None
        try:
            numeric_value = float(value)
        except OverflowError:
            return None
        return numeric_value if math.isfinite(numeric_value) else None

    def determine_air_qty(self, ppm, gas, normal,  high):
        if ppm > high:
            self.indoor_air_qlty.setText(gas + " ELEVATED")         
            self.indoor_air_qlty.setStyleSheet(Constant.VIVID_RED)
        elif ppm > normal:
            self.indoor_air_qlty.setText(gas + " HIGH")
            self.indoor_air_qlty.setStyleSheet(Constant.YELLOW)
        else:
            self.indoor_air_qlty.setText(gas + " Normal")
            self.indoor_air_qlty.setStyleSheet(Constant.LIGHT_BLUE)

    def determine_air_quality(self, gas_readings):
        thresholds = {
            "co2_ppm": ("CO2", Constant.CO2_NORMAL_MAX_PPM, Constant.CO2_HIGH_MAX_PPM),
            "alcohol_ppm": (
                "Alcohol",
                Constant.ALCOHOL_NORMAL_MAX_PPM,
                Constant.ALCOHOL_HIGH_MAX_PPM,
            ),
            "ammonia_ppm": (
                "Ammonia",
                Constant.AMMONIA_NORMAL_MAX_PPM,
                Constant.AMMONIA_HIGH_MAX_PPM,
            ),
            "smoke_ppm": (
                "Smoke",
                Constant.SMOKE_NORMAL_MAX_PPM,
                Constant.SMOKE_HIGH_MAX_PPM,
            ),
            "co_ppm": ("CO", Constant.CO_NORMAL_MAX_PPM, Constant.CO_HIGH_MAX_PPM),
        }

        elevated = []
        high = []
        for field, ppm in gas_readings.items():
            if field not in thresholds:
                continue
            name, normal, elevated_threshold = thresholds[field]
            if ppm > elevated_threshold:
                elevated.append(name)
            elif ppm > normal:
                high.append(name)

        if elevated:
            labels = [f"{name} ELEVATED" for name in elevated]
            labels.extend(f"{name} HIGH" for name in high)
            self.indoor_air_qlty.setText(", ".join(labels))
            self.indoor_air_qlty.setStyleSheet(Constant.VIVID_RED)
        elif high:
            self.indoor_air_qlty.setText(
                ", ".join(f"{name} HIGH" for name in high)
            )
            self.indoor_air_qlty.setStyleSheet(Constant.YELLOW)
        else:
            self.indoor_air_qlty.setText("Air Quality Normal")
            self.indoor_air_qlty.setStyleSheet(Constant.LIGHT_BLUE)
            
    def update_dto(self, period_dto, period, forecast_json):
            temp, name, short, long, icon , start_time = self.parse_response_multi_field(forecast_json, period)
            period_dto.update(day=name, temp=temp, short=short, long=long, icon=icon, start_time=start_time)
            return period_dto
            
    def parse_response_single_field(self, response, period=1, item_value="temperature"):
        periods = response.get("properties", {}).get("periods", [])
        matched_period = next((item for item in periods if item.get("number") == period), {})
        return str(matched_period.get(item_value, ""))

    def parse_response_multi_field(
        self,
        response,
        period=1,
        item_1="temperature",
        item_2="name",
        item_3="shortForecast",
        item_4="detailedForecast",
        item_5="icon",
        item_6="startTime",
    ):
        periods = response.get("properties", {}).get("periods", [])
        matched_period = next((item for item in periods if item.get("number") == period), {})
        return (
            str(matched_period.get(item_1, "")),
            str(matched_period.get(item_2, "")),
            str(matched_period.get(item_3, "")),
            str(matched_period.get(item_4, "")),
            str(matched_period.get(item_5, "")),
            str(matched_period.get(item_6, "")),
        )

    def parse_hourly_for_daily_high_low(self, response):
        """Parse hourly forecast to extract daily high/low temperatures."""
        periods = response.get("properties", {}).get("periods", [])
        return self._extract_daily_temps(periods)
    
    def _extract_daily_temps(self, periods):
        """Extract daily high/low from hourly periods."""
        daily_data = {}
        for period in periods:
            date_key, temp_val, detail_forecast = self._get_date_and_temp(period)
            if not date_key or temp_val is None:
                continue
            self._update_daily_data(daily_data, date_key, temp_val, period, detail_forecast)
        return daily_data
    
    def _get_date_and_temp(self, period):
        """Extract date key and temperature value from period."""
        start_time = period.get("startTime", "")
        temp = period.get("temperature", "")
        
        detail_forecast = period.get("detailedForecast", "")
        
        try:
            dt = datetime.fromisoformat(start_time.replace("Z", "+00:00")) 
            date_key = dt.strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            return None, None, None
        
        try:
            temp_val = int(temp)
        except (ValueError, TypeError):
            return None, None, None
        
        return date_key, temp_val, detail_forecast
    
    def _update_daily_data(self, daily_data, date_key, temp_val, period, detail_forecast):
        """Update daily data with high/low values."""
        if date_key not in daily_data:
            daily_data[date_key] = {
                "high": temp_val, # same value for high and low
                "low": temp_val,# same value for high and low
                "temp": temp_val,
                "name": period.get("name", ""),
                "icon": period.get("icon", ""),
                "shortForecast": period.get("shortForecast", ""),
                "detailedForecast": detail_forecast,
                "startTime": period.get("startTime", "")
            }
        else:
            if temp_val > daily_data[date_key]["high"]:
                daily_data[date_key]["high"] = temp_val
            if temp_val < daily_data[date_key]["low"]:
                daily_data[date_key]["low"] = temp_val

    def update_icon(self, url):
        try:
            img_data = requests.get(url, timeout=Constant.REQUEST_TIMEOUT_SECONDS).content
        except requests.RequestException as exc:
            if Constant.LOGGING_ON:         
                if Constant.FILE_LOGGING_ON:
                    LOGGER.exception("Icon update error: %s", exc)
                else:
                    print(f"Icon update error: {exc}")
            return

        img = QImage()
        if img.loadFromData(img_data):
            self.icon_label.setPixmap(QPixmap.fromImage(img))
        
    def period_clicked(self, period):
        self.update_main(self.identify_dto(period))
        
    def update_main(self, dto):
        self.main_period=dto.period
        # Main is already set for period 1 for icon and temp, do not overwrite it
        if(dto.period != str("1")): 
            self.main_temp_label.setText(dto.temp)
            self.main_temp_label.show()
            self.main_high_low_label.hide()
            self.update_icon(dto.icon)
        
        if(self.time_frame==Constant.DAILY): 
            self.main_period_desc.setText(dto.full_day+":")
            self.main_forecast_label.setText(dto.long_forecast)
            if dto.temp_high and dto.temp_low:
                
                self.main_temp_label.hide()
                self.main_high_low_label.setText(f"H: {dto.temp_high}/L: {dto.temp_low}")
                self.main_high_low_label.show()
        else:
            self.main_period_desc.setText(dto.start_time+":")
            self.main_forecast_label.setText(dto.short_forecast)
            self.main_temp_label.setText(dto.temp)
            self.main_temp_label.show()
            self.main_high_low_label.hide()
        self.set_font_size(self.main_forecast_label,len(str(self.main_forecast_label.text())) )

    def set_font_size(self, obj, size):
        if(size>200):
            obj.setFont(Constant.SMALL_FONT)
        elif(size>100):
            obj.setFont(Constant.NORMAL_FONT)
        else:
            obj.setFont(Constant.LARGE_FONT)
        
        
    def identify_dto(self, period):
        for period_dto in self.period_dtos:
            if period_dto.period == period:
                return period_dto
        return self.period_dtos[0]

def main():
    app = QApplication(sys.argv)
    app.main_window = WeatherUI()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()