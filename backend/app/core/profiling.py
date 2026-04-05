"""
Data Profiling Module
Generates statistical profiles and summaries of datasets
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from app.utils.type_detection import TypeDetector


class DataProfiler:
    """Generates comprehensive data profiles"""
    
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.type_detector = TypeDetector(df)
        self.profile: Dict[str, Any] = {}
    
    def generate_profile(self) -> Dict[str, Any]:
        """Generate a complete data profile"""
        # Detect column types
        column_types = self.type_detector.detect_all()
        type_summary = self.type_detector.get_summary()
        
        self.profile = {
            "overview": self._generate_overview(),
            "column_types": column_types,
            "columns": type_summary["columns"],
            "correlations": self._compute_correlations(),
            "quality_score": self._compute_quality_score(),
            "recommendations": self._generate_recommendations(column_types),
        }
        
        return self.profile
    
    def _is_effectively_missing(self, value):
        """Treat common placeholder strings as missing too."""
        if pd.isna(value):
            return True

        if isinstance(value, str):
            return value.strip().lower() in {"", "na", "n/a", "null", "none", "nan", "?"}

        return False
    
    def _generate_overview(self) -> Dict[str, Any]:
        """Generate dataset overview"""
        total_cells = len(self.df) * len(self.df.columns)

        missing_cells = int(
            self.df.applymap(self._is_effectively_missing).sum().sum()
        )

        missing_percentage = round(
            (missing_cells / total_cells) * 100 if total_cells > 0 else 0,
            2
        )

        return {
            "rows": len(self.df),
            "columns": len(self.df.columns),
            "total_cells": total_cells,
            "missing_cells": missing_cells,
            "missing_percentage": missing_percentage,
            "duplicate_rows": int(self.df.duplicated().sum()),
            "memory_usage_mb": round(self.df.memory_usage(deep=True).sum() / (1024 * 1024), 2),
        }
    
    def _compute_correlations(self) -> Dict[str, Any]:
        """Compute correlations between numeric columns"""
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        
        if len(numeric_cols) < 2:
            return {"message": "Not enough numeric columns for correlation analysis"}
        
        # Compute correlation matrix
        corr_matrix = self.df[numeric_cols].corr()
        
        # Find strong correlations
        strong_correlations = []
        for i in range(len(numeric_cols)):
            for j in range(i + 1, len(numeric_cols)):
                corr_value = corr_matrix.iloc[i, j]
                if abs(corr_value) > 0.5 and not np.isnan(corr_value):
                    strong_correlations.append({
                        "column1": numeric_cols[i],
                        "column2": numeric_cols[j],
                        "correlation": round(corr_value, 3),
                        "strength": "strong" if abs(corr_value) > 0.7 else "moderate"
                    })
        
        return {
            "numeric_columns": numeric_cols,
            "correlation_matrix": corr_matrix.round(3).to_dict(),
            "strong_correlations": sorted(
                strong_correlations, 
                key=lambda x: abs(x["correlation"]), 
                reverse=True
            )
        }
    
    def _compute_quality_score(self) -> Dict[str, Any]:
        """Compute data quality score"""
        scores = {}

        total_cells = len(self.df) * len(self.df.columns)
        missing_cells = int(
            self.df.applymap(self._is_effectively_missing).sum().sum()
        )

        # Completeness score
        completeness = 100 - ((missing_cells / total_cells) * 100 if total_cells > 0 else 0)
        scores["completeness"] = round(completeness, 1)

        # Uniqueness score
        uniqueness = 100 - ((self.df.duplicated().sum() / len(self.df)) * 100 if len(self.df) > 0 else 0)
        scores["uniqueness"] = round(uniqueness, 1)

        # Validity score
        scores["validity"] = 100.0

        # Overall score
        scores["overall"] = round(
            (scores["completeness"] * 0.4 + scores["uniqueness"] * 0.3 + scores["validity"] * 0.3),
            1
        )

        return scores
    
    def _generate_recommendations(self, column_types: Dict[str, str]) -> List[str]:
        """Generate recommendations based on the profile"""
        recommendations = []
        
        # Check for missing values
        missing_cells = int(
            self.df.applymap(self._is_effectively_missing).sum().sum()
        )

        total_cells = len(self.df) * len(self.df.columns)

        missing_pct = (missing_cells / total_cells * 100) if total_cells > 0 else 0
        if missing_pct > 5:
            recommendations.append(
                f"Consider handling missing values ({missing_pct:.1f}% of data is missing)"
            )
        
        # Check for duplicates
        dup_count = self.df.duplicated().sum()
        if dup_count > 0:
            recommendations.append(
                f"Found {dup_count} duplicate rows - consider removing them"
            )
        
        # Check column types
        numeric_cols = [c for c, t in column_types.items() if t == "numeric"]
        categorical_cols = [c for c, t in column_types.items() if t == "categorical"]
        temporal_cols = [c for c, t in column_types.items() if t == "temporal"]
        
        if numeric_cols and temporal_cols:
            recommendations.append(
                f"Good for time series analysis: {len(temporal_cols)} temporal + {len(numeric_cols)} numeric columns"
            )
        
        if categorical_cols and numeric_cols:
            recommendations.append(
                f"Good for grouped analysis: {len(categorical_cols)} categorical columns for grouping"
            )
        
        # Check for high cardinality
        for col in categorical_cols:
            if self.df[col].nunique() > 50:
                recommendations.append(
                    f"Column '{col}' has high cardinality ({self.df[col].nunique()} unique values) - consider grouping"
                )
        
        return recommendations
    
    def get_column_profile(self, column: str) -> Dict[str, Any]:
        """Get detailed profile for a specific column"""
        if column not in self.df.columns:
            return {"error": f"Column '{column}' not found"}
        
        series = self.df[column]
        col_type = self.type_detector._detect_column_type(column)
        effective_null_count = int(series.apply(self._is_effectively_missing).sum())
        
        profile = {
            "name": column,
            "type": col_type,
            "dtype": str(series.dtype),
            "count": len(series),
            "null_count": effective_null_count,
            "null_percentage": round((effective_null_count / len(series)) * 100 if len(series) > 0 else 0, 2),
            "unique_count": int(series.nunique()),
            "unique_percentage": round(series.nunique() / len(series) * 100, 2),
        }
        
        if col_type == "numeric":
            profile.update(self._numeric_profile(series))
        elif col_type == "categorical":
            profile.update(self._categorical_profile(series))
        elif col_type == "temporal":
            profile.update(self._temporal_profile(series))
        elif col_type == "text":
            profile.update(self._text_profile(series))
        
        return profile
    
    def _numeric_profile(self, series: pd.Series) -> Dict[str, Any]:
        """Generate profile for numeric column"""
        clean = series.dropna()
        return {
            "min": float(clean.min()) if len(clean) > 0 else None,
            "max": float(clean.max()) if len(clean) > 0 else None,
            "mean": float(clean.mean()) if len(clean) > 0 else None,
            "median": float(clean.median()) if len(clean) > 0 else None,
            "std": float(clean.std()) if len(clean) > 0 else None,
            "q25": float(clean.quantile(0.25)) if len(clean) > 0 else None,
            "q75": float(clean.quantile(0.75)) if len(clean) > 0 else None,
            "skewness": float(clean.skew()) if len(clean) > 0 else None,
            "kurtosis": float(clean.kurtosis()) if len(clean) > 0 else None,
            "zeros": int((clean == 0).sum()),
            "negatives": int((clean < 0).sum()),
            "histogram": self._compute_histogram(clean),
        }
    
    def _categorical_profile(self, series: pd.Series) -> Dict[str, Any]:
        """Generate profile for categorical column"""
        value_counts = series.value_counts()
        return {
            "mode": str(value_counts.index[0]) if len(value_counts) > 0 else None,
            "mode_count": int(value_counts.iloc[0]) if len(value_counts) > 0 else 0,
            "top_values": {
                str(k): int(v) for k, v in value_counts.head(10).items()
            },
            "value_distribution": {
                str(k): round(v / len(series) * 100, 2) 
                for k, v in value_counts.head(10).items()
            }
        }
    
    def _temporal_profile(self, series: pd.Series) -> Dict[str, Any]:
        """Generate profile for temporal column"""
        try:
            dates = pd.to_datetime(series, errors='coerce')
            clean = dates.dropna()
            return {
                "min_date": str(clean.min()) if len(clean) > 0 else None,
                "max_date": str(clean.max()) if len(clean) > 0 else None,
                "date_range_days": int((clean.max() - clean.min()).days) if len(clean) > 0 else None,
                "most_common_year": int(clean.dt.year.mode().iloc[0]) if len(clean) > 0 else None,
            }
        except:
            return {"error": "Could not parse as datetime"}
    
    def _text_profile(self, series: pd.Series) -> Dict[str, Any]:
        """Generate profile for text column"""
        clean = series.dropna().astype(str)
        lengths = clean.str.len()
        return {
            "avg_length": float(lengths.mean()) if len(clean) > 0 else 0,
            "min_length": int(lengths.min()) if len(clean) > 0 else 0,
            "max_length": int(lengths.max()) if len(clean) > 0 else 0,
            "empty_strings": int((clean == "").sum()),
        }
    
    def _compute_histogram(self, series: pd.Series, bins: int = 10) -> Dict[str, Any]:
        """Compute histogram for numeric data"""
        if len(series) == 0:
            return {"bins": [], "counts": []}
        
        counts, bin_edges = np.histogram(series.dropna(), bins=bins)
        return {
            "bins": [float(b) for b in bin_edges],
            "counts": [int(c) for c in counts],
        }
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """Get quick summary statistics"""
        numeric_df = self.df.select_dtypes(include=[np.number])
        
        if len(numeric_df.columns) == 0:
            return {"message": "No numeric columns found"}
        
        return {
            "columns": numeric_df.columns.tolist(),
            "stats": numeric_df.describe().round(3).to_dict()
        }
