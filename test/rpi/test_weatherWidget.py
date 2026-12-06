import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt5.QtWidgets import QApplication

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..\\..", "src\\rpi"))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from WeatherDto import WeatherDto
from WeatherWidget import WeatherWidget


@pytest.fixture(scope="module")
def qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    yield app


def test_weather_widget_updates_hourly_dataset(qt_app):
    dto = WeatherDto(period="2")
    dto.update(
        day="Tuesday",
        temp="72",
        short="Cloudy",
        start_time="2026-05-29T09:05:00",
    )
    widget = WeatherWidget()

    widget.update_dataset(dto)

    assert widget.dataset is dto
    assert widget.period == "2"
    assert widget.out_desc.text() == "Tues"
    assert widget.out_temp.text() == "72 °F"
    assert widget.out_forecast.text() == "Cloudy"


def test_weather_widget_emits_its_period(qt_app):
    dto = WeatherDto(period="3")
    widget = WeatherWidget()
    widget.update_dataset(dto)
    received = []
    widget.clickedValue.connect(received.append)

    widget.on_click()

    assert received == ["3"]
