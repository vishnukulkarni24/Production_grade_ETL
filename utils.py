"""
Utils Module
Contains decorators, custom exceptions, encoding detection, file helpers.
"""
import time 
import logging 
import chardet
from typing import Generator

class DataSourceError(Exception):
    pass

class ValidationError(Exception):
    pass

class TransformationError(Exception):
    pass

class LoadError(Exception):
    pass

def timing_decorator(func):
    """Measures execution time."""
    def wrapper(*args, **kwargs) -> any:
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        duration = round(end - start, 3)

        logging.info(f"{func.__name__} executed in {duration} seconds")
        return result
    return wrapper


# File Encoding Detector

def detect_encoding(file_path: str) -> str:
    try:
        with open(file_path, "rb") as f:
            raw_data = f.read(50000)
            result = chardet.detect(raw_data)
            return result.get("encoding", "utf-8")
        
    except Exception as e:
        raise DataSourceError(f"Encoding Detection failed: {e}") from e
    


# Generator for Large Files


def stream_large_file(file_path: str) -> Generator[str, None, None]:
    """
    Generator to read huge files line-by-line without loading into memory.
    """

    try:
        with open(file_path, "r", encoding=detect_encoding(file_path)) as f:
            for line in f:
                yield line.rstrip("\n")

    except Exception as e:
        raise DataSourceError(f"Streaming failed: {e}") from e



# Logger Setup (Used by all modules)

def setup_logger(log_file: str = "pyflow.log"):
    """
    Configures rotating logger for the entire ETL framework.
    """

    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    logging.info("Logger initialized")