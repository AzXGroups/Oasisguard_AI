import yaml
from pathlib import Path
from typing import Dict
from .models import ThresholdEntry

def load_thresholds(path: str = "config/thresholds.yaml") -> Dict[str, ThresholdEntry]:
    """Load and validate the threshold registry."""
    root = Path(__file__).resolve().parent.parent.parent
    file_path = root / path
    
    if not file_path.exists():
        raise FileNotFoundError(f"Threshold registry not found at {file_path}")
        
    with open(file_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        
    registry = {}
    for item in data.get("thresholds", []):
        entry = ThresholdEntry(**item)
        registry[entry.key] = entry
        
    return registry
