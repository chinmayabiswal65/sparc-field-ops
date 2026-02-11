"""
Test citation validation logic.
Run with: pytest test_validation.py
"""

def validate_citation(sop_text: str, quoted_text: str, start: int, end: int) -> bool:
    """Validate that citation matches exact substring in SOP text."""
    # Boundary check
    if start < 0 or end > len(sop_text) or start >= end:
        return False
    
    # Extract actual text at position
    actual_text = sop_text[start:end]
    
    # Exact match check
    if actual_text != quoted_text:
        return False
    
    # Length check
    if len(quoted_text) != (end - start):
        return False
    
    return True


def test_valid_citation():
    """Test valid citation."""
    sop_text = "Safety First: Before entering any storm-damaged area, ensure all personnel are wearing appropriate PPE."
    quoted = "Before entering any storm-damaged area"
    start = 14
    end = 53
    
    assert validate_citation(sop_text, quoted, start, end) == True


def test_invalid_boundaries():
    """Test invalid boundaries."""
    sop_text = "Sample text"
    quoted = "Sample"
    
    # Negative start
    assert validate_citation(sop_text, quoted, -1, 6) == False
    
    # End beyond text length
    assert validate_citation(sop_text, quoted, 0, 100) == False
    
    # Start >= end
    assert validate_citation(sop_text, quoted, 5, 5) == False


def test_mismatched_text():
    """Test mismatched text."""
    sop_text = "Original text here"
    quoted = "Different text"
    start = 0
    end = 14
    
    assert validate_citation(sop_text, quoted, start, end) == False


def test_length_mismatch():
    """Test length mismatch."""
    sop_text = "Sample text"
    quoted = "Sample"
    start = 0
    end = 8  # Wrong end position
    
    assert validate_citation(sop_text, quoted, start, end) == False


if __name__ == "__main__":
    test_valid_citation()
    test_invalid_boundaries()
    test_mismatched_text()
    test_length_mismatch()
    print("✅ All validation tests passed!")
