"""
Part 4: Main Aggregator Class

This module provides the SolarAggregator class, which is the main
interface for users. It ties together all the processing functions
into a simple workflow: add files, aggregate, save.
"""

import os
import pandas as pd
from typing import Dict, List, Optional, Tuple

from .schema import SCHEMA, get_aggregation_rules, print_schema
from .detection import (
    auto_detect_columns,
    generate_llm_prompt,
    parse_llm_response,
    format_llm_result_for_review
)
from .processing import (
    load_file,
    standardise_dataframe,
    merge_with_environment,
    align_timestamps,
    aggregate_to_period,
    validate_dataframe
)


class SolarAggregator:
    """
    Main class for solar data aggregation.
    
    Basic usage:
        agg = SolarAggregator()
        agg.add_file("inverter1.csv")
        agg.add_file("inverter2.csv")
        agg.add_file("weather.csv")
        df = agg.aggregate(freq="1D")
        agg.save("output.csv")
    """
    
    def __init__(self, verbose: bool = True):
        """
        Initialize the aggregator.
        
        Set verbose=False to suppress progress messages.
        """
        self.verbose = verbose
        
        # Data storage
        self._inverter_data: List[pd.DataFrame] = []
        self._environment_data: List[pd.DataFrame] = []
        self._irradiance_data: Optional[pd.DataFrame] = None
        
        # Tracking
        self._files_loaded: List[str] = []
        self._mappings: Dict[str, Dict] = {}
        
        # Cached results
        self._merged_df: Optional[pd.DataFrame] = None
        self._aligned_df: Optional[pd.DataFrame] = None
        self._aggregated_df: Optional[pd.DataFrame] = None
    
    def _log(self, msg: str):
        """Print if verbose mode is on."""
        if self.verbose:
            print(msg)
    
    def _clear_cache(self):
        """Clear cached results when new data is added."""
        self._merged_df = None
        self._aligned_df = None
        self._aggregated_df = None
    
    def add_file(
        self,
        filepath: str,
        source_id: Optional[str] = None,
        mapping: Optional[Dict[str, str]] = None
    ) -> 'SolarAggregator':
        """
        Add a data file to the aggregator.
        
        The file is loaded and columns are mapped to the standard schema.
        If no mapping is provided, auto-detection is used.
        
        Returns self for method chaining.
        """
        filename = os.path.basename(filepath)
        self._log(f"\nAdding: {filename}")
        self._log("-" * 50)
        
        # Load
        df = load_file(filepath)
        self._log(f"  Rows: {len(df):,}")
        
        # Auto-detect if no mapping provided
        if mapping is None:
            mapping, file_type = auto_detect_columns(df)
            self._log(f"  Auto-detected type: {file_type}")
        else:
            file_type = "unknown"
        
        self._log(f"  Mapping: {mapping}")
        
        # Generate source_id if not provided
        if source_id is None:
            source_id = filename.replace(".csv", "").replace("_data", "").upper()
        
        # Standardise
        df_std = standardise_dataframe(df, mapping, source_id)
        self._log(f"  Columns: {list(df_std.columns)}")
        
        # Store by type
        self._store_data(df_std, file_type)
        
        # Track
        self._files_loaded.append(filename)
        self._mappings[filename] = mapping
        
        # Clear cache
        self._clear_cache()
        
        return self
    
    def add_file_with_llm_mapping(
        self,
        filepath: str,
        llm_response: str,
        source_id: Optional[str] = None
    ) -> 'SolarAggregator':
        """
        Add a file using an LLM-generated mapping.
        
        Use this when auto-detection doesn't work well for a file.
        """
        result = parse_llm_response(llm_response)
        
        if self.verbose:
            print(format_llm_result_for_review(result))
        
        return self.add_file(
            filepath,
            source_id=source_id or result.get("suggested_source_id"),
            mapping=result.get("mapping", {})
        )
    
    def _store_data(self, df: pd.DataFrame, file_type: str):
        """Store DataFrame in the appropriate category."""
        has_energy = 'energy' in df.columns
        has_temp = 'ambient_temp' in df.columns
        has_irr = 'irradiance' in df.columns
        has_wind = 'wind_speed' in df.columns
        has_humidity = 'humidity' in df.columns
        
        # Inverter data (has energy)
        if file_type == "inverter" or has_energy:
            self._inverter_data.append(df)
            self._log(f"  Stored as: INVERTER")
        
        # Irradiance data
        elif file_type == "irradiance" or (has_irr and not has_energy):
            self._irradiance_data = df
            self._log(f"  Stored as: IRRADIANCE")
        
        # Environment data (temp, wind, humidity)
        elif file_type == "environment" or has_temp or has_wind or has_humidity:
            self._environment_data.append(df)
            self._log(f"  Stored as: ENVIRONMENT (file {len(self._environment_data)})")
        
        # Default
        elif has_energy:
            self._inverter_data.append(df)
            self._log(f"  Stored as: INVERTER (default)")
        else:
            self._environment_data.append(df)
            self._log(f"  Stored as: ENVIRONMENT (default)")
    
    def get_llm_prompt(self, filepath: str) -> str:
        """
        Generate an LLM prompt for a data file.
        
        Use this to get a prompt you can send to an LLM for help
        with column mapping.
        """
        df = load_file(filepath)
        return generate_llm_prompt(df.head(20), os.path.basename(filepath))
    
    def aggregate(
        self,
        freq: str = '1D',
        align_freq: str = '15min'
    ) -> pd.DataFrame:
        """
        Run the full aggregation pipeline.
        
        Steps:
        1. Merge inverter data with environment and irradiance data
        2. Align timestamps to a regular grid
        3. Aggregate to the target frequency using SUM/MEAN rules
        
        Common frequencies: '1D' (daily), '1W' (weekly), '1h' (hourly)
        """
        if not self._inverter_data:
            raise ValueError("No inverter data. Add files with add_file() first.")
        
        self._log("\n" + "=" * 60)
        self._log("AGGREGATION PIPELINE")
        self._log("=" * 60)
        
        # Step 1: Merge
        self._log("\nStep 1: MERGING")
        self._log("-" * 40)
        
        merged_list = []
        for inv_df in self._inverter_data:
            source = inv_df['source_id'].iloc[0] if len(inv_df) > 0 else "?"
            
            merged = merge_with_environment(
                inv_df,
                self._environment_data if self._environment_data else None,
                self._irradiance_data
            )
            merged_list.append(merged)
            
            # Log match rates
            for col in ['ambient_temp', 'wind_speed', 'humidity', 'irradiance']:
                if col in merged.columns:
                    pct = merged[col].notna().mean() * 100
                    self._log(f"  {source}: {pct:.1f}% {col} matched")
        
        self._merged_df = pd.concat(merged_list, ignore_index=True)
        self._merged_df = self._merged_df.sort_values(['timestamp', 'source_id'])
        self._log(f"  Total: {len(self._merged_df):,} rows")
        
        # Step 2: Align
        self._log(f"\nStep 2: ALIGNING to {align_freq}")
        self._log("-" * 40)
        
        self._aligned_df = align_timestamps(self._merged_df, freq=align_freq)
        self._log(f"  Before: {len(self._merged_df):,}")
        self._log(f"  After: {len(self._aligned_df):,}")
        
        # Step 3: Aggregate
        self._log(f"\nStep 3: AGGREGATING to {freq}")
        self._log("-" * 40)
        
        rules = get_aggregation_rules()
        self._log("  Rules:")
        for field, rule in rules.items():
            if field in self._aligned_df.columns:
                self._log(f"    {field}: {rule.upper()}")
        
        self._aggregated_df = aggregate_to_period(self._aligned_df, freq=freq)
        self._log(f"  Output: {len(self._aggregated_df):,} rows")
        
        return self._aggregated_df
    
    def save(self, filepath: str, data: str = "aggregated"):
        """
        Save data to a CSV file.
        
        The data parameter can be "aggregated", "aligned", or "merged".
        """
        if data == "aggregated":
            if self._aggregated_df is None:
                self.aggregate()
            df = self._aggregated_df
        elif data == "aligned":
            df = self._aligned_df
        elif data == "merged":
            df = self._merged_df
        else:
            raise ValueError(f"Unknown data type: {data}")
        
        if df is None:
            raise ValueError(f"No {data} data. Call aggregate() first.")
        
        df.to_csv(filepath, index=False)
        self._log(f"\nSaved {len(df):,} rows to: {filepath}")
    
    def get_summary(self) -> str:
        """Get a summary of the aggregation results."""
        if self._aggregated_df is None:
            self.aggregate()
        
        df = self._aggregated_df
        
        lines = [
            "",
            "=" * 60,
            "SUMMARY",
            "=" * 60,
            f"Files: {len(self._files_loaded)}",
            f"  {', '.join(self._files_loaded)}",
            "",
            f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}",
            f"Rows: {len(df):,}",
            "",
            "ENERGY BY SOURCE:",
            "-" * 40
        ]
        
        if 'energy' in df.columns:
            for src in sorted(df['source_id'].unique()):
                total = df[df['source_id'] == src]['energy'].sum()
                lines.append(f"  {src}: {total:,.2f} kWh")
            
            lines.append("-" * 40)
            lines.append(f"  TOTAL: {df['energy'].sum():,.2f} kWh")
        
        lines.append("=" * 60)
        return "\n".join(lines)
    
    def get_dataframe(self, data: str = "aggregated") -> pd.DataFrame:
        """Get the processed DataFrame."""
        if data == "aggregated":
            if self._aggregated_df is None:
                self.aggregate()
            return self._aggregated_df.copy()
        elif data == "aligned":
            return self._aligned_df.copy() if self._aligned_df is not None else None
        elif data == "merged":
            return self._merged_df.copy() if self._merged_df is not None else None
        raise ValueError(f"Unknown: {data}")
    
    def validate(self) -> Tuple[bool, List[str]]:
        """Validate the current data."""
        if self._merged_df is None:
            return False, ["No data loaded"]
        return validate_dataframe(self._merged_df)
    
    @staticmethod
    def print_schema():
        """Print the schema documentation."""
        print_schema()


def quick_aggregate(
    files: List[str],
    freq: str = '1D',
    output: Optional[str] = None
) -> pd.DataFrame:
    """
    Quick one-liner to aggregate multiple files.
    
    Example:
        df = quick_aggregate(["inv1.csv", "weather.csv"], "1D", "out.csv")
    """
    agg = SolarAggregator()
    for f in files:
        agg.add_file(f)
    df = agg.aggregate(freq=freq)
    if output:
        agg.save(output)
    print(agg.get_summary())
    return df
