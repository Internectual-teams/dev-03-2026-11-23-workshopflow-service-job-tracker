"""WorkshopFlow - Complaint Triage Module.

Converts customer complaints (mixing English and Tamil) into standard
job codes using AI few-shot prompting, with a keyword-based fallback engine.
"""

import csv
import json
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

try:
    from ai import ask
except ImportError:
    def ask(prompt: str) -> str:
        """Fallback ask function when external AI library is not available."""
        raise NotImplementedError("AI service not configured; using keyword fallback.")

# Directory paths
CURRENT_DIR = Path(__file__).resolve().parent
SAMPLE_DIR = CURRENT_DIR / "sample"
SHARED_DIR = CURRENT_DIR.parent / "shared"

# Configurable catalogue path (allows monkeypatching or explicit override)
CATALOGUE_PATH: Optional[Path] = None

# Keyword dictionary mapping terms/Tamil phrases to standard job codes
KEYWORD_MAPPINGS = [
    # BRAKES
    {
        "code": "BRK-PAD",
        "patterns": [
            r"front brake",
            r"brake.*sound",
            r"braking sound",
            r"brake pad",
            r"disc pad",
            r"sound.*varu[dt]hu.*brake",
            r"brake.*sound.*varu[dt]hu",
        ],
    },
    {
        "code": "BRK-ADJ",
        "patterns": [
            r"brake loose",
            r"brake adjust",
            r"brake adjustment",
            r"brake pidikala",
            r"brake tight",
            r"rear brake loose",
            r"brake lever",
        ],
    },
    {
        "code": "BRK-SHU",
        "patterns": [
            r"brake shoe",
            r"rear brake sound",
            r"drum brake",
        ],
    },
    # ENGINE
    {
        "code": "ENG-OIL",
        "patterns": [
            r"engine oil",
            r"oil change",
            r"oil maathanum",
            r"oil maathikanum",
            r"oil service",
            r"oil leak",
            r"black smoke",
        ],
    },
    {
        "code": "CRB-CLN",
        "patterns": [
            r"carburettor",
            r"carburetor",
            r"carb clean",
            r"jerking",
            r"vehicle missing",
            r"missing problem",
            r"petrol overflow",
        ],
    },
    {
        "code": "SPK-CLN",
        "patterns": [
            r"spark plug",
            r"plug clean",
            r"plug change",
            r"start aagala",
            r"start aagale",
            r"starting trouble",
            r"starting problem",
        ],
    },
    {
        "code": "ENG-TNG",
        "patterns": [
            r"pickup illa",
            r"pickup ille",
            r"pickup low",
            r"low pickup",
            r"engine heat",
            r"engine noise",
            r"engine sound",
            r"mileage illa",
            r"overheat",
            r"engine off aagudhu",
            r"off aagudhu",
        ],
    },
    {
        "code": "VAL-ADJ",
        "patterns": [
            r"tappet",
            r"valve sound",
            r"valve adjust",
            r"engine ticking",
        ],
    },
    # ELECTRICAL
    {
        "code": "ELE-HRN",
        "patterns": [
            r"horn",
            r"horn adikkala",
            r"horn adikkale",
            r"horn sound",
            r"horn.*sound.*varala",
            r"horn low",
            r"horn work panla",
        ],
    },
    {
        "code": "BAT-CHK",
        "patterns": [
            r"battery",
            r"battery down",
            r"battery weak",
            r"battery low",
            r"self start",
            r"self work",
            r"self.*velai seiyala",
        ],
    },
    {
        "code": "ELE-LGT",
        "patterns": [
            r"headlight",
            r"tail light",
            r"bulb",
            r"indicator",
            r"light eriyala",
            r"light dim",
        ],
    },
    {
        "code": "SLF-MTR",
        "patterns": [
            r"starter motor",
            r"self motor",
        ],
    },
    # TRANSMISSION
    {
        "code": "CHN-ADJ",
        "patterns": [
            r"chain loose",
            r"chain adjust",
            r"chain adjustment",
            r"chain sound",
            r"chain noise",
            r"chain loose aaga",
        ],
    },
    {
        "code": "CHN-LUB",
        "patterns": [
            r"chain clean",
            r"chain lube",
            r"chain lubrication",
            r"chain dry",
            r"chain rust",
        ],
    },
    {
        "code": "CLT-CBL",
        "patterns": [
            r"clutch cable",
            r"clutch wire",
            r"clutch cut",
            r"cable cut",
        ],
    },
    {
        "code": "CLT-PLT",
        "patterns": [
            r"clutch tight",
            r"clutch slip",
            r"clutch plate",
        ],
    },
    # GENERAL
    {
        "code": "TYR-PNC",
        "patterns": [
            r"puncture",
            r"puncher",
            r"kaathu pogudhu",
            r"kaathu pochu",
            r"flat tyre",
            r"flat tire",
            r"air leak",
        ],
    },
    {
        "code": "TYR-REP",
        "patterns": [
            r"tyre change",
            r"tyre replacement",
            r"tyre bald",
            r"new tyre",
        ],
    },
    {
        "code": "FLT-AIR",
        "patterns": [
            r"air filter",
            r"filter clean",
            r"filter change",
        ],
    },
    {
        "code": "WSH-GEN",
        "patterns": [
            r"water wash",
            r"foam wash",
            r"full wash",
            r"vehicle wash",
            r"washing",
        ],
    },
    # BODY
    {
        "code": "BDY-PNT",
        "patterns": [
            r"scratch",
            r"panel crack",
            r"body touch up",
            r"paint",
        ],
    },
    {
        "code": "MIR-FIX",
        "patterns": [
            r"mirror loose",
            r"mirror broken",
            r"side mirror",
            r"mirror fix",
        ],
    },
]


