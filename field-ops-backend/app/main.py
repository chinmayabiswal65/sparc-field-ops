"""FastAPI main application for Field Operations System."""

import logging
import uuid
from typing import Optional, Dict
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.models import (
    FieldNoteRequest,
    FieldNoteResponse,
    SOPMatch,
    RecommendationResponse,
    SOPListResponse,
    SOPListItem,
    FiltersAvailable,
    MapStateResponse,
    PlotData,
    Coordinates,
    LastObservation,
    ActiveRecommendation
)
from app.vector_store import vector_store
from app.recommender import recommender

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# In-memory storage
field_notes: Dict[str, dict] = {}
recommendations_store: Dict[str, RecommendationResponse] = {}
plots_store: Dict[str, PlotData] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("Starting Field Operations System...")
    
    # Initialize vector store
    try:
        vector_store.initialize()
        if vector_store.mock_mode:
            logger.warning("⚠️  Running in MOCK MODE - Configure Azure OpenAI credentials for full functionality")
        logger.info("Vector store initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize vector store: {e}")
        raise
    
    # Initialize mock plot data
    _initialize_mock_plots()
    
    yield
    
    # Cleanup
    logger.info("Shutting down...")


def _initialize_mock_plots():
    """Initialize mock plot data for map visualization."""
    mock_plots = [
        PlotData(
            plot_id="PLOT-001",
            name="North Pine Forest",
            region="India",
            crop_type="Pine plantation",
            coordinates=Coordinates(latitude=28.6139, longitude=77.2090),
            hectares=45.5
        ),
        PlotData(
            plot_id="PLOT-002",
            name="East Wheat Field",
            region="India",
            crop_type="Wheat",
            coordinates=Coordinates(latitude=28.7041, longitude=77.1025),
            hectares=32.0
        ),
        PlotData(
            plot_id="PLOT-003",
            name="South Rice Paddy",
            region="India",
            crop_type="Rice",
            coordinates=Coordinates(latitude=28.5355, longitude=77.3910),
            hectares=28.3
        )
    ]
    
    for plot in mock_plots:
        plots_store[plot.plot_id] = plot


# Create FastAPI app
app = FastAPI(
    title="Field Operations System API",
    description="Backend for agricultural field operations with Azure OpenAI integration",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ENDPOINTS
# ============================================================

@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "Field Operations System",
        "version": "1.0.0",
        "sops_loaded": len(vector_store.get_all_sops())
    }


@app.post("/field-note", response_model=FieldNoteResponse)
async def create_field_note(request: FieldNoteRequest):
    """
    Create a field note and find matching SOPs.
    
    Generates embeddings for the observation, searches for similar SOPs
    filtered by region and crop type, and returns top matches with
    validated evidence snippets.
    """
    try:
        logger.info(f"Processing field note: region={request.region}, crop_type={request.crop_type}")
        
        # Search for matching SOPs
        results = vector_store.search(
            query=request.observation,
            region=request.region,
            crop_type=request.crop_type,
            top_k=settings.max_sop_matches
        )
        
        if not results:
            logger.warning("No matching SOPs found")
            return FieldNoteResponse(
                note_id=str(uuid.uuid4()),
                matches=[]
            )
        
        # Extract evidence snippets
        matches = []
        for sop, similarity in results:
            # Extract snippet from SOP text (first 200 chars or first sentence)
            text = sop.text.strip()
            snippet_end = min(200, len(text))
            
            # Try to end at sentence boundary
            sentence_match = text[:snippet_end].rfind('.')
            if sentence_match > 50:
                snippet_end = sentence_match + 1
            
            evidence_snippet = text[:snippet_end].strip()
            
            # Validate snippet
            if text[:len(evidence_snippet)] != evidence_snippet:
                logger.error(f"Snippet validation failed for {sop.id}")
                continue
            
            # Scale similarity to 0-100
            relevance_score = round(similarity * 100, 2)
            
            matches.append(SOPMatch(
                id=sop.id,
                title=sop.title,
                domain=sop.domain,
                category=sop.category,
                region=sop.region,
                crop_or_forest_type=sop.crop_or_forest_type,
                relevance_score=relevance_score,
                evidence_snippet=evidence_snippet,
                char_start=0,
                char_end=len(evidence_snippet)
            ))
        
        # Generate note ID
        note_id = str(uuid.uuid4())
        
        # Store field note
        field_notes[note_id] = {
            "observation": request.observation,
            "region": request.region,
            "crop_type": request.crop_type,
            "matches": [m.dict() for m in matches]
        }
        
        logger.info(f"Created field note {note_id} with {len(matches)} matches")
        
        return FieldNoteResponse(
            note_id=note_id,
            matches=matches
        )
    
    except Exception as e:
        logger.error(f"Error creating field note: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/recommendation", response_model=RecommendationResponse)
