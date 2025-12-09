"""
Transformers Module
Handles cleaning, validation, missing values, feature engineering, outliers,
merging, and preparing data before loading.
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
from .utils import TransformationError, timing_decorator


class DataTransformer:
    """Performs all transformations on extracted data."""

    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}


    # Missing Value Handling


    @timing_decorator
    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Fills missing values according to rules:
        - Numeric: median
        - Categorical: 'Unknown'
        - Datetime: forward fill
        """

        try:
            for col in df.columns:
                if pd.api.types.is_numeric_dtype(df[col]):
                    df[col].fillna(df[col].median(), inplace=True)

                elif pd.api.types.is_datetime64_any_dtype(df[col]):
                    df[col].fillna(method="ffill", inplace=True)

                else:  # categorical / text
                    df[col].fillna("Unknown", inplace=True)

            return df

        except Exception as e:
            raise TransformationError(f"Missing value handling failed: {e}") from e


    # Outlier Handling (IQR)


    @timing_decorator
    def handle_outliers(self, df: pd.DataFrame, numeric_columns: List[str]) -> pd.DataFrame:
        """
        Removes outliers using IQR method for specified columns.
        """

        try:
            for col in numeric_columns:
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1

                lower = Q1 - 1.5 * IQR
                upper = Q3 + 1.5 * IQR

                df = df[(df[col] >= lower) & (df[col] <= upper)]

            return df

        except Exception as e:
            raise TransformationError(f"Outlier handling failed: {e}") from e

 
    # Datetime Parsing + Features
    

    @timing_decorator
    def parse_datetime(self, df: pd.DataFrame, col: str) -> pd.DataFrame:
        """
        Converts a column to datetime and extracts features.
        """

        try:
            df[col] = pd.to_datetime(df[col], errors="coerce")

            df["year"] = df[col].dt.year
            df["month"] = df[col].dt.month
            df["day"] = df[col].dt.day
            df["hour"] = df[col].dt.hour
            df["day_of_week"] = df[col].dt.dayofweek
            df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

            return df

        except Exception as e:
            raise TransformationError(f"Datetime parsing failed: {e}") from e


    # Merge DataFrames


    @timing_decorator
    def merge_data(self, dfs: List[pd.DataFrame], on: str, how: str = "inner") -> pd.DataFrame:
        """
        Merges multiple DataFrames on a key.
        """

        try:
            result = dfs[0]
            for df in dfs[1:]:
                result = result.merge(df, on=on, how=how)

            return result

        except Exception as e:
            raise TransformationError(f"Merge failed: {e}") from e


    # Deduplication
 

    @timing_decorator
    def drop_duplicates(self, df: pd.DataFrame, subset: List[str]) -> pd.DataFrame:
        """
        Drops duplicates using business keys.
        """

        try:
            return df.drop_duplicates(subset=subset)

        except Exception as e:
            raise TransformationError(f"Deduplication failed: {e}") from e

    # Query Filtering


    @timing_decorator
    def apply_query(self, df: pd.DataFrame, query: str) -> pd.DataFrame:
        """
        Filters dataframe using pandas .query() method.
        """

        try:
            return df.query(query)

        except Exception as e:
            raise TransformationError(f"Query filtering failed: {e}") from e


    # Export to formats

    @timing_decorator
    def export(self, df: pd.DataFrame, path: str, fmt: str):
        """
        Exports DataFrame to CSV/JSON/Parquet/Excel.
        """

        try:
            fmt = fmt.lower()

            if fmt == "csv":
                df.to_csv(path, index=False)

            elif fmt == "json":
                df.to_json(path, orient="records")

            elif fmt == "parquet":
                df.to_parquet(path, index=False)

            elif fmt == "excel":
                df.to_excel(path, index=False)

            else:
                raise TransformationError(f"Unsupported export format: {fmt}")

        except Exception as e:
            raise TransformationError(f"Export failed: {e}") from e

