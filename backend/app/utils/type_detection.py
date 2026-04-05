"""
Type Detection Module
Automatically detects column types for better chart recommendations
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Literal
import re
from datetime import datetime

ColumnType = Literal["numeric", "categorical", "temporal", "text", "boolean", "identifier"]


class TypeDetector:
    """Detects semantic types of DataFrame columns"""
    
    # Common patterns for identifiers
    ID_PATTERNS = [
        r"^id$", r"_id$", r"^.*_id$", r"^id_.*$",
        r"^uuid$", r"^guid$", r"^key$", r"^index$",
        r"^.*_key$", r"^.*_uuid$", r"^.*_guid$"
    ]
    
    # Common patterns for dates
    DATE_PATTERNS = [
        r"date", r"time", r"year", r"month", r"day",
        r"created", r"updated", r"modified", r"timestamp"
    ]
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.column_types: Dict[str, ColumnType] = {}
        self.column_info: Dict[str, dict] = {}
    
    def detect_all(self) -> Dict[str, ColumnType]:
        """Detect types for all columns"""
        for col in self.df.columns:
            self.column_types[col] = self._detect_column_type(col)
            self.column_info[col] = self._get_column_info(col)
        return self.column_types
    
    def _detect_column_type(self, col: str) -> ColumnType:
        """Detect the semantic type of a single column"""
        series = self.df[col]
        col_lower = col.lower()
        
        # Check for boolean
        if self._is_boolean(series):
            return "boolean"
        
        # Check for identifier patterns
        if self._is_identifier(col_lower, series):
            return "identifier"
        
        # Check for temporal
        if self._is_temporal(col_lower, series):
            return "temporal"
        
        # Check numeric vs categorical
        if pd.api.types.is_numeric_dtype(series):
            unique_ratio = series.nunique() / len(series)
            if unique_ratio < 0.05 and series.nunique() < 20:
                return "categorical"
            return "numeric"
        
        # Check for categorical vs text
        if pd.api.types.is_object_dtype(series) or pd.api.types.is_categorical_dtype(series):
            return self._detect_text_or_categorical(series)
        
        return "text"
    
    def _is_boolean(self, series: pd.Series) -> bool:
        """Check if column is boolean"""
        if pd.api.types.is_bool_dtype(series):
            return True
        unique_vals = series.dropna().unique()
        if len(unique_vals) <= 2:
            bool_indicators = {0, 1, "0", "1", "true", "false", "yes", "no", "y", "n", True, False}
            if all(str(v).lower() in {str(b).lower() for b in bool_indicators} for v in unique_vals):
                return True
        return False
    
    def _is_identifier(self, col_lower: str, series: pd.Series) -> bool:
        """Check if column is an identifier"""
        for pattern in self.ID_PATTERNS:
            if re.search(pattern, col_lower):
                return True
        if series.nunique() == len(series) and len(series) > 10:
            if pd.api.types.is_integer_dtype(series):
                return True
        return False
    
    def _is_temporal(self, col_lower: str, series: pd.Series) -> bool:
        """Check if column is temporal"""
        if pd.api.types.is_datetime64_any_dtype(series):
            return True
        for pattern in self.DATE_PATTERNS:
            if pattern in col_lower:
                try:
                    sample = series.dropna().head(10)
                    pd.to_datetime(sample)
                    return True
                except:
                    pass
        return False
    
    def _detect_text_or_categorical(self, series: pd.Series) -> ColumnType:
        """Determine if string column is categorical or free text"""
        non_null = series.dropna()
        if len(non_null) == 0: return "text"
        unique_count = non_null.nunique()
        if unique_count <= 50 and unique_count / len(non_null) < 0.5:
            return "categorical"
        avg_length = non_null.astype(str).str.len().mean()
        return "text" if avg_length > 50 else "categorical"

    def _get_column_info(self, col: str) -> dict:
        """Get detailed info about a column"""
        series = self.df[col]
        col_type = self.column_types.get(col, self._detect_column_type(col))
        return {
            "name": col,
            "type": col_type,
            "dtype": str(series.dtype),
            "null_count": int(series.isnull().sum()),
            "unique_count": int(series.nunique()),
        }

    def get_summary(self) -> Dict:
        """Get a summary of all detected types"""
        if not self.column_types:
            self.detect_all()
        return {
            "total_columns": len(self.df.columns),
            "total_rows": len(self.df),
            "type_counts": pd.Series(self.column_types.values()).value_counts().to_dict(),
            "columns": self.column_info
        }