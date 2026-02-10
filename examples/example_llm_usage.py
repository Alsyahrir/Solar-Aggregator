"""
Example: LLM-Powered Analysis (Groq)

This example shows how to use the LLM analyzer for automatic
column detection using the Groq API.

Setup:
1. Get API key from https://console.groq.com
2. Install: pip install groq pandas
3. Update API_KEY below
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from solar_aggregator import LLMAnalyzer, print_schema


def main():
    # Put your Groq API key here
    API_KEY = "YOUR_GROQ_API_KEY_HERE"
    
    # Or use environment variable
    if API_KEY == "YOUR_GROQ_API_KEY_HERE":
        API_KEY = os.environ.get("GROQ_API_KEY")
    
    if not API_KEY:
        print("=" * 60)
        print("ERROR: No API key provided!")
        print("=" * 60)
        print("\n1. Get API key from: https://console.groq.com")
        print('2. Edit this file and set API_KEY = "your-key"')
        return
    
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
        print("No data files found. Update the paths.")
        return
    
    # Show schema
    print("=" * 70)
    print("SCHEMA")
    print("=" * 70)
    print_schema()
    
    # Create analyzer and add files
    print("\n" + "=" * 70)
    print("SCANNING FILES")
    print("=" * 70)
    
    analyzer = LLMAnalyzer(api_key=API_KEY)
    
    for filepath in existing_files:
        analyzer.add_file(filepath)
    
    # Analyze with LLM
    print("\n" + "=" * 70)
    print("LLM ANALYSIS")
    print("=" * 70)
    
    result = analyzer.analyze()
    print(analyzer.get_analysis_summary())
    
    # Create aggregator from analysis
    print("\n" + "=" * 70)
    print("CREATING AGGREGATOR")
    print("=" * 70)
    
    agg = analyzer.create_aggregator()
    
    # Aggregate
    print("\n" + "=" * 70)
    print("AGGREGATING")
    print("=" * 70)
    
    df_daily = agg.aggregate(freq="1D")
    
    print("\nFirst 10 rows:")
    print(df_daily.head(10).to_string())
    
    print(agg.get_summary())
    
    # Save
    os.makedirs("outputs", exist_ok=True)
    agg.save("outputs/llm_daily_aggregated.csv")
    
    print("\nDone!")


if __name__ == "__main__":
    main()
