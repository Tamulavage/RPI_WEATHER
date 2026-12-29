from typing import Final
from PyQt5.QtGui import  QFont

REQUEST_TIMEOUT_SECONDS: Final[int] = .5

HOURLY: Final[str] = "Hourly"
DAILY: Final[str] = "Daily"

SMALL_FONT = QFont('Arial',12)
NORMAL_FONT= QFont('Arial', 16)
NORMAL_FONT_BOLD= QFont('Arial', 16, QFont.Bold)
LARGE_FONT= QFont('Arial', 20, QFont.Bold)
XL_FONT_BOLD= QFont('Arial', 40, QFont.Bold)

LIGHT_BLUE= "color: #00e5ff;"
VIVID_RED= "color: #ff001a;"
YELLOW= "color: #FFFF00;"

LOCAL_SENSOR_ON = True

CO2_NORMAL_MAX_PPM: Final[float] = 1000.0
CO2_HIGH_MAX_PPM: Final[float] = 2000.0
ALCOHOL_NORMAL_MAX_PPM: Final[float] = 50.0
ALCOHOL_HIGH_MAX_PPM: Final[float] = 200.0
AMMONIA_NORMAL_MAX_PPM: Final[float] = 25.0
AMMONIA_HIGH_MAX_PPM: Final[float] = 50.0
SMOKE_NORMAL_MAX_PPM: Final[float] = 50.0
SMOKE_HIGH_MAX_PPM: Final[float] = 150.0
CO_NORMAL_MAX_PPM: Final[float] = 9.0
CO_HIGH_MAX_PPM: Final[float] = 35.0

LOGGING_ON = True
LOG_FILE_PATH = "log.txt"
FILE_LOGGING_ON = False