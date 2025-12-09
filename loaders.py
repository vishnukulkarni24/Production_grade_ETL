"""
Loaders Module
Handles loading transformed data into SQL databases using batch inserts
with retry logic, error handling, and configurable connections.
"""

import logging
import time
import pandas as pd
import sqlalchemy
from typing import Optional, Dict

from .utils import LoadError, timing_decorator


class BaseLoader:
    """Base loader class providing common functionality."""

    def __init__(self, db_config: Dict):
        """
        Expected db_config keys:
        - type (mysql/postgres)
        - host
        - port
        - username
        - password
        - database
        - table
        - batch_size
        """
        self.db_config = db_config
        self.batch_size = db_config.get("batch_size", 1000)
        self.engine = self._create_engine()

    def _create_engine(self):
        """Creates SQLAlchemy engine."""
        try:
            db_type = self.db_config["type"]

            if db_type == "mysql":
                url = (
                    f"mysql+pymysql://{self.db_config['username']}:{self.db_config['password']}"
                    f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
                )

            elif db_type == "postgres":
                url = (
                    f"postgresql+psycopg2://{self.db_config['username']}:{self.db_config['password']}"
                    f"@{self.db_config['host']}:{self.db_config['port']}/{self.db_config['database']}"
                )
            else:
                raise LoadError(f"Unsupported DB type: {db_type}")

            return sqlalchemy.create_engine(url)

        except Exception as e:
            raise LoadError(f"Database engine creation failed: {e}") from e

    def load(self, df: pd.DataFrame):
        """Must be implemented in child loaders."""
        raise NotImplementedError("load() must be implemented in subclass")


# ====================================================
# MySQL Loader
# ====================================================

class MySQLLoader(BaseLoader):
    """Loads data into MySQL using batch inserts."""

    @timing_decorator
    def load(self, df: pd.DataFrame):
        table = self.db_config["table"]

        for attempt in range(1, 4):  # 3 retries
            try:
                logging.info(f"Loading into MySQL table {table}...")

                # Insert in batches
                for start in range(0, len(df), self.batch_size):
                    batch = df.iloc[start:start + self.batch_size]
                    batch.to_sql(
                        table,
                        self.engine,
                        if_exists="append",
                        index=False,
                        method="multi"
                    )

                logging.info("MySQL load completed successfully.")
                return

            except Exception as e:
                wait_time = 2 ** attempt
                logging.error(f"MySQL load failed (attempt {attempt}): {e}")
                logging.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

        # If all attempts fail
        raise LoadError("MySQL load failed after multiple retries.")