def load_catalogue(csv_path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """
    Load job codes catalogue from shared CSV or fallback sample CSV.
    Returns a dictionary mapping job_code -> {name, category, std_hours}.
    """
    candidates = []
    if csv_path:
        candidates.append(Path(csv_path))
    elif CATALOGUE_PATH:
        candidates.append(Path(CATALOGUE_PATH))

    candidates.extend([
        SHARED_DIR / "job_codes.csv",
        SAMPLE_DIR / "job_codes.csv",
    ])

    target_file = None
    for cand in candidates:
        if cand.is_file():
            target_file = cand
            break

    if not target_file:
        return {}

    catalogue = {}
    try:
        with target_file.open("r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                code = (row.get("code") or "").strip().upper()
                if code:
                    catalogue[code] = {
                        "name": (row.get("name") or "").strip(),
                        "category": (row.get("category") or "").strip().upper(),
                        "std_hours": float(row.get("std_hours") or 0.0),
                    }
    except (OSError, csv.Error, ValueError):
        return {}

    return catalogue


def _match_keywords(complaint_text: str, valid_codes: Set[str]) -> List[str]:
    """
    Match complaint text against known Tamil/English phrases and keywords.
    Returns a list of matched valid job codes.
    """
    text_lower = complaint_text.lower()
    matched_codes = []

    for entry in KEYWORD_MAPPINGS:
        code = entry["code"]
        if valid_codes and code not in valid_codes:
            continue

        for pattern in entry["patterns"]:
            if re.search(pattern, text_lower):
                if code not in matched_codes:
                    matched_codes.append(code)
                break

    return matched_codes


def _build_few_shot_prompt(complaint_text: str, catalogue: Dict[str, Dict[str, Any]]) -> str:
    """Build the few-shot prompt including catalogue and 4 bilingual examples."""
    cat_lines = []
    for code, info in sorted(catalogue.items()):
        cat_lines.append(f"- {code}: {info['name']} ({info['category']})")
    cat_text = "\n".join(cat_lines)

    return f"""You are a two-wheeler service job card triage expert for Ranga Two-Wheeler Care.
Convert customer complaints (often mixing English and Tamil) into standard job codes from the catalogue.

Catalogue:
{cat_text}

Few-shot examples:
Example 1:
Complaint: "front brake sound varudhu"
Output: {{"codes": ["BRK-PAD"], "confidence": 0.95}}

Example 2:
Complaint: "pickup illa, start aagala"
Output: {{"codes": ["ENG-TNG", "SPK-CLN"], "confidence": 0.90}}

Example 3:
Complaint: "chain loose and sound, engine oil change"
Output: {{"codes": ["CHN-ADJ", "ENG-OIL"], "confidence": 0.95}}

Example 4:
Complaint: "horn adikkala, battery down"
Output: {{"codes": ["ELE-HRN", "BAT-CHK"], "confidence": 0.92}}

Task:
Analyse the following complaint and return strictly a valid JSON object with keys "codes" (list of strings) and "confidence" (number between 0 and 1). Use ONLY codes from the catalogue.

Complaint: "{complaint_text}"
JSON:"""


def _parse_llm_json(response: str) -> Optional[Dict[str, Any]]:
    """Safely extract and parse JSON object from LLM response text."""
    if not isinstance(response, str):
        return None

    # Strip code block wrappers if present
    cleaned = response.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

    # Search for outer braces
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        return None

    try:
        data = json.loads(match.group(0))
        if isinstance(data, dict) and "codes" in data:
            return data
    except (json.JSONDecodeError, ValueError):
        return None

    return None


def triage(
    complaint_text: str,
    llm: Optional[Callable[[str], str]] = None,
    catalogue_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Triage a customer complaint string into standard job codes.

    Parameters:
        complaint_text: The customer's problem description (English or Tamil-English).
        llm: Optional callable function accepting a prompt string and returning text.
             Defaults to the `ask` function from the `ai` module.
        catalogue_path: Optional path to override job codes CSV location.

    Returns:
        Dictionary conforming to the contract:
        {"codes": [...], "confidence": 0.0 - 1.0, "method": "ai" | "keywords"}
    """
    if llm is None:
        llm = ask

    catalogue = load_catalogue(csv_path=catalogue_path)
    valid_codes = set(catalogue.keys())

    # Handle empty/non-string inputs
    if not complaint_text or not isinstance(complaint_text, str) or not complaint_text.strip():
        return {
            "codes": [],
            "confidence": 0.0,
            "method": "keywords",
        }

    # Attempt AI triage with few-shot prompt
    ai_codes: List[str] = []
    ai_confidence = 0.0

    try:
        prompt = _build_few_shot_prompt(complaint_text, catalogue)
        raw_response = llm(prompt)
        parsed = _parse_llm_json(raw_response)

        if parsed:
            raw_codes = parsed.get("codes", [])
            conf = parsed.get("confidence", 0.0)

            if isinstance(raw_codes, list):
                # Filter to ensure codes strictly exist in the catalogue
                for code in raw_codes:
                    if isinstance(code, str):
                        clean_code = code.strip().upper()
                        if (clean_code in valid_codes or not valid_codes) and clean_code not in ai_codes:
                            ai_codes.append(clean_code)

            try:
                ai_confidence = max(0.0, min(1.0, float(conf)))
            except (ValueError, TypeError):
                ai_confidence = 0.85 if ai_codes else 0.0

            if ai_codes:
                return {
                    "codes": ai_codes,
                    "confidence": round(ai_confidence, 2),
                    "method": "ai",
                }
    except Exception:
        # Fall through to keyword matching on any LLM or parsing error
        pass

    # Keyword fallback
    keyword_codes = _match_keywords(complaint_text, valid_codes)
    if keyword_codes:
        confidence = 0.85 if len(keyword_codes) > 1 else 0.80
        return {
            "codes": keyword_codes,
            "confidence": round(confidence, 2),
            "method": "keywords",
        }

    return {
        "codes": [],
        "confidence": 0.0,
        "method": "keywords",
    }


if __name__ == "__main__":
    print("Testing Complaint Triage Module:")
    print("1. 'front brake sound varudhu' ->", triage("front brake sound varudhu"))
    print("2. 'pickup illa, start aagala'  ->", triage("pickup illa, start aagala"))
    print("3. 'chain loose and sound'      ->", triage("chain loose and sound"))
    print("4. 'oil change & water wash'    ->", triage("engine oil change and water wash"))
