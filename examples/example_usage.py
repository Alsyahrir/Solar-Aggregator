"""
Example: Basic Usage (Auto-detection)

This example shows how to use the library with automatic column detection.
No API key required.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from solar_aggregator import SolarAggregator, print_schema


def main():
    # Your data files (update these paths)
    data_files = [
        "OEDI/2105_inv01_data.csv",
        "OEDI/2105_inv11_data.csv",
        "OEDI/2105_environment_1_data.csv",
        "OEDI/2105_environment_2_data.csv",
        "OEDI/2105_irradiance_data.csv",
    ]
    
    # Filter to existing files
    existing_files = [f for f in data_files if os.path.exists(f)]
    
    if not existing_files:
        print("No data files found. Update the paths in data_files list.")
        print("\nExample usage:")
        print("  agg = SolarAggregator()")
        print('  agg.add_file("your_inverter.csv")')
        print('  agg.add_file("your_weather.csv")')
        print('  df = agg.aggregate(freq="1D")')
        return
    
    # Show the schema
    print("=" * 70)
    print("SCHEMA")
    print("=" * 70)
    print_schema()
    
    # Create aggregator and add files
    print("\n" + "=" * 70)
    print("LOADING FILES")
    print("=" * 70)
    
    agg = SolarAggregator(verbose=True)
    
    for filepath in existing_files:
        agg.add_file(filepath)
    
    # Aggregate to daily
    print("\n" + "=" * 70)
    print("AGGREGATING")
    print("=" * 70)
    
    df_daily = agg.aggregate(freq='1D')
    
    # Show results
    print("\n" + "=" * 70)
    print("RESULTS")
    print("=" * 70)
    
    print("\nFirst 10 rows:")
    print(df_daily.head(10).to_string())
    
    print(agg.get_summary())
    
    # Save
    os.makedirs("outputs", exist_ok=True)
    agg.save("outputs/daily_aggregated.csv")
    
    print("\nDone!")


if __name__ == "__main__":
    main()