async def get_recommendation(
    note_id: str = Query(..., description="Field note ID"),
    doc_id: str = Query(..., description="SOP document ID")
):
    """
    Generate actionable recommendations from a selected SOP.
    
    Retrieves the field note and SOP, generates recommendations using
    Azure OpenAI, and validates all citations against the source text.
    Falls back to sentence extraction if LLM fails.
    """
    try:
        logger.info(f"Generating recommendation for note={note_id}, doc={doc_id}")
        
        # Retrieve field note
        if note_id not in field_notes:
            raise HTTPException(status_code=404, detail=f"Field note {note_id} not found")
        
        note_data = field_notes[note_id]
        observation = note_data["observation"]
        
        # Retrieve SOP
        sop = vector_store.get_sop_by_id(doc_id)
        if not sop:
            raise HTTPException(status_code=404, detail=f"SOP {doc_id} not found")
        
        # Generate recommendation ID
        rec_id = str(uuid.uuid4())
        
        # Generate recommendations with validated citations
        response = await recommender.generate_recommendations(
            observation=observation,
            sop=sop,
            recommendation_id=rec_id
        )
        
        # Store recommendation
        recommendations_store[rec_id] = response
        
        # Update plot with recommendation (if plot_id provided in future)
        # For now, update the first matching plot
        for plot_id, plot in plots_store.items():
            if plot.region == note_data["region"] and plot.crop_type == note_data["crop_type"]:
                plot.last_observation = LastObservation(
                    note_id=note_id,
                    observation=observation[:100] + "..." if len(observation) > 100 else observation,
                    timestamp=response.generated_at,
                    matched_sops=len(note_data["matches"])
                )
                plot.active_recommendation = ActiveRecommendation(
                    recommendation_id=rec_id,
                    doc_id=doc_id,
                    doc_title=sop.title,
                    bullets_count=len(response.bullets),
                    generated_at=response.generated_at
                )
                break
        
        logger.info(f"Generated recommendation {rec_id} with {len(response.bullets)} bullets")
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating recommendation: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sops", response_model=SOPListResponse)
async def list_sops(
    region: Optional[str] = Query(None, description="Filter by region"),
    domain: Optional[str] = Query(None, description="Filter by domain"),
    category: Optional[str] = Query(None, description="Filter by category"),
    crop_type: Optional[str] = Query(None, description="Filter by crop/forest type"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of results")
):
    """
    List SOPs with optional filters.
    
    Returns paginated SOP list with available filter values.
    """
    try:
        # Get all SOPs
        all_sops = vector_store.get_all_sops()
        
        # Apply filters
        filtered_sops = []
        for sop in all_sops:
            matches = True
            
            if region and sop.region.lower() != region.lower():
                matches = False
            if domain and sop.domain.lower() != domain.lower():
                matches = False
            if category and sop.category.lower() != category.lower():
                matches = False
            if crop_type and sop.crop_or_forest_type.lower() != crop_type.lower():
                matches = False
            
            if matches:
                filtered_sops.append(sop)
        
        # Apply limit
        result_sops = filtered_sops[:limit]
        
        # Convert to list items
        sop_items = [
            SOPListItem(
                id=sop.id,
                title=sop.title,
                region=sop.region,
                domain=sop.domain,
                category=sop.category,
                crop_or_forest_type=sop.crop_or_forest_type,
                keywords=sop.keywords
            )
            for sop in result_sops
        ]
        
        # Get available filters
        unique_values = vector_store.get_unique_values()
        filters = FiltersAvailable(**unique_values)
        
        logger.info(f"Listed {len(sop_items)} SOPs (filtered from {len(all_sops)})")
        
        return SOPListResponse(
            total=len(filtered_sops),
            sops=sop_items,
            filters_available=filters
        )
    
    except Exception as e:
        logger.error(f"Error listing SOPs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/map-state", response_model=MapStateResponse)
async def get_map_state(
    plot_id: Optional[str] = Query(None, description="Filter by specific plot ID")
):
    """
    Get geographic plot data for map visualization.
    
    Returns mock plot data with coordinates, observations, and recommendations.
    """
    try:
        if plot_id:
            if plot_id not in plots_store:
                raise HTTPException(status_code=404, detail=f"Plot {plot_id} not found")
            plots = [plots_store[plot_id]]
        else:
            plots = list(plots_store.values())
        
        logger.info(f"Retrieved {len(plots)} plots for map state")
        
        return MapStateResponse(plots=plots)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting map state: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
