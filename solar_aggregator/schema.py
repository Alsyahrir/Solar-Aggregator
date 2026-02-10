"""
Part 1: Schema Definition

This module defines the standard schema for solar data, including
what fields we expect and how each should be aggregated.

The key insight is that different physical quantities need different
aggregation methods:
- Energy (kWh) must be summed because it accumulates over time
- Temperature must be averaged because it's an instantaneous measurement
"""

from dataclasses import dataclass
from typing import Dict, List
from enum import Enum


class AggregationMethod(Enum):
    """
    How to aggregate each type of variable.
    
    SUM is for cumulative quantities like energy.
    MEAN is for instantaneous measurements like temperature.
    """
    SUM = "sum"
    MEAN = "mean"
    COUNT = "count"


@dataclass
class SchemaField:
    """Definition of a single field in the standard schema."""
    name: str
    required: bool
    aggregation: AggregationMethod
    keywords: List[str]
    description: str
    unit: str = ""


# The standard schema that all input data gets mapped to
SCHEMA: Dict[str, SchemaField] = {
    
    "timestamp": SchemaField(
        name="timestamp",
        required=True,
        aggregation=AggregationMethod.MEAN,
        keywords=[
            "time", "date", "datetime", "timestamp",
            "measured", "measured_on", "recorded", "recorded_at"
        ],
        description="Date and time of measurement",
        unit="datetime"
    ),
    
    "source_id": SchemaField(
        name="source_id",
        required=True,
        aggregation=AggregationMethod.MEAN,
        keywords=[
            "id", "source", "plant", "site", 
            "inverter", "device", "station"
        ],
        description="Unique identifier for the data source",
        unit=""
    ),
    
    "energy": SchemaField(
        name="energy",
        required=True,
        aggregation=AggregationMethod.SUM,
        keywords=[
            "energy", "kwh", "kw_h", "kilo_watt_hour",
            "ac_output", "output_kwh", "generation", "production"
        ],
        description="Energy generated in the time period",
        unit="kWh"
    ),
    
    "ambient_temp": SchemaField(
        name="ambient_temp",
        required=False,
        aggregation=AggregationMethod.MEAN,
        keywords=[
            "ambient", "ambient_temp", "ambient_temperature",
            "air_temp", "air_temperature", "temp_ambient"
        ],
        description="Ambient air temperature",
        unit="°C"
    ),
    
    "irradiance": SchemaField(
        name="irradiance",
        required=False,
        aggregation=AggregationMethod.MEAN,
        keywords=[
            "irradiance", "ghi", "global_horizontal",
            "solar_radiation", "radiation", "insolation"
        ],
        description="Solar irradiance (GHI)",
        unit="W/m²"
    ),
    
    "wind_speed": SchemaField(
        name="wind_speed",
        required=False,
        aggregation=AggregationMethod.MEAN,
        keywords=["wind", "wind_speed", "windspeed"],
        description="Wind speed",
        unit="m/s"
    ),
    
    "module_temp": SchemaField(
        name="module_temp",
        required=False,
        aggregation=AggregationMethod.MEAN,
        keywords=["module_temp", "panel_temp", "cell_temp", "pv_temp"],
        description="PV module temperature",
        unit="°C"
    ),
    
    "humidity": SchemaField(
        name="humidity",
        required=False,
        aggregation=AggregationMethod.MEAN,
        keywords=["humidity", "relative_humidity", "rh"],
        description="Relative humidity",
        unit="%"
    ),
}


def get_aggregation_rules() -> Dict[str, str]:
    """
    Get the aggregation method for each numeric field.
    Returns a dictionary like {'energy': 'sum', 'ambient_temp': 'mean'}
    """
    return {
        name: field.aggregation.value
        for name, field in SCHEMA.items()
        if name not in ["timestamp", "source_id"]
    }


def get_required_fields() -> List[str]:
    """Get list of required field names."""
    return [name for name, field in SCHEMA.items() if field.required]


def get_optional_fields() -> List[str]:
    """Get list of optional field names."""
    return [name for name, field in SCHEMA.items() if not field.required]


def get_field_keywords(field_name: str) -> List[str]:
    """Get keywords for a specific field."""
    if field_name in SCHEMA:
        return SCHEMA[field_name].keywords
    return []


def print_schema():
    """Print the standard schema in a readable format."""
    print("=" * 70)
    print("SOLAR DATA AGGREGATOR - STANDARD SCHEMA")
    print("=" * 70)
    
    print("\nREQUIRED FIELDS:")
    print("-" * 40)
    for name, field in SCHEMA.items():
        if field.required:
            unit_str = f" ({field.unit})" if field.unit else ""
            agg_str = field.aggregation.value.upper()
            print(f"  {name}{unit_str}")
            print(f"    Aggregation: {agg_str}")
            print(f"    Description: {field.description}")
            print()
    
    print("OPTIONAL FIELDS:")
    print("-" * 40)
    for name, field in SCHEMA.items():
        if not field.required:
            unit_str = f" ({field.unit})" if field.unit else ""
            agg_str = field.aggregation.value.upper()
            print(f"  {name}{unit_str}")
            print(f"    Aggregation: {agg_str}")
            print(f"    Description: {field.description}")
            print()
    
    print("=" * 70)
    print("KEY INSIGHT: Energy must be SUMMED, Temperature must be AVERAGED")
    print("=" * 70)


if __name__ == "__main__":
    print_schema()
    print("\nAggregation rules:", get_aggregation_rules())
