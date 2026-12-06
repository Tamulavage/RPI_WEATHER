import os
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..\\..", "src\\rpi"))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from LocationDto import LocationDto


def test_location_dto_stores_display_text_and_grid():
    location = LocationDto("Wilmington DE", "PHI/39,67")

    assert location.display_text == "Wilmington DE"
    assert location.location_grid == "PHI/39,67"
