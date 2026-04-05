"""
Data Cleaning Module
Handles data cleaning and preprocessing operations
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from app.utils.type_detection import TypeDetector


class DataCleaner:
    """Handles data cleaning and preprocessing"""

    MISSING_TOKENS = {
        "",
        " ",
        "?",
        "na",
        "n/a",
        "null",
        "none",
        "nan",
        "unknown",
    }

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()
        self.original_df = df.copy()
        self.cleaning_log: List[Dict[str, Any]] = []
        self.type_detector = TypeDetector(self.df)

    def clean_all(self, options: Optional[Dict] = None) -> pd.DataFrame:
        """Apply all cleaning steps with optional configuration"""
        options = options or {}

        default_options = {
            "remove_duplicates": True,
            "handle_missing": "fill",  # better default than drop_rows_threshold
            "missing_threshold": 0.5,
            "standardize_column_names": True,
            "convert_types": True,
            "trim_strings": True,
            "normalize_missing_tokens": True,
        }

        config = {**default_options, **options}

        if config["standardize_column_names"]:
            self._standardize_column_names()

        if config["trim_strings"]:
            self._trim_strings()

        if config.get("normalize_missing_tokens", True):
            self._normalize_missing_tokens()

        if config["handle_missing"]:
            self._handle_missing(
                config["handle_missing"],
                config.get("missing_threshold", 0.5)
            )

        if config["remove_duplicates"]:
            self._remove_duplicates()

        if config["convert_types"]:
            self._convert_types()

        return self.df

    def _standardize_column_names(self):
        """Standardize column names (lowercase, underscores)"""
        original_cols = self.df.columns.tolist()
        new_cols = []

        for col in self.df.columns:
            new_col = str(col).lower().strip()
            new_col = new_col.replace(" ", "_").replace("-", "_")
            new_col = "".join(c if c.isalnum() or c == "_" else "" for c in new_col)

            while "__" in new_col:
                new_col = new_col.replace("__", "_")

            new_col = new_col.strip("_")

            if new_col in new_cols:
                counter = 1
                while f"{new_col}_{counter}" in new_cols:
                    counter += 1
                new_col = f"{new_col}_{counter}"

            new_cols.append(new_col)

        self.df.columns = new_cols

        self.cleaning_log.append({
            "action": "standardize_column_names",
            "details": f"Standardized {len(original_cols)} column names",
        })

    def _trim_strings(self):
        """Trim whitespace from string columns"""
        string_cols = self.df.select_dtypes(include=["object"]).columns.tolist()

        for col in string_cols:
            self.df[col] = self.df[col].apply(
                lambda x: x.strip() if isinstance(x, str) else x
            )

        self.cleaning_log.append({
            "action": "trim_strings",
            "details": f"Trimmed whitespace in {len(string_cols)} string columns",
            "columns": string_cols,
        })

    def _normalize_missing_tokens(self):
        """Convert common textual missing tokens into np.nan"""
        replacements_count = 0
        string_cols = self.df.select_dtypes(include=["object"]).columns.tolist()

        for col in string_cols:
            before_missing = self.df[col].isna().sum()

            self.df[col] = self.df[col].apply(
                lambda x: np.nan
                if isinstance(x, str) and x.strip().lower() in self.MISSING_TOKENS
                else x
            )

            after_missing = self.df[col].isna().sum()
            replacements_count += int(after_missing - before_missing)

        self.cleaning_log.append({
            "action": "normalize_missing_tokens",
            "details": f"Converted {replacements_count} token-based missing values to NaN",
            "columns": string_cols,
        })

    def _handle_missing(self, method: str, threshold: float = 0.5):
        """Handle missing values"""
        initial_shape = self.df.shape

        if method == "drop_rows":
            before = len(self.df)
            self.df = self.df.dropna()
            removed = before - len(self.df)

            self.cleaning_log.append({
                "action": "handle_missing",
                "method": method,
                "details": f"Dropped {removed} rows containing missing values",
            })
            return

        if method == "drop_cols":
            before = len(self.df.columns)
            self.df = self.df.dropna(axis=1)
            removed = before - len(self.df.columns)

            self.cleaning_log.append({
                "action": "handle_missing",
                "method": method,
                "details": f"Dropped {removed} columns containing missing values",
            })
            return

        if method == "drop_rows_threshold":
            row_threshold = int(len(self.df.columns) * threshold)
            col_threshold = int(len(self.df) * threshold)

            before_rows, before_cols = self.df.shape
            self.df = self.df.dropna(thresh=row_threshold)
            self.df = self.df.dropna(axis=1, thresh=col_threshold)
            after_rows, after_cols = self.df.shape

            self.cleaning_log.append({
                "action": "handle_missing",
                "method": method,
                "details": (
                    f"Rows: {before_rows} -> {after_rows}, "
                    f"Columns: {before_cols} -> {after_cols}"
                ),
                "threshold": threshold,
            })
            return

        if method == "fill":
            numeric_filled = 0
            categorical_filled = 0

            for col in self.df.columns:
                missing_before = int(self.df[col].isna().sum())
                if missing_before == 0:
                    continue

                if pd.api.types.is_numeric_dtype(self.df[col]):
                    median_val = self.df[col].median()
                    self.df[col] = self.df[col].fillna(median_val)
                    numeric_filled += missing_before
                else:
                    mode_val = self.df[col].mode(dropna=True)
                    fill_value = mode_val.iloc[0] if len(mode_val) > 0 else "Unknown"
                    self.df[col] = self.df[col].fillna(fill_value)
                    categorical_filled += missing_before

            self.cleaning_log.append({
                "action": "handle_missing",
                "method": method,
                "details": (
                    f"Filled {numeric_filled} numeric missing values and "
                    f"{categorical_filled} categorical missing values"
                ),
                "rows_before": initial_shape[0],
                "rows_after": len(self.df),
                "cols_before": initial_shape[1],
                "cols_after": len(self.df.columns),
            })
            return

        self.cleaning_log.append({
            "action": "handle_missing",
            "method": method,
            "details": "No missing-value operation applied",
        })

    def _remove_duplicates(self):
        """Remove duplicate rows"""
        initial_rows = len(self.df)
        self.df = self.df.drop_duplicates()
        removed = initial_rows - len(self.df)

        self.cleaning_log.append({
            "action": "remove_duplicates",
            "details": f"Removed {removed} duplicate rows",
            "rows_removed": removed,
        })

    def _convert_types(self):
        """Convert columns to appropriate types"""
        self.type_detector = TypeDetector(self.df)
        column_types = self.type_detector.detect_all()

        conversions = []

        for col, col_type in column_types.items():
            original_dtype = str(self.df[col].dtype)

            if col_type == "temporal":
                try:
                    self.df[col] = pd.to_datetime(self.df[col], errors="coerce")
                    conversions.append({
                        "column": col,
                        "from": original_dtype,
                        "to": str(self.df[col].dtype),
                    })
                except Exception:
                    pass

            elif col_type == "numeric" and self.df[col].dtype == "object":
                try:
                    self.df[col] = pd.to_numeric(self.df[col], errors="coerce")
                    conversions.append({
                        "column": col,
                        "from": original_dtype,
                        "to": str(self.df[col].dtype),
                    })
                except Exception:
                    pass

            elif col_type == "boolean":
                try:
                    bool_map = {
                        "true": True, "false": False,
                        "yes": True, "no": False,
                        "y": True, "n": False,
                        "1": True, "0": False,
                        1: True, 0: False,
                    }
                    self.df[col] = self.df[col].apply(
                        lambda x: bool_map.get(str(x).lower(), x) if pd.notna(x) else x
                    )
                    conversions.append({
                        "column": col,
                        "from": original_dtype,
                        "to": str(self.df[col].dtype),
                    })
                except Exception:
                    pass

        self.cleaning_log.append({
            "action": "convert_types",
            "details": f"Converted {len(conversions)} columns",
            "conversions": conversions,
        })

    def fill_column(self, column: str, method: str = "median", value: Any = None) -> pd.DataFrame:
        """Fill missing values in a specific column"""
        if column not in self.df.columns:
            raise ValueError(f"Column '{column}' not found")

        if method == "value" and value is not None:
            self.df[column] = self.df[column].fillna(value)
        elif method == "median":
            self.df[column] = self.df[column].fillna(self.df[column].median())
        elif method == "mean":
            self.df[column] = self.df[column].fillna(self.df[column].mean())
        elif method == "mode":
            mode_val = self.df[column].mode()
            if len(mode_val) > 0:
                self.df[column] = self.df[column].fillna(mode_val.iloc[0])
        elif method == "forward":
            self.df[column] = self.df[column].fillna(method="ffill")
        elif method == "backward":
            self.df[column] = self.df[column].fillna(method="bfill")

        return self.df

    def drop_columns(self, columns: List[str]) -> pd.DataFrame:
        """Drop specified columns"""
        valid_cols = [c for c in columns if c in self.df.columns]
        self.df = self.df.drop(columns=valid_cols)

        self.cleaning_log.append({
            "action": "drop_columns",
            "details": f"Dropped {len(valid_cols)} columns",
            "columns": valid_cols,
        })

        return self.df

    def rename_columns(self, mapping: Dict[str, str]) -> pd.DataFrame:
        """Rename columns"""
        self.df = self.df.rename(columns=mapping)

        self.cleaning_log.append({
            "action": "rename_columns",
            "details": f"Renamed {len(mapping)} columns",
            "mapping": mapping,
        })

        return self.df

    def filter_rows(self, column: str, condition: str, value: Any) -> pd.DataFrame:
        """Filter rows based on condition"""
        if column not in self.df.columns:
            raise ValueError(f"Column '{column}' not found")

        initial_rows = len(self.df)

        if condition == "equals":
            self.df = self.df[self.df[column] == value]
        elif condition == "not_equals":
            self.df = self.df[self.df[column] != value]
        elif condition == "greater_than":
            self.df = self.df[self.df[column] > value]
        elif condition == "less_than":
            self.df = self.df[self.df[column] < value]
        elif condition == "contains":
            self.df = self.df[self.df[column].astype(str).str.contains(str(value), case=False, na=False)]
        elif condition == "not_null":
            self.df = self.df[self.df[column].notna()]

        self.cleaning_log.append({
            "action": "filter_rows",
            "details": f"Removed {initial_rows - len(self.df)} rows by filter",
            "column": column,
            "condition": condition,
            "value": value,
            "rows_removed": initial_rows - len(self.df),
        })

        return self.df

    def get_cleaning_log(self) -> List[Dict[str, Any]]:
        """Get the cleaning log"""
        return self.cleaning_log

    def reset(self) -> pd.DataFrame:
        """Reset to original data"""
        self.df = self.original_df.copy()
        self.cleaning_log = []
        return self.df

    def get_cleaned_data(self) -> pd.DataFrame:
        """Get the cleaned DataFrame"""
        return self.df