"""
Validators Module
Handles schema validation, email/phone validation, date checks,
null checks, and data quality rules before loading.
"""

import re
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional

from .utils import ValidationError


class DataValidator:
    """Validates rows and DataFrames before loading."""

    # ====================================================
    # Email Format Check
    # ====================================================

    def validate_email(self, email: str) -> bool:
        """Validates email format using regex."""

        pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
        if not re.match(pattern, str(email)):
            raise ValidationError(f"Invalid email: {email}")

        return True

    # ====================================================
    # Phone Number Check
    # ====================================================

    def validate_phone(self, phone: str) -> bool:
        """
        Validates phone number.
        Allows +91-XXXXXXXXXX or 10-digit Indian numbers.
        """

        pattern = r"^(\+?\d{1,3}[- ]?)?\d{10}$"
        if not re.match(pattern, str(phone)):
            raise ValidationError(f"Invalid phone number: {phone}")

        return True

    # ====================================================
    # Null Value Requirements
    # ====================================================

    def check_required_columns(self, df: pd.DataFrame, required_cols: List[str]):
        """Ensure required columns are not missing or null."""

        missing = [col for col in required_cols if col not in df.columns]
        if missing:
            raise ValidationError(f"Missing required columns: {missing}")

        for col in required_cols:
            if df[col].isna().any():
                raise ValidationError(f"Null values found in required column: {col}")

    # ====================================================
    # Data Type Validation
    # ====================================================

    def validate_dtypes(self, df: pd.DataFrame, expected_types: Dict[str, str]):
        """Check that columns match expected data types."""

        for col, dtype in expected_types.items():
            if col not in df.columns:
                raise ValidationError(f"Column {col} missing for dtype validation")

            pandas_type = str(df[col].dtype)

            if dtype == "numeric":
                if not pd.api.types.is_numeric_dtype(df[col]):
                    raise ValidationError(f"Column {col} is not numeric")

            elif dtype == "string":
                if not pd.api.types.is_string_dtype(df[col]):
                    raise ValidationError(f"Column {col} is not string/text")

            elif dtype == "datetime":
                if not pd.api.types.is_datetime64_any_dtype(df[col]):
                    raise ValidationError(f"Column {col} is not datetime")

    # ====================================================
    # Date Range Check
    # ====================================================

    def validate_date_range(
        self,
        df: pd.DataFrame,
        col: str,
        start_date: Optional[str],
        end_date: Optional[str],
    ):
        """Ensures values are within a given date range."""

        if col not in df.columns:
            raise ValidationError(f"Column {col} missing for date validation")

        try:
            df[col] = pd.to_datetime(df[col], errors="coerce")
        except:
            raise ValidationError(f"Column {col} cannot be converted to datetime")

        if start_date:
            start = pd.to_datetime(start_date)
            if (df[col] < start).any():
                raise ValidationError(f"{col} has values before allowed start date {start_date}")

        if end_date:
            end = pd.to_datetime(end_date)
            if (df[col] > end).any():
                raise ValidationError(f"{col} has values after allowed end date {end_date}")

    # ====================================================
    # Row-Level Validation
    # ====================================================

    def validate_row(self, row: Dict, schema: Dict[str, str]):
        """
        Validates a single record.
        Schema format example:
        {
            "email": "email",
            "phone": "phone",
            "timestamp": "datetime"
        }
        """

        for field, rule in schema.items():
            value = row.get(field)

            if rule == "email":
                self.validate_email(value)

            elif rule == "phone":
                self.validate_phone(value)

            elif rule == "datetime":
                try:
                    pd.to_datetime(value)
                except:
                    raise ValidationError(f"Invalid datetime: {value}")

        return True
