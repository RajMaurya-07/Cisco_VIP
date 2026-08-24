import pytest
import os
import sys
import pandas as pd

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.dataset import load_cases, get_case, validate_dataset, DatasetValidationError

def test_load_cases():
    df = load_cases()
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert len(df) >= 30

def test_validate_dataset_columns():
    df = load_cases()
    assert validate_dataset(df) is True

def test_unique_case_ids():
    df = load_cases()
    assert df["case_id"].is_unique

def test_get_case_existing():
    case = get_case("NET-001")
    assert case is not None
    assert case["case_id"] == "NET-001"
    assert "symptom" in case
    assert "expected_fault" in case

def test_get_case_nonexisting():
    case = get_case("NET-999")
    assert case is None
