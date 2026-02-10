"""
Solar Data Aggregator Library

A Python library for aggregating solar data from multiple sources
with LLM-assisted schema detection.

Library Structure:
    solar_aggregator/
    ├── schema.py          - Part 1: Schema definitions
    ├── detection.py       - Part 2: Column detection
    ├── processing.py      - Part 3: Data processing pipeline
    ├── aggregator.py      - Part 4: Main SolarAggregator class
    ├── llm_integration.py - Part 5: LLM integration (Groq)
    └── visualization.py   - Part 6: Visualization functions

Quick Start:
    from solar_aggregator import SolarAggregator
    
    agg = SolarAggregator()
    agg.add_file("inverter1.csv")
    agg.add_file("weather.csv")
    df = agg.aggregate(freq="1D")
    agg.save("output.csv")

With LLM (Groq API):
    from solar_aggregator import LLMAnalyzer
    
    analyzer = LLMAnalyzer(api_key="your-groq-key")
    analyzer.add_file("inverter1.csv")
    analyzer.add_file("weather.csv")
    analyzer.analyze()
    agg = analyzer.create_aggregator()
    df = agg.aggregate(freq="1D")
"""

__version__ = "1.0.0"
__author__ = "Final Year Project"

# Main class
from .aggregator import SolarAggregator, quick_aggregate

# LLM Integration
from .llm_integration import (
    LLMAnalyzer,
    analyze_and_aggregate,
    get_prompt_for_manual_llm,
)

# Schema
from .schema import (
    SCHEMA,
    SchemaField,
    AggregationMethod,
    get_aggregation_rules,
    get_required_fields,
    get_optional_fields,
    print_schema,
)

# Detection
from .detection import (
    auto_detect_columns,
    generate_llm_prompt,
    parse_llm_response,
    format_llm_result_for_review,
)

# Processing
from .processing import (
    load_file,
    standardise_dataframe,
    merge_with_environment,
    align_timestamps,
    aggregate_to_period,
    validate_dataframe,
)

# Visualization
from .visualization import (
    plot_time_alignment,
    print_time_alignment_report,
    plot_energy_production,
    plot_data_quality,
)


__all__ = [
    # Main classes
    "SolarAggregator",
    "LLMAnalyzer",
    "quick_aggregate",
    "analyze_and_aggregate",
    
    # Schema
    "SCHEMA",
    "get_aggregation_rules",
    "print_schema",
    
    # Detection
    "auto_detect_columns",
    "generate_llm_prompt",
    
    # Processing
    "load_file",
    "standardise_dataframe",
    "merge_with_environment",
    "align_timestamps",
    "aggregate_to_period",
    
    # Visualization
    "plot_time_alignment",
    "print_time_alignment_report",
    "plot_energy_production",
    "plot_data_quality",
]
