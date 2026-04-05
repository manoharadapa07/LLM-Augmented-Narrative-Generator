# backend/app/core/faithfulness_evaluator.py

import re
from typing import Dict, Any, List, Optional
import pandas as pd


class FaithfulnessEvaluator:
    def __init__(self, df: pd.DataFrame):
        self.df = df.copy()

    def evaluate(
        self,
        narrative: str,
        chart_type: str,
        columns: Dict[str, str],
        stats: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        claims = self._extract_claims(narrative, chart_type, columns)
        checked_claims = [self._verify_claim(claim, chart_type, columns) for claim in claims]

        if not checked_claims:
            return {
                "faithfulness_score": None,
                "supported_claims": 0,
                "partial_claims": 0,
                "unsupported_claims": 0,
                "contradicted_claims": 0,
                "total_claims": 0,
                "details": [],
                "note": "No checkable claims detected in the narrative."
            }

        score_map = {
            "supported": 1.0,
            "partial": 0.5,
            "unsupported": 0.0,
            "contradicted": -0.5,
        }

        total_points = sum(score_map[c["status"]] for c in checked_claims)
        max_points = len(checked_claims) * 1.0
        normalized = max(0.0, (total_points / max_points)) * 100

        return {
            "faithfulness_score": round(normalized, 2),
            "supported_claims": sum(1 for c in checked_claims if c["status"] == "supported"),
            "partial_claims": sum(1 for c in checked_claims if c["status"] == "partial"),
            "unsupported_claims": sum(1 for c in checked_claims if c["status"] == "unsupported"),
            "contradicted_claims": sum(1 for c in checked_claims if c["status"] == "contradicted"),
            "total_claims": len(checked_claims),
            "details": checked_claims,
        }

    def _extract_claims(self, narrative: str, chart_type: str, columns: Dict[str, str]) -> List[Dict[str, Any]]:
        text = narrative.lower()
        claims = []

        x_col = columns.get("x")
        y_col = columns.get("y")
        category_col = columns.get("category") or columns.get("x")

        # trend claims
        if any(word in text for word in ["increase", "increased", "rising", "rose", "upward", "grew"]):
            if x_col and y_col:
                claims.append({
                    "type": "trend",
                    "direction": "increase",
                    "text": "Narrative claims an increasing trend."
                })

        if any(word in text for word in ["decrease", "decreased", "decline", "declined", "fell", "downward"]):
            if x_col and y_col:
                claims.append({
                    "type": "trend",
                    "direction": "decrease",
                    "text": "Narrative claims a decreasing trend."
                })

        # ranking claims
        if "highest" in text or "largest" in text or "top" in text:
            claims.append({
                "type": "ranking",
                "position": "highest",
                "text": "Narrative claims a highest / largest value."
            })

        if "lowest" in text or "smallest" in text or "least" in text:
            claims.append({
                "type": "ranking",
                "position": "lowest",
                "text": "Narrative claims a lowest / smallest value."
            })

        # outlier claims
        if "outlier" in text or "anomaly" in text or "unusual" in text:
            claims.append({
                "type": "outlier",
                "text": "Narrative claims an outlier exists."
            })

        return claims

    def _verify_claim(self, claim: Dict[str, Any], chart_type: str, columns: Dict[str, str]) -> Dict[str, Any]:
        if claim["type"] == "trend":
            return self._verify_trend(claim, columns)

        if claim["type"] == "ranking":
            return self._verify_ranking(claim, chart_type, columns)

        if claim["type"] == "outlier":
            return self._verify_outlier(claim, columns)

        return {
            "claim": claim["text"],
            "status": "unsupported",
            "evidence": "Claim type not supported by evaluator."
        }

    def _verify_trend(self, claim: Dict[str, Any], columns: Dict[str, str]) -> Dict[str, Any]:
        x_col = columns.get("x")
        y_col = columns.get("y")

        if not x_col or not y_col or x_col not in self.df.columns or y_col not in self.df.columns:
            return {
                "claim": claim["text"],
                "status": "unsupported",
                "evidence": "Required trend columns not available."
            }

        temp = self.df[[x_col, y_col]].dropna().copy()
        if len(temp) < 2:
            return {
                "claim": claim["text"],
                "status": "unsupported",
                "evidence": "Not enough rows to assess trend."
            }

        try:
            temp = temp.sort_values(by=x_col)
        except Exception:
            pass

        start_val = float(temp[y_col].iloc[0])
        end_val = float(temp[y_col].iloc[-1])
        diff = end_val - start_val

        if claim["direction"] == "increase":
            if diff > 0:
                status = "supported"
            elif diff < 0:
                status = "contradicted"
            else:
                status = "partial"
        else:
            if diff < 0:
                status = "supported"
            elif diff > 0:
                status = "contradicted"
            else:
                status = "partial"

        return {
            "claim": claim["text"],
            "status": status,
            "evidence": {
                "start_value": start_val,
                "end_value": end_val,
                "difference": round(diff, 4)
            }
        }

    def _verify_ranking(self, claim: Dict[str, Any], chart_type: str, columns: Dict[str, str]) -> Dict[str, Any]:
        x_col = columns.get("x") or columns.get("category")
        y_col = columns.get("y")

        if not x_col or x_col not in self.df.columns:
            return {
                "claim": claim["text"],
                "status": "unsupported",
                "evidence": "Ranking column not available."
            }

        # count-based charts
        if not y_col or y_col not in self.df.columns:
            counts = self.df[x_col].value_counts(dropna=False)
            if counts.empty:
                return {
                    "claim": claim["text"],
                    "status": "unsupported",
                    "evidence": "No values available for ranking."
                }

            top_label = str(counts.idxmax())
            low_label = str(counts.idxmin())

            return {
                "claim": claim["text"],
                "status": "partial",
                "evidence": {
                    "highest_category": top_label,
                    "lowest_category": low_label,
                    "note": "Ranking detected, but exact named entity not parsed from narrative yet."
                }
            }

        # aggregated numeric charts
        temp = self.df[[x_col, y_col]].dropna()
        if temp.empty:
            return {
                "claim": claim["text"],
                "status": "unsupported",
                "evidence": "No rows available for ranking."
            }

        grouped = temp.groupby(x_col)[y_col].mean()
        if grouped.empty:
            return {
                "claim": claim["text"],
                "status": "unsupported",
                "evidence": "Could not compute grouped ranking."
            }

        top_label = str(grouped.idxmax())
        low_label = str(grouped.idxmin())

        return {
            "claim": claim["text"],
            "status": "partial",
            "evidence": {
                "highest_category": top_label,
                "lowest_category": low_label,
                "aggregation": "mean",
                "note": "Ranking validated structurally; exact category name matching can be added next."
            }
        }

    def _verify_outlier(self, claim: Dict[str, Any], columns: Dict[str, str]) -> Dict[str, Any]:
        numeric_candidates = [col for col in columns.values() if col in self.df.columns and pd.api.types.is_numeric_dtype(self.df[col])]
        if not numeric_candidates:
            return {
                "claim": claim["text"],
                "status": "unsupported",
                "evidence": "No numeric column available for outlier detection."
            }

        col = numeric_candidates[-1]
        series = self.df[col].dropna()
        if len(series) < 4:
            return {
                "claim": claim["text"],
                "status": "unsupported",
                "evidence": "Not enough data to detect outliers."
            }

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = series[(series < lower) | (series > upper)]

        status = "supported" if len(outliers) > 0 else "contradicted"

        return {
            "claim": claim["text"],
            "status": status,
            "evidence": {
                "column_checked": col,
                "outlier_count": int(len(outliers)),
                "lower_bound": round(float(lower), 4),
                "upper_bound": round(float(upper), 4),
            }
        }