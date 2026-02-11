"""Test recommendation generation directly."""

import asyncio
import sys
from app.vector_store import vector_store
from app.recommender import recommender

async def test_recommendation():
    """Test the recommendation generation process."""
    
    # Initialize vector store
    print("Initializing vector store...")
    vector_store.initialize()
    print(f"Loaded {len(vector_store.get_all_sops())} SOPs")
    print()
    
    # Get a specific SOP
    sop = vector_store.get_sop_by_id("SOP-0633")
    if not sop:
        print("❌ SOP-0633 not found")
        return
    
    print(f"Testing with SOP: {sop.id} - {sop.title}")
    print(f"SOP text length: {len(sop.text)} characters")
    print()
    
    # Test recommendation generation
    observation = "High canopy closure observed with spacing issues"
    print(f"Observation: {observation}")
    print()
    
    print("Generating recommendations...")
    try:
        response = await recommender.generate_recommendations(
            observation=observation,
            sop=sop,
            recommendation_id="test-123"
        )
        
        print("✅ Recommendation generated!")
        print(f"Fallback used: {response.fallback_used}")
        print(f"Number of bullets: {len(response.bullets)}")
        print()
        
        if response.fallback_used:
            print("⚠️  FALLBACK WAS USED - LLM generation failed")
            print("This means the Azure OpenAI call failed or timed out")
        else:
            print("✅ LLM generation successful!")
        
        print("\nBullets:")
        for i, bullet in enumerate(response.bullets, 1):
            print(f"{i}. {bullet.text[:100]}...")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_recommendation())
