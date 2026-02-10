"""
Part 2: Column Detection

This module handles automatic detection of column mappings.
It looks at column names and tries to match them to the standard schema
using keywords. If auto-detection fails, it can generate prompts for
an LLM to help figure out the mappings.
"""

import json
import pandas as pd
from typing import Dict, List, Tuple, Any

from .schema import SCHEMA


def auto_detect_columns(df: pd.DataFrame) -> Tuple[Dict[str, str], str]:
    """
    Automatically detect which columns map to schema fields.
    
    This function looks at each column name and checks if it contains
    any keywords from the schema. It handles some special cases:
    - Energy columns must contain "kwh" but not "voltage" or "power_factor"
    - Ambient temp must explicitly contain "ambient" to avoid confusion
    - Irradiance takes GHI and skips DNI
    
    Returns a tuple of (mapping_dict, file_type) where mapping_dict maps
    source column names to schema field names.
    """
    mapping = {}
    file_type = "unknown"
    
    for column in df.columns:
        column_lower = column.lower()
        
        for field_name, field_def in SCHEMA.items():
            # Skip if already mapped
            if field_name in mapping.values():
                continue
            
            for keyword in field_def.keywords:
                if keyword in column_lower:
                    
                    # Special case: Energy columns
                    if field_name == "energy":
                        if any(x in column_lower for x in ['voltage', 'power_factor', 'pf', '_v_']):
                            continue
                        if 'kwh' in column_lower or 'kw_h' in column_lower:
                            mapping[column] = field_name
                            file_type = "inverter"
                            break
                    
                    # Special case: Ambient temperature
                    elif field_name == "ambient_temp":
                        if 'ambient' in column_lower:
                            mapping[column] = field_name
                            if file_type == "unknown":
                                file_type = "environment"
                            break
                    
                    # Special case: Irradiance (GHI only, skip DNI)
                    elif field_name == "irradiance":
                        if 'dni' in column_lower:
                            continue
                        mapping[column] = field_name
                        if file_type == "unknown":
                            file_type = "irradiance"
                        break
                    
                    # Default case: direct match
                    else:
                        mapping[column] = field_name
                        break
    
    return mapping, file_type


def generate_llm_prompt(df: pd.DataFrame, filename: str = "data.csv") -> str:
    """
    Generate a prompt for an LLM to suggest column mappings.
    
    Use this when auto-detection fails or when you want the LLM
    to verify the mappings. The prompt includes column names and
    sample values to help the LLM understand the data.
    """
    # Collect column info
    columns_info = []
    for col in df.columns:
        samples = df[col].dropna().head(3).tolist()
        columns_info.append({
            "column_name": col,
            "data_type": str(df[col].dtype),
            "sample_values": [str(v) for v in samples],
            "null_count": int(df[col].isna().sum())
        })
    
    prompt = f"""Analyze columns from "{filename}" and map to this schema:

STANDARD SCHEMA:
REQUIRED:
- timestamp: Date/time of measurement
- energy: Energy in kWh (not voltage, not power factor)

OPTIONAL:
- ambient_temp: Air temperature (must have "ambient" in name)
- irradiance: Solar irradiance GHI (not DNI)
- wind_speed: Wind speed
- module_temp: Panel temperature
- humidity: Relative humidity

SOURCE COLUMNS:
{json.dumps(columns_info, indent=2)}

RESPOND WITH ONLY THIS JSON:
{{
    "file_type": "inverter|environment|irradiance|unknown",
    "mapping": {{"source_column": "schema_field"}},
    "confidence": {{"source_column": "high|medium|low"}},
    "reasoning": {{"source_column": "explanation"}},
    "unmapped_columns": ["columns", "to", "ignore"],
    "suggested_source_id": "ID_FOR_THIS_SOURCE"
}}
"""
    return prompt


def parse_llm_response(response: str) -> Dict[str, Any]:
    """
    Parse the LLM's JSON response into a structured mapping.
    
    This handles common issues like markdown code blocks and
    text before or after the JSON.
    """
    text = response.strip()
    
    # Remove markdown code blocks
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        parts = text.split("```")
        if len(parts) >= 2:
            text = parts[1]
    
    # Find JSON object
    start_idx = text.find("{")
    end_idx = text.rfind("}") + 1
    
    if start_idx == -1 or end_idx == 0:
        raise ValueError("No JSON object found in LLM response")
    
    json_str = text[start_idx:end_idx]
    
    try:
        result = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}")
    
    # Ensure required keys exist
    result.setdefault("mapping", {})
    result.setdefault("confidence", {})
    result.setdefault("file_type", "unknown")
    result.setdefault("suggested_source_id", None)
    
    return result


def format_llm_result_for_review(result: Dict[str, Any]) -> str:
    """Format LLM mapping result for human review."""
    lines = [
        "=" * 60,
        "LLM MAPPING SUGGESTION",
        "=" * 60,
        f"\nFile Type: {result.get('file_type', 'unknown')}",
        f"Suggested ID: {result.get('suggested_source_id', 'N/A')}",
        "\nMAPPINGS:",
        "-" * 40
    ]
    
    mapping = result.get("mapping", {})
    confidence = result.get("confidence", {})
    reasoning = result.get("reasoning", {})
    
    for source_col, target_field in mapping.items():
        conf = confidence.get(source_col, "?")
        reason = reasoning.get(source_col, "")
        lines.append(f"\n  '{source_col}' -> '{target_field}'")
        lines.append(f"   Confidence: {conf}")
        if reason:
            lines.append(f"   Reason: {reason}")
    
    unmapped = result.get("unmapped_columns", [])
    if unmapped:
        lines.append("\nIGNORED:")
        for col in unmapped:
            lines.append(f"   - {col}")
    
    lines.append("\n" + "=" * 60)
    return "\n".join(lines)


if __name__ == "__main__":
    # Test with sample data
    test_df = pd.DataFrame({
        "measured_on": ["2024-01-01 10:00", "2024-01-01 11:00"],
        "inv_ac_output_kwh": [100.5, 150.2],
        "ambient_temp_c": [25.0, 26.5],
        "voltage_v": [220, 221]
    })
    
    mapping, file_type = auto_detect_columns(test_df)
    print(f"File type: {file_type}")
    print(f"Mapping: {mapping}")
