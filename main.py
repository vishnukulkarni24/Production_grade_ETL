"""
Main Orchestrator for PyFlow ETL Framework
Coordinates: Extract → Transform → Validate → Load
"""


import logging
from pathlib import Path

from pyflow.extractors import CSVExtractor, JSONExtractor, ParquetExtractor
from pyflow.transformers import DataTransformer
from pyflow.validators import DataValidator
from pyflow.loaders import MySQLLoader, PostgresLoader
from pyflow.utils import (
    DataSourceError,
    ValidationError,
    TransformationError,
    LoadError,
    setup_logger,
)


# ============================
# Helper: Select Extractor
# ============================

def get_extractor(file_path, file_type, chunk_size):
    if file_type == "csv":
        return CSVExtractor(file_path, chunk_size)

    elif file_type == "json":
        return JSONExtractor(file_path)

    elif file_type == "parquet":
        return ParquetExtractor(file_path)

    else:
        raise DataSourceError(f"Unsupported file type: {file_type}")


# ============================
# Helper: Select Loader
# ============================

def get_loader(db_config):
    db_type = db_config.get("type")

    if db_type == "mysql":
        return MySQLLoader(db_config)

    elif db_type == "postgres":
        return PostgresLoader(db_config)

    else:
        raise LoadError(f"Unsupported loader type: {db_type}")


# ============================
# Main Pipeline
# ============================

def run_pipeline(config_path: str):

    # 1. Load Configuration
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    setup_logger("pyflow.log")
    logging.info("===== Starting PyFlow ETL Pipeline =====")

    try:
        # --------------------------------------------------
        # 2. Create Extractor
        # --------------------------------------------------
        extract_cfg = config["extract"]
        extractor = get_extractor(
            extract_cfg["file_path"],
            extract_cfg["file_type"].lower(),
            extract_cfg.get("chunk_size")
        )

        # --------------------------------------------------
        # 3. Initialize transformer + validator
        # --------------------------------------------------
        transformer = DataTransformer(config.get("transform"))
        validator = DataValidator()

        # --------------------------------------------------
        # 4. Create Loader
        # --------------------------------------------------
        loader_cfg = config["load"]
        loader = get_loader(loader_cfg)

        # --------------------------------------------------
        # 5. Extract → Transform → Validate → Load
        # --------------------------------------------------

        logging.info("Starting extraction...")

        # CSV may return chunks → loop through them
        for df in extractor.extract():

            logging.info(f"Processing chunk with {len(df)} rows")

            # ---- Transformations ----
            if config["transform"].get("missing_values"):
                df = transformer.handle_missing_values(df)

            if config["transform"].get("outliers"):
                num_cols = df.select_dtypes(include=["int", "float"]).columns.tolist()
                df = transformer.handle_outliers(df, num_cols)

            if "datetime_column" in config["transform"]:
                col = config["transform"]["datetime_column"]
                if col in df.columns:
                    df = transformer.parse_datetime(df, col)

            # ---- Validations ----
            if "required_columns" in config["validate"]:
                validator.check_required_columns(df, config["validate"]["required_columns"])

            if "dtypes" in config["validate"]:
                validator.validate_dtypes(df, config["validate"]["dtypes"])

            if "date_range" in config["validate"]:
                date_cfg = config["validate"]["date_range"]
                validator.validate_date_range(
                    df,
                    date_cfg["column"],
                    date_cfg.get("start"),
                    date_cfg.get("end")
                )

            # ---- Load Data ----
            loader.load(df)

        logging.info("===== PyFlow ETL Pipeline Completed Successfully =====")

    except (DataSourceError, ValidationError, TransformationError, LoadError) as e:
        logging.error(f"Pipeline Error: {e}")
        raise

    except Exception as e:
        logging.error(f"Unexpected Error: {e}")
        raise
