"""
Chart Recommender Module
Recommends and generates Altair charts based on data characteristics
"""

import pandas as pd
import numpy as np
import altair as alt
from typing import Dict, List, Any, Optional, Tuple
from app.utils.type_detection import TypeDetector, ColumnType


class ChartRecommender:
    """Recommends and generates appropriate Altair visualizations"""
    
    # Chart type priorities based on column type combinations
    CHART_PRIORITIES = {
        ("numeric",): ["histogram", "boxplot"],
        ("categorical",): ["bar_chart"],
        ("temporal",): ["line_chart"],
        ("numeric", "numeric"): ["scatter", "line_chart"],
        ("categorical", "numeric"): ["bar_chart", "boxplot_grouped"],
        ("temporal", "numeric"): ["line_chart", "area_chart"],
        ("categorical", "categorical"): ["heatmap", "stacked_bar"],
        ("temporal", "categorical"): ["line_chart_multi"],
        ("categorical", "numeric", "numeric"): ["scatter_colored", "grouped_bar"],
        ("temporal", "numeric", "categorical"): ["line_chart_multi", "area_chart_stacked"],
    }
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.type_detector = TypeDetector(df)
        self.column_types = self.type_detector.detect_all()
        self.recommendations: List[Dict[str, Any]] = []
    
    def recommend_charts(self, max_recommendations: int = 5) -> List[Dict[str, Any]]:
        """Generate chart recommendations based on data"""
        self.recommendations = []

        # Get columns by type
        numeric_cols = [c for c, t in self.column_types.items() if t == "numeric"]
        categorical_cols = [c for c, t in self.column_types.items() if t == "categorical"]
        temporal_cols = [c for c, t in self.column_types.items() if t == "temporal"]

        # 1. Single numeric column - Histogram
        for col in numeric_cols[:2]:
            self._add_recommendation(
                "histogram",
                {"x": col},
                f"Distribution of {col}",
                priority=3,
                reason="Best for showing the distribution of a single numeric variable."
            )

        # 2. Single categorical - Bar chart
        for col in categorical_cols[:2]:
            unique_count = self.df[col].nunique()
            if unique_count <= 20:
                self._add_recommendation(
                    "bar_chart",
                    {"x": col},
                    f"Count by {col}",
                    priority=3,
                    reason="Useful for comparing counts across categories."
                )

                # Pie chart recommendation for smaller category counts
                if 2 <= unique_count <= 8:
                    self._add_recommendation(
                        "pie_chart",
                        {"category": col},
                        f"Share of {col}",
                        priority=2,
                        reason="Good for showing part-to-whole composition when the number of categories is small."
                    )

        # 3. Temporal + Numeric - Line chart
        for temp_col in temporal_cols[:1]:
            for num_col in numeric_cols[:2]:
                self._add_recommendation(
                    "line_chart",
                    {"x": temp_col, "y": num_col},
                    f"{num_col} over {temp_col}",
                    priority=5,
                    reason="Best for showing how a numeric value changes over time."
                )

        # 4. Categorical + Numeric - Aggregated bar chart
        for cat_col in categorical_cols[:2]:
            for num_col in numeric_cols[:2]:
                if self.df[cat_col].nunique() <= 15:
                    self._add_recommendation(
                        "bar_chart_aggregated",
                        {"x": cat_col, "y": num_col, "agg": "mean"},
                        f"Average {num_col} by {cat_col}",
                        priority=4,
                        reason="Useful for comparing average numeric values across categories."
                    )

        # 5. Numeric + Numeric - Scatter plot
        if len(numeric_cols) >= 2:
            self._add_recommendation(
                "scatter",
                {"x": numeric_cols[0], "y": numeric_cols[1]},
                f"{numeric_cols[0]} vs {numeric_cols[1]}",
                priority=4,
                reason="Helps identify relationships, clusters, and outliers between two numeric variables."
            )

        # 6. Temporal + Numeric + Categorical - Multi-line chart
        if temporal_cols and numeric_cols and categorical_cols:
            cat_col = categorical_cols[0]
            if self.df[cat_col].nunique() <= 10:
                self._add_recommendation(
                    "line_chart_multi",
                    {"x": temporal_cols[0], "y": numeric_cols[0], "color": cat_col},
                    f"{numeric_cols[0]} over time by {cat_col}",
                    priority=5,
                    reason="Useful for comparing how different categories change over time."
                )

        # 7. Scatter with color
        if len(numeric_cols) >= 2 and categorical_cols:
            cat_col = categorical_cols[0]
            if self.df[cat_col].nunique() <= 10:
                self._add_recommendation(
                    "scatter_colored",
                    {"x": numeric_cols[0], "y": numeric_cols[1], "color": cat_col},
                    f"{numeric_cols[0]} vs {numeric_cols[1]} by {cat_col}",
                    priority=4,
                    reason="Adds category-based grouping to a scatter plot for easier comparison."
                )

        # Sort by priority and return top recommendations
        self.recommendations.sort(key=lambda x: x["priority"], reverse=True)
        return self.recommendations[:max_recommendations]
    
    def _add_recommendation(
    self,
    chart_type: str,
    columns: Dict[str, str],
    title: str,
    priority: int,
    reason: Optional[str] = None
    ):
        """Add a chart recommendation"""
        self.recommendations.append({
            "chart_type": chart_type,
            "columns": columns,
            "title": title,
            "priority": priority,
            "reason": reason,
        })
    
    def generate_chart(self, chart_type: str, columns: Dict[str, str], 
                       title: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Generate an Altair chart specification"""
        
        # Prepare data - sample if too large
        df = self.df.copy()
        if len(df) > 5000:
            df = df.sample(n=5000, random_state=42)
        
        # Convert datetime columns to string for JSON serialization
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].astype(str)
        
        # Generate chart based on type
        chart_generators = {
            "histogram": self._histogram,
            "bar_chart": self._bar_chart,
            "bar_chart_aggregated": self._bar_chart_aggregated,
            "line_chart": self._line_chart,
            "line_chart_multi": self._line_chart_multi,
            "scatter": self._scatter,
            "scatter_colored": self._scatter_colored,
            "pie_chart": self._pie_chart,
            "boxplot": self._boxplot,
            "boxplot_grouped": self._boxplot_grouped,
            "area_chart": self._area_chart,
            "heatmap": self._heatmap,
        }
        
        if chart_type not in chart_generators:
            chart_type = "bar_chart"  # Default fallback
        
        chart = chart_generators[chart_type](df, columns, title, **kwargs)
        
        # Apply common styling
        chart = chart.properties(
            width=600,
            height=400,
        ).configure_axis(
            labelFontSize=12,
            titleFontSize=14,
        ).configure_title(
            fontSize=16,
            anchor="start",
        )

        return chart.to_dict()
    
    def _histogram(self, df: pd.DataFrame, columns: Dict[str, str], 
                   title: Optional[str], **kwargs) -> alt.Chart:
        """Generate histogram"""
        x_col = columns.get("x")
        return alt.Chart(df).mark_bar().encode(
            x=alt.X(f"{x_col}:Q", bin=alt.Bin(maxbins=30), title=x_col),
            y=alt.Y("count()", title="Count"),
            tooltip=[alt.Tooltip(f"{x_col}:Q"), alt.Tooltip("count()")]
        ).properties(title=title or f"Distribution of {x_col}")
    
    def _bar_chart(self, df: pd.DataFrame, columns: Dict[str, str], 
                   title: Optional[str], **kwargs) -> alt.Chart:
        """Generate bar chart (count)"""
        x_col = columns.get("x")
        return alt.Chart(df).mark_bar().encode(
            x=alt.X(f"{x_col}:N", sort="-y", title=x_col),
            y=alt.Y("count()", title="Count"),
            color=alt.Color(f"{x_col}:N", legend=None),
            tooltip=[alt.Tooltip(f"{x_col}:N"), alt.Tooltip("count()")]
        ).properties(title=title or f"Count by {x_col}")
    
    def _bar_chart_aggregated(self, df: pd.DataFrame, columns: Dict[str, str], 
                              title: Optional[str], **kwargs) -> alt.Chart:
        """Generate aggregated bar chart"""
        x_col = columns.get("x")
        y_col = columns.get("y")
        agg = columns.get("agg", "mean")

        return alt.Chart(df).mark_bar().encode(
            x=alt.X(f"{x_col}:N", sort="-y", title=x_col),
            y=alt.Y(f"{agg}({y_col}):Q", title=f"{agg.capitalize()} {y_col}"),
            color=alt.Color(f"{x_col}:N", legend=None),
            tooltip=[
                alt.Tooltip(f"{x_col}:N"),
                alt.Tooltip(f"{agg}({y_col}):Q", format=".2f")
            ]
        ).properties(title=title or f"{agg.capitalize()} {y_col} by {x_col}")
    
    
    def _pie_chart(self, df: pd.DataFrame, columns: Dict[str, str],
               title: Optional[str], **kwargs) -> alt.Chart:
        """Generate pie chart"""
        category_col = columns.get("category")

        counts = (
            df[category_col]
            .fillna("Unknown")
            .value_counts()
            .reset_index()
        )
        counts.columns = [category_col, "count"]

        return alt.Chart(counts).mark_arc(outerRadius=140).encode(
            theta=alt.Theta(field="count", type="quantitative"),
            color=alt.Color(f"{category_col}:N", title=category_col),
            tooltip=[
                alt.Tooltip(f"{category_col}:N", title=category_col),
                alt.Tooltip("count:Q", title="Count")
            ]
        ).properties(title=title or f"Share of {category_col}")


    
    def _line_chart(self, df: pd.DataFrame, columns: Dict[str, str], 
                    title: Optional[str], **kwargs) -> alt.Chart:
        """Generate line chart"""
        x_col = columns.get("x")
        y_col = columns.get("y")
        
        # Sort by x column
        df = df.sort_values(x_col)
        
        return alt.Chart(df).mark_line(point=True).encode(
            x=alt.X(f"{x_col}:T" if self.column_types.get(x_col) == "temporal" else f"{x_col}:O", 
                   title=x_col),
            y=alt.Y(f"{y_col}:Q", title=y_col),
            tooltip=[alt.Tooltip(f"{x_col}"), alt.Tooltip(f"{y_col}:Q", format=".2f")]
        ).properties(title=title or f"{y_col} over {x_col}")
    
    def _line_chart_multi(self, df: pd.DataFrame, columns: Dict[str, str], 
                          title: Optional[str], **kwargs) -> alt.Chart:
        """Generate multi-line chart"""
        x_col = columns.get("x")
        y_col = columns.get("y")
        color_col = columns.get("color")
        
        df = df.sort_values(x_col)
        
        return alt.Chart(df).mark_line(point=True).encode(
            x=alt.X(f"{x_col}:T" if self.column_types.get(x_col) == "temporal" else f"{x_col}:O",
                   title=x_col),
            y=alt.Y(f"{y_col}:Q", title=y_col),
            color=alt.Color(f"{color_col}:N", title=color_col),
            tooltip=[
                alt.Tooltip(f"{x_col}"),
                alt.Tooltip(f"{y_col}:Q", format=".2f"),
                alt.Tooltip(f"{color_col}:N")
            ]
        ).properties(title=title or f"{y_col} over {x_col} by {color_col}")
    
    def _scatter(self, df: pd.DataFrame, columns: Dict[str, str], 
                 title: Optional[str], **kwargs) -> alt.Chart:
        """Generate scatter plot"""
        x_col = columns.get("x")
        y_col = columns.get("y")
        
        return alt.Chart(df).mark_circle(size=60).encode(
            x=alt.X(f"{x_col}:Q", title=x_col),
            y=alt.Y(f"{y_col}:Q", title=y_col),
            tooltip=[
                alt.Tooltip(f"{x_col}:Q", format=".2f"),
                alt.Tooltip(f"{y_col}:Q", format=".2f")
            ]
        ).properties(title=title or f"{x_col} vs {y_col}")
    
    def _scatter_colored(self, df: pd.DataFrame, columns: Dict[str, str], 
                         title: Optional[str], **kwargs) -> alt.Chart:
        """Generate colored scatter plot"""
        x_col = columns.get("x")
        y_col = columns.get("y")
        color_col = columns.get("color")
        
        return alt.Chart(df).mark_circle(size=60).encode(
            x=alt.X(f"{x_col}:Q", title=x_col),
            y=alt.Y(f"{y_col}:Q", title=y_col),
            color=alt.Color(f"{color_col}:N", title=color_col),
            tooltip=[
                alt.Tooltip(f"{x_col}:Q", format=".2f"),
                alt.Tooltip(f"{y_col}:Q", format=".2f"),
                alt.Tooltip(f"{color_col}:N")
            ]
        ).properties(title=title or f"{x_col} vs {y_col} by {color_col}")
    
    def _boxplot(self, df: pd.DataFrame, columns: Dict[str, str], 
                 title: Optional[str], **kwargs) -> alt.Chart:
        """Generate boxplot"""
        x_col = columns.get("x")
        
        return alt.Chart(df).mark_boxplot().encode(
            y=alt.Y(f"{x_col}:Q", title=x_col),
        ).properties(title=title or f"Distribution of {x_col}")
    
    def _boxplot_grouped(self, df: pd.DataFrame, columns: Dict[str, str], 
                         title: Optional[str], **kwargs) -> alt.Chart:
        """Generate grouped boxplot"""
        x_col = columns.get("x")
        y_col = columns.get("y")
        
        return alt.Chart(df).mark_boxplot().encode(
            x=alt.X(f"{x_col}:N", title=x_col),
            y=alt.Y(f"{y_col}:Q", title=y_col),
            color=alt.Color(f"{x_col}:N", legend=None),
        ).properties(title=title or f"{y_col} by {x_col}")
    
    def _area_chart(self, df: pd.DataFrame, columns: Dict[str, str], 
                    title: Optional[str], **kwargs) -> alt.Chart:
        """Generate area chart"""
        x_col = columns.get("x")
        y_col = columns.get("y")
        
        df = df.sort_values(x_col)
        
        return alt.Chart(df).mark_area(opacity=0.7).encode(
            x=alt.X(f"{x_col}:T" if self.column_types.get(x_col) == "temporal" else f"{x_col}:O",
                   title=x_col),
            y=alt.Y(f"{y_col}:Q", title=y_col),
            tooltip=[alt.Tooltip(f"{x_col}"), alt.Tooltip(f"{y_col}:Q", format=".2f")]
        ).properties(title=title or f"{y_col} over {x_col}")
    
    def _heatmap(self, df: pd.DataFrame, columns: Dict[str, str], 
                 title: Optional[str], **kwargs) -> alt.Chart:
        """Generate heatmap"""
        x_col = columns.get("x")
        y_col = columns.get("y", columns.get("x"))
        
        return alt.Chart(df).mark_rect().encode(
            x=alt.X(f"{x_col}:N", title=x_col),
            y=alt.Y(f"{y_col}:N", title=y_col),
            color=alt.Color("count():Q", title="Count"),
            tooltip=[
                alt.Tooltip(f"{x_col}:N"),
                alt.Tooltip(f"{y_col}:N"),
                alt.Tooltip("count()")
            ]
        ).properties(title=title or f"{x_col} vs {y_col}")
    
    def get_chart_summary_stats(self, columns: Dict[str, str]) -> Dict[str, Any]:
        """Get summary statistics relevant to the chart"""
        stats = {}
        
        for key, col in columns.items():
            if col not in self.df.columns:
                continue
            
            col_type = self.column_types.get(col, "unknown")

            if col_type == "numeric":
                series = self.df[col].dropna()
                stats[col] = {
                    "min": float(series.min()),
                    "max": float(series.max()),
                    "mean": float(series.mean()),
                    "median": float(series.median()),
                    "std": float(series.std()),
                    "total": float(series.sum()),
                }
            elif col_type == "categorical":
                value_counts = self.df[col].value_counts()
                stats[col] = {
                    "unique_count": int(self.df[col].nunique()),
                    "most_common": str(value_counts.index[0]) if len(value_counts) > 0 else None,
                    "most_common_count": int(value_counts.iloc[0]) if len(value_counts) > 0 else 0,
                }
            elif col_type == "temporal":
                try:
                    dates = pd.to_datetime(self.df[col], errors='coerce')
                    stats[col] = {
                        "min_date": str(dates.min()),
                        "max_date": str(dates.max()),
                        "range_days": int((dates.max() - dates.min()).days),
                    }
                except:
                    pass
        
        return stats