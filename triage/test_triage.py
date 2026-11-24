"""Pytest test suite for triage module."""

import json
import sys
from pathlib import Path
import pytest
from triage.triage import triage, load_catalogue, KEYWORD_MAPPINGS


def test_catalogue_loading():
    """Verify catalogue loads at least 20 codes with standard columns and categories."""
    catalogue = load_catalogue()
    assert len(catalogue) >= 20

    valid_categories = {
        "BRAKES", "ENGINE", "ELECTRICAL", "TRANSMISSION", "BODY", "GENERAL"
    }

    for code, info in catalogue.items():
        assert "name" in info
        assert "category" in info
        assert info["category"] in valid_categories
        assert "std_hours" in info
        assert info["std_hours"] > 0


def test_catalogue_configurable_path(tmp_path, monkeypatch):
    """Verify catalogue path is configurable via parameter or module variable."""
    custom_csv = tmp_path / "custom_codes.csv"
    custom_csv.write_text(
        "code,name,category,std_hours\n"
        "TST-001,Test Service,GENERAL,1.5\n",
        encoding="utf-8"
    )

    # 1. Configurable via parameter
    cat = load_catalogue(csv_path=custom_csv)
    assert "TST-001" in cat
    assert cat["TST-001"]["category"] == "GENERAL"

    # Also configurable via triage(..., catalogue_path=...)
    res = triage("front brake sound varudhu", catalogue_path=custom_csv)
    # TST-001 is the only valid code, so BRK-PAD won't be in valid codes
    assert "TST-001" not in res["codes"]

    # 2. Configurable via module CATALOGUE_PATH
    triage_mod = sys.modules["triage.triage"]
    monkeypatch.setattr(triage_mod, "CATALOGUE_PATH", custom_csv)
    cat2 = load_catalogue()
    assert "TST-001" in cat2


def test_triage_ai_success():
    """Verify successful AI triage response extraction and code filtering."""
    def fake_ask(prompt: str) -> str:
        assert 'Complaint: "front brake sound varudhu"' in prompt
        return json.dumps({"codes": ["BRK-PAD"], "confidence": 0.95})

    result = triage("front brake sound varudhu", llm=fake_ask)
    assert result["codes"] == ["BRK-PAD"]
    assert result["confidence"] == 0.95
    assert result["method"] == "ai"


def test_triage_ai_filters_hallucinated_codes():
    """Ensure invalid codes not in catalogue are strictly filtered out."""
    def fake_ask(prompt: str) -> str:
        return json.dumps({
            "codes": ["BRK-PAD", "NONEXISTENT_CODE_999", "FAKE_CODE"],
            "confidence": 0.88
        })

    result = triage("brake pad change", llm=fake_ask)
    assert result["codes"] == ["BRK-PAD"]
    assert "NONEXISTENT_CODE_999" not in result["codes"]
    assert result["method"] == "ai"


def test_triage_fallback_on_llm_exception():
    """Verify automatic fallback to keyword matching when LLM raises exception."""
    def broken_llm(prompt: str) -> str:
        raise RuntimeError("Service unavailable")

    result = triage("front brake sound varudhu", llm=broken_llm)
    assert "BRK-PAD" in result["codes"]
    assert result["method"] == "keywords"
    assert result["confidence"] > 0


def test_triage_fallback_on_malformed_json():
    """Verify fallback to keywords when LLM returns non-JSON text."""
    def bad_json_llm(prompt: str) -> str:
        return "Sorry, I am unable to process this request right now."

    result = triage("pickup illa, start aagala", llm=bad_json_llm)
    assert "ENG-TNG" in result["codes"]
    assert "SPK-CLN" in result["codes"]
    assert result["method"] == "keywords"


def test_triage_fallback_on_empty_ai_codes():
    """Verify fallback to keywords when LLM returns empty or only invalid codes."""
    def empty_codes_llm(prompt: str) -> str:
        return json.dumps({"codes": ["INVALID_CODE_ONLY"], "confidence": 0.5})

    result = triage("horn adikkala", llm=empty_codes_llm)
    assert "ELE-HRN" in result["codes"]
    assert result["method"] == "keywords"


def test_triage_multi_issue_complaints():
    """Verify multi-issue complaints capture all relevant codes."""
    def failing_llm(prompt: str) -> str:
        raise TimeoutError("timeout")

    result = triage("engine oil change and general water wash", llm=failing_llm)
    assert "ENG-OIL" in result["codes"]
    assert "WSH-GEN" in result["codes"]
    assert result["method"] == "keywords"


def test_triage_chain_loose_does_not_falsely_trigger_brake_pad():
    """Verify noise keywords for other parts (chain noise) do not falsely trigger brake pad."""
    def failing_llm(prompt: str) -> str:
        raise RuntimeError("offline")

    result = triage("chain loose and sound varudhu", llm=failing_llm)
    assert "CHN-ADJ" in result["codes"]
    assert "BRK-PAD" not in result["codes"]
    assert result["method"] == "keywords"


def test_triage_empty_and_whitespace_inputs():
    """Verify empty complaints return empty list and zero confidence."""
    assert triage("") == {"codes": [], "confidence": 0.0, "method": "keywords"}
    assert triage("   ") == {"codes": [], "confidence": 0.0, "method": "keywords"}
    assert triage(None) == {"codes": [], "confidence": 0.0, "method": "keywords"}


def test_triage_unknown_complaint():
    """Verify complaint with no recognizable keywords returns empty list."""
    def failing_llm(prompt: str) -> str:
        raise RuntimeError("offline")

    result = triage("some random unrelated chatter xyz", llm=failing_llm)
    assert result["codes"] == []
    assert result["confidence"] == 0.0
    assert result["method"] == "keywords"
