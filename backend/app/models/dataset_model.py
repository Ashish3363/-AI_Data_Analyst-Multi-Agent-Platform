"""
Dataset Model - Represents uploaded dataset documents in MongoDB
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class DatasetModel(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    filename: str
    upload_timestamp: datetime = Field(default_factory=datetime.utcnow)
    file_path: str
    num_rows: Optional[int] = None
    num_cols: Optional[int] = None
    columns: Optional[list] = None

    class Config:
        populate_by_name = True
        json_encoders = {datetime: lambda v: v.isoformat()}


class DatasetResponse(BaseModel):
    dataset_id: str
    filename: str
    upload_timestamp: str
    num_rows: Optional[int] = None
    num_cols: Optional[int] = None
    columns: Optional[list] = None
    message: str = "Dataset uploaded successfully"
