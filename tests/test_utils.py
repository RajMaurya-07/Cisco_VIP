import pytest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.utils import render_status_badge, render_metric_card

def test_render_status_badge():
    badge_error = render_status_badge("ERROR_DETECTED")
    assert "badge-error" in badge_error
    badge_pass = render_status_badge("PASS")
    assert "badge-pass" in badge_pass

def test_render_metric_card():
    # Ensure call with Any value doesn't raise NameError
    render_metric_card("Test Label", 100, "+5%")
    render_metric_card("Test Label 2", "Text Value")
