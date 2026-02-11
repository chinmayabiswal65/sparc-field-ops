"""Pydantic models for Field Operations System."""

from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime


# ============================================================
# SOP Models
# ============================================================

class SOPDocument(BaseModel):
    """Standard Operating Procedure document."""
    id: str
    title: str
    region: str
    domain: str
    crop_or_forest_type: str
    category: str
    keywords: List[str]
    text: str


# ============================================================
# Field Note Models
# ============================================================

class FieldNoteRequest(BaseModel):
    """Request to create a field note with observation."""
    observation: str = Field(..., min_length=1, max_length=5000)
    region: str
    crop_type: str


class SOPMatch(BaseModel):
    """SOP match result with citation."""
    id: str
    title: str
    domain: str
    category: str
    region: str
    crop_or_forest_type: str
    relevance_score: float = Field(..., ge=0, le=100)
    evidence_snippet: str
    char_start: int = Field(..., ge=0)
    char_end: int = Field(..., ge=0)


class FieldNoteResponse(BaseModel):
    """Response containing matched SOPs."""
    note_id: str
    matches: List[SOPMatch]


# ============================================================
# Recommendation Models
# ============================================================

class Citation(BaseModel):
    """Citation linking recommendation to source text."""
    bullet_index: int = Field(..., ge=0)
    quoted_text: str
    source_char_range: List[int] = Field(..., min_length=2, max_length=2)
    confidence: str = Field(default="high", pattern="^(high|medium|low)$")


class RecommendationBullet(BaseModel):
    """Individual recommendation bullet point."""
    text: str
    char_start: int = Field(..., ge=0)
    char_end: int = Field(..., ge=0)


class RecommendationResponse(BaseModel):
    """Response containing recommendations with citations."""
    recommendation_id: str
    doc_id: str
    bullets: List[RecommendationBullet]
    citations: List[Citation]
    fallback_used: bool = False
    generated_at: str


# ============================================================
# SOP List Models
# ============================================================

class SOPListItem(BaseModel):
    """Abbreviated SOP for list views."""
    id: str
    title: str
    region: str
    domain: str
    category: str
    crop_or_forest_type: str
    keywords: List[str]


class FiltersAvailable(BaseModel):
    """Available filter values."""
    regions: List[str]
    domains: List[str]
    categories: List[str]
    crop_types: List[str]


class SOPListResponse(BaseModel):
    """Response for SOP listing."""
    total: int
    sops: List[SOPListItem]
    filters_available: FiltersAvailable


# ============================================================
# Map State Models
# ============================================================

class Coordinates(BaseModel):
    """Geographic coordinates."""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class LastObservation(BaseModel):
    """Most recent field observation."""
    note_id: str
    observation: str
    timestamp: str
    matched_sops: int


class ActiveRecommendation(BaseModel):
    """Active recommendation for a plot."""
    recommendation_id: str
    doc_id: str
    doc_title: str
    bullets_count: int
    generated_at: str


class PlotData(BaseModel):
    """Agricultural or forestry plot data."""
    plot_id: str
    name: str
    region: str
    crop_type: str
    coordinates: Coordinates
    hectares: float
    last_observation: Optional[LastObservation] = None
    active_recommendation: Optional[ActiveRecommendation] = None


class MapStateResponse(BaseModel):
    """Response for map state."""
    plots: List[PlotData]
