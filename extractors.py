
"""
Extractors Module
Handles reading CSV, JSON, Parquet, Excel, ZIP, GZIP, etc.
"""

import pandas as pd
import json
from pathlib import Path
from typing import Generator, Optional
from utils import DataSourceError

class BaseExtractor:
    """Base class for all class"""

    def __init__(self, file_path: str, chunk_size: Optional[int]= None):
        self.file_path = Path(file_path)
        self.chunk_size = chunk_size

        if not self.file_path.exists():
            raise DataSourceError(f"File not found : {self.file_path}")
        
        def extract(self):
            """To be implemented by subclasses."""
            raise NotImplementedError("extract() must be implemented in child classes.")


class CSVExtractor(BaseExtractor):
    """Extracts data from CSV files."""
    def extract(self) -> Generator[pd.DataFrame, None, None]:
        try:
            if self.chunk_size:
                for chunk in pd.read_csv(self.file_path, chunksize = self.chunk_size):
                    yield chunk
            else:
                yield pd.read_csv(self.file_path)

        except Exception as e:
            raise DataSourceError(f"CSV extraction failed: {e}") from e

class JSONExtractor(BaseExtractor):
    """Extracts and flattens nested JSON."""
    def extract(self) -> pd.DataFrame:
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

                if isinstance(data, list):
                    return pd.json_normalize(data)
                
        except Exception as e:
            raise DataSourceError(f"JSON extraction is failed: {e}")


class ParquetExtractor(BaseExtractor):
    """Extracts data from Parquet files."""
    def extract(self) -> pd.DataFrame:
        try:
            return pd.read_parquet(self.file_path)
        
        except Exception as e:
            raise DataSourceError(f"Parquet file extraction fail: {e}")