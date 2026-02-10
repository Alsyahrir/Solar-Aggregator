#!/usr/bin/env python3
"""
test_library.py - Test the Solar Aggregator Library

Put this file in the solar_aggregator_lib folder and run:
    python test_library.py

Make sure your data files are accessible.
"""

# =============================================================================
# STEP 1: Import the library
# =============================================================================
from solar_aggregator import SolarAggregator, print_schema

# =============================================================================
# STEP 2: See the schema
# =============================================================================
print("=" * 60)
print("SCHEMA (what the library expects)")
print("=" * 60)
print_schema()

# =============================================================================
# STEP 3: Create aggregator and add your files
# =============================================================================
print("\n" + "=" * 60)
print("LOADING YOUR DATA")
print("=" * 60)

# Create the aggregator
agg = SolarAggregator(verbose=True)

# Add your files - CHANGE THESE PATHS to your actual files
# Example paths (update these!):
agg.add_file("2105_inv01_data.csv")
agg.add_file("2105_inv11_data.csv")
agg.add_file("2105_environment_1_data.csv")
agg.add_file("2105_irradiance_data.csv")

# =============================================================================
# STEP 4: Aggregate to daily
# =============================================================================
print("\n" + "=" * 60)
print("AGGREGATING")
print("=" * 60)

df_daily = agg.aggregate(freq="1D")

# =============================================================================
# STEP 5: View results
# =============================================================================
print("\n" + "=" * 60)
print("RESULTS")
print("=" * 60)

print("\nFirst 10 rows:")
print(df_daily.head(10))

print(agg.get_summary())

# =============================================================================
# STEP 6: Save to CSV
# =============================================================================
agg.save("my_daily_output.csv")
print("\n✓ Saved to: my_daily_output.csv")
