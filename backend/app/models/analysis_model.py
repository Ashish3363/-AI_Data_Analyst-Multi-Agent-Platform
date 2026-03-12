"""
Analysis Model - Represents analysis results documents in MongoDB
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class CleaningSummary(BaseModel):
    duplicates_removed: int = 0
    missing_values_filled: Dict[str, int] = {}
    columns_fixed: List[str] = []
    outliers_handled: int = 0
    original_rows: int = 0
    cleaned_rows: int = 0


class EDAResults(BaseModel):
    summary_stats: Dict[str, Any] = {}
    correlations: Dict[str, Any] = {}
    value_counts: Dict[str, Any] = {}
    null_counts: Dict[str, int] = {}
    data_types: Dict[str, str] = {}


class AnalysisModel(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    dataset_id: str
    status: str = "pending"  # pending, running, completed, failed
    cleaning_summary: Optional[CleaningSummary] = None
    eda_results: Optional[EDAResults] = None
    insights: Optional[List[str]] = None
    charts: Optional[List[Dict[str, Any]]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}
