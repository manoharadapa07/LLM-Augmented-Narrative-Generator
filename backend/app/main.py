"""
LLM Augmented Narrative Generator for Data Visualizations
FastAPI Backend Application
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
import pandas as pd
import json
import os
import math
from dotenv import load_dotenv
load_dotenv()


def sanitize_for_json(obj):
    """Recursively replace NaN/Infinity with None so FastAPI can return JSON safely."""
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_for_json(v) for v in obj]
    if isinstance(obj, tuple):
        return [sanitize_for_json(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    return obj


from app.core.data_ingestion import DataIngestion
from app.core.profiling import DataProfiler
from app.core.cleaning import DataCleaner
from app.core.chart_recommender import ChartRecommender
from app.core.narrative_generator import NarrativeGenerator
from app.core.evaluator import NarrativeEvaluator
from app.utils.masking import PIIMasker
from app.utils.type_detection import TypeDetector

# Initialize FastAPI app
app = FastAPI(
    title="DataViz Narrative Generator",
    description="LLM-augmented narrative generator for data visualizations",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for uploaded data (in production, use proper storage)
data_store: Dict[str, Dict[str, Any]] = {}


# Pydantic models for request/response
class ChartRequest(BaseModel):
    session_id: str
    chart_type: str
    columns: Dict[str, str]
    title: Optional[str] = None


class NarrativeRequest(BaseModel):
    session_id: str
    chart_type: str
    columns: Dict[str, str]
    title: Optional[str] = None
    refinement: Optional[str] = None
    custom_prompt: Optional[str] = None


class RefineNarrativeRequest(BaseModel):
    session_id: str
    original_narrative: str
    chart_type: str
    columns: Dict[str, str]
    user_instruction: str


class CleaningRequest(BaseModel):
    session_id: str
    options: Optional[Dict[str, Any]] = None


class MaskingRequest(BaseModel):
    session_id: str
    columns: Optional[List[str]] = None
    method: str = "hash"


# Health check endpoint
@app.get("/")
async def root():
    return {"message": "DataViz Narrative Generator API", "status": "running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


# File upload endpoint
@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a CSV or Parquet file for analysis"""
    try:
        # Read file content
        content = await file.read()
        
        # Ingest the file
        ingestion = DataIngestion()
        df = ingestion.ingest_file(content, file.filename)
        
        # Generate session ID
        import uuid
        session_id = str(uuid.uuid4())[:8]
        
        # Store data
        data_store[session_id] = {
            "df": df,
            "filename": file.filename,
            "metadata": ingestion.metadata,
        }
        
        # Get preview
        preview = ingestion.get_preview(n_rows=10)
        
        return {
            "session_id": session_id,
            "filename": file.filename,
            "metadata": ingestion.metadata,
            "preview": preview,
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Data profiling endpoint
@app.get("/api/profile/{session_id}")
async def get_profile(session_id: str):
    """Get data profile for uploaded dataset"""
    if session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found. Please upload a file first.")
    
    try:
        df = data_store[session_id]["df"]
        profiler = DataProfiler(df)
        profile = profiler.generate_profile()
        
        return sanitize_for_json(profile)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Column profile endpoint
@app.get("/api/profile/{session_id}/column/{column_name}")
async def get_column_profile(session_id: str, column_name: str):
    """Get detailed profile for a specific column"""
    if session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[session_id]["df"]
        profiler = DataProfiler(df)
        return profiler.get_column_profile(column_name)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# PII detection endpoint
@app.get("/api/pii/{session_id}")
async def detect_pii(session_id: str):
    """Detect PII columns in the dataset"""
    if session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[session_id]["df"]
        masker = PIIMasker(df)
        return masker.get_pii_report()
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# PII masking endpoint
@app.post("/api/mask")
async def mask_pii(request: MaskingRequest):
    """Mask PII columns in the dataset"""
    if request.session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[request.session_id]["df"]
        masker = PIIMasker(df)
        
        if request.columns:
            masked_df = masker.mask_selected(request.columns, request.method)
        else:
            masked_df = masker.mask_all_pii(request.method)
        
        # Update stored data
        data_store[request.session_id]["df"] = masked_df
        
        return {
            "message": "PII masked successfully",
            "masked_columns": list(masker.pii_columns) if not request.columns else request.columns,
        }
    
    except Exception as e:
        print("NARRATIVE GENERATION ERROR:", repr(e))
        raise HTTPException(status_code=500, detail=str(e))


# Data cleaning endpoint
@app.post("/api/clean")
async def clean_data(request: CleaningRequest):
    """Clean the uploaded dataset"""
    if request.session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[request.session_id]["df"]
        cleaner = DataCleaner(df)
        cleaned_df = cleaner.clean_all(request.options)
        
        # Update stored data
        data_store[request.session_id]["df"] = cleaned_df
        
        return {
            "message": "Data cleaned successfully",
            "cleaning_log": cleaner.get_cleaning_log(),
            "rows_before": len(df),
            "rows_after": len(cleaned_df),
            "columns_before": len(df.columns),
            "columns_after": len(cleaned_df.columns),
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Chart recommendations endpoint
@app.get("/api/charts/recommend/{session_id}")
async def recommend_charts(session_id: str, max_charts: int = Query(default=5, le=10)):
    """Get chart recommendations for the dataset"""
    if session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[session_id]["df"]
        recommender = ChartRecommender(df)
        recommendations = recommender.recommend_charts(max_recommendations=max_charts)
        
        return sanitize_for_json({
            "session_id": session_id,
            "recommendations": recommendations,
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Generate chart endpoint
@app.post("/api/charts/generate")
async def generate_chart(request: ChartRequest):
    """Generate a specific chart"""
    if request.session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[request.session_id]["df"]
        recommender = ChartRecommender(df)
        
        chart_spec = recommender.generate_chart(
            chart_type=request.chart_type,
            columns=request.columns,
            title=request.title,
        )
        
        # Get summary stats for the chart
        stats = recommender.get_chart_summary_stats(request.columns)
        
        return sanitize_for_json({
            "chart_spec": chart_spec,
            "stats": stats,
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Generate narrative endpoint
@app.post("/api/narrative/generate")
async def generate_narrative(request: NarrativeRequest):
    """Generate a narrative for a chart"""
    if request.session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        df = data_store[request.session_id]["df"]
        recommender = ChartRecommender(df)
        stats = recommender.get_chart_summary_stats(request.columns)

        generator = NarrativeGenerator()
        evaluator = NarrativeEvaluator()

        result = generator.generate_narrative(
            chart_type=request.chart_type,
            columns=request.columns,
            stats=stats,
            title=request.title,
            refinement=request.refinement,
            custom_prompt=request.custom_prompt,
        )

        result["evaluation"] = evaluator.evaluate(result.get("narrative", ""))

        return sanitize_for_json(result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Refine narrative endpoint
@app.post("/api/narrative/refine")
async def refine_narrative(request: RefineNarrativeRequest):
    """Refine an existing narrative based on user instruction"""
    if request.session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")

    try:
        df = data_store[request.session_id]["df"]
        recommender = ChartRecommender(df)
        stats = recommender.get_chart_summary_stats(request.columns)

        generator = NarrativeGenerator()
        evaluator = NarrativeEvaluator()

        result = generator.refine_narrative(
            original_narrative=request.original_narrative,
            chart_type=request.chart_type,
            columns=request.columns,
            stats=stats,
            user_instruction=request.user_instruction,
        )

        result["evaluation"] = evaluator.evaluate(result.get("narrative", ""))

        return sanitize_for_json(result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Get data preview endpoint
@app.get("/api/data/{session_id}")
async def get_data_preview(session_id: str, rows: int = Query(default=20, le=100)):
    """Get a preview of the data"""
    if session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[session_id]["df"]
        preview_df = df.head(rows)
        
        # Convert to JSON-serializable format
        for col in preview_df.columns:
            if pd.api.types.is_datetime64_any_dtype(preview_df[col]):
                preview_df[col] = preview_df[col].astype(str)
        
        preview_payload = {
            "columns": preview_df.columns.tolist(),
            "data": preview_df.replace({pd.NA: "", float("inf"): "", float("-inf"): ""}).fillna("").to_dict(orient="records"),
            "total_rows": len(df),
            "preview_rows": len(preview_df),
        }
        return sanitize_for_json(preview_payload)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Get column types endpoint
@app.get("/api/types/{session_id}")
async def get_column_types(session_id: str):
    """Get detected column types"""
    if session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    try:
        df = data_store[session_id]["df"]
        detector = TypeDetector(df)
        types = detector.detect_all()
        summary = detector.get_summary()
        
        return sanitize_for_json ({
            "column_types": types,
            "summary": summary,
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Delete session endpoint
@app.delete("/api/session/{session_id}")
async def delete_session(session_id: str):
    """Delete a session and its data"""
    if session_id not in data_store:
        raise HTTPException(status_code=404, detail="Session not found")
    
    del data_store[session_id]
    return {"message": "Session deleted successfully"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
