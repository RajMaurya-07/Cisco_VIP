import os
import pandas as pd
from typing import List, Dict, Any, Optional

REQUIRED_COLUMNS = [
    "case_id",
    "symptom",
    "topology_note",
    "show_outputs",
    "expected_fault",
    "osi_layer",
    "concept_tag",
    "severity"
]

DEFAULT_DATASET_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "cases.csv")

class DatasetValidationError(Exception):
    """Custom exception raised when the dataset schema is invalid."""
    pass

def load_cases(csv_path: str = DEFAULT_DATASET_PATH) -> pd.DataFrame:
    """
    Loads cases from CSV file into a pandas DataFrame and performs schema validation.
    """
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Dataset CSV not found at path: {csv_path}")

    try:
        df = pd.read_csv(csv_path)
    except Exception as e:
        raise DatasetValidationError(f"Failed to parse CSV file: {str(e)}")

    validate_dataset(df)
    
    # Fill any null values safely
    df = df.fillna("")
    
    # Strip whitespace from text fields
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].astype(str).str.strip()

    return df

def validate_dataset(df: pd.DataFrame) -> bool:
    """
    Validates that required columns exist in the DataFrame and data is non-empty.
    """
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise DatasetValidationError(f"Dataset is missing required column(s): {', '.join(missing_cols)}")
    
    if df.empty:
        raise DatasetValidationError("Dataset CSV file is empty.")
    
    # Validate unique case_ids
    duplicate_ids = df[df.duplicated(subset=["case_id"])]["case_id"].tolist()
    if duplicate_ids:
        raise DatasetValidationError(f"Duplicate case_id(s) detected in dataset: {', '.join(duplicate_ids)}")

    return True

def get_all_cases(csv_path: str = DEFAULT_DATASET_PATH) -> List[Dict[str, Any]]:
    """
    Returns all cases as a list of dictionaries.
    """
    df = load_cases(csv_path)
    return df.to_dict(orient="records")

def get_case(case_id: str, csv_path: str = DEFAULT_DATASET_PATH) -> Optional[Dict[str, Any]]:
    """
    Retrieves a single case dictionary by case_id.
    """
    df = load_cases(csv_path)
    matched = df[df["case_id"] == case_id]
    if matched.empty:
        return None
    return matched.iloc[0].to_dict()

def get_filtered_cases(
    concept_filter: Optional[str] = None,
    severity_filter: Optional[str] = None,
    osi_filter: Optional[str] = None,
    csv_path: str = DEFAULT_DATASET_PATH
) -> pd.DataFrame:
    """
    Returns cases filtered by concept_tag, severity, or osi_layer.
    """
    df = load_cases(csv_path)
    if concept_filter and concept_filter != "All":
        df = df[df["concept_tag"] == concept_filter]
    if severity_filter and severity_filter != "All":
        df = df[df["severity"] == severity_filter]
    if osi_filter and osi_filter != "All":
        df = df[df["osi_layer"] == osi_filter]
    return df
