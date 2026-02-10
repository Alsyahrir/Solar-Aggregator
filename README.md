# Solar Data Aggregator Library

A Python library for aggregating solar data from multiple sources with LLM-assisted schema detection.

## Library Structure

```
solar_aggregator/
├── schema.py          - Part 1: Schema definitions
├── detection.py       - Part 2: Column detection
├── processing.py      - Part 3: Data processing pipeline
├── aggregator.py      - Part 4: Main SolarAggregator class
├── llm_integration.py - Part 5: LLM integration (Groq)
└── visualization.py   - Part 6: Visualization functions
```

## Quick Start

```python
from solar_aggregator import SolarAggregator

agg = SolarAggregator()
agg.add_file("inverter1.csv")
agg.add_file("inverter2.csv")
agg.add_file("weather.csv")
df = agg.aggregate(freq="1D")
agg.save("output.csv")
```

## With LLM (Groq API)

```python
from solar_aggregator import LLMAnalyzer

analyzer = LLMAnalyzer(api_key="your-groq-key")
analyzer.add_file("inverter1.csv")
analyzer.add_file("weather.csv")
analyzer.analyze()

agg = analyzer.create_aggregator()
df = agg.aggregate(freq="1D")
```

## Time Alignment Visualization

```python
from solar_aggregator import plot_time_alignment

plot_time_alignment([
    "inverter1.csv",
    "inverter2.csv",
    "weather.csv",
], output_file="alignment.png")
```

## Aggregation Rules

| Field | Aggregation | Reason |
|-------|-------------|--------|
| energy | SUM | Energy accumulates over time |
| ambient_temp | MEAN | Temperature is instantaneous |
| irradiance | MEAN | Irradiance is instantaneous |
| wind_speed | MEAN | Wind speed is instantaneous |

## Installation

```bash
pip install pandas
pip install groq        # For LLM features
pip install matplotlib  # For visualization
```

## Dependencies

- pandas (required)
- groq (optional, for LLM features)
- matplotlib (optional, for visualization)
