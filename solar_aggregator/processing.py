"""
Part 3: Data Processing Pipeline

This module contains the core data processing functions:
1. load_file - Read data from CSV or Excel
2. standardise_dataframe - Map columns to the standard schema
3. merge_with_environment - Combine data sources by nearest timestamp
4. align_timestamps - Snap to a regular time grid
5. aggregate_to_period - Apply SUM/MEAN rules for aggregation
"""

import os
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple

from .schema import SCHEMA, get_aggregation_rules


def load_file(filepath: str) -> pd.DataFrame:
    """
    Load data from a CSV or Excel file.
    
    Supports .csv, .xlsx, and .xls formats.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"File not found: {filepath}")
    
    ext = os.path.splitext(filepath)[1].lower()
    
    if ext == '.csv':
        return pd.read_csv(filepath)
    elif ext in ['.xlsx', '.xls']:
        return pd.read_excel(filepath)
    else:
        raise ValueError(f"Unsupported file type: {ext}. Use .csv, .xlsx, or .xls")


def standardise_dataframe(
    df: pd.DataFrame,
    mapping: Dict[str, str],
    source_id: str
) -> pd.DataFrame:
    """
    Transform a raw DataFrame to match the standard schema.
    
    This function selects only the mapped columns, renames them to
    schema field names, converts timestamps to datetime, converts
    numeric fields to float, and adds the source_id column.
    """
    df_out = pd.DataFrame()
    
    # Map columns
    for source_col, target_field in mapping.items():
        if source_col in df.columns:
            df_out[target_field] = df[source_col].copy()
    
    # Convert timestamp
    if "timestamp" in df_out.columns:
        df_out["timestamp"] = pd.to_datetime(
            df_out["timestamp"],
            format='mixed',
            dayfirst=True
        )
    
    # Add source_id
    if "source_id" not in df_out.columns:
        df_out["source_id"] = source_id
    
    # Convert numeric columns
    numeric_fields = ["energy", "ambient_temp", "irradiance", 
                      "wind_speed", "module_temp", "humidity"]
    for field in numeric_fields:
        if field in df_out.columns:
            df_out[field] = pd.to_numeric(df_out[field], errors='coerce')
    
    return df_out


def merge_with_environment(
    inverter_df: pd.DataFrame,
    environment_dfs: Optional[List[pd.DataFrame]] = None,
    irradiance_df: Optional[pd.DataFrame] = None,
    tolerance: str = '15min'
) -> pd.DataFrame:
    """
    Merge inverter data with environmental data using nearest timestamp.
    
    Since inverter and environmental sensors often record at slightly
    different times, we use merge_asof to find the closest match within
    the specified tolerance.
    """
    df = inverter_df.copy().sort_values('timestamp').reset_index(drop=True)
    
    # Merge each environment DataFrame
    if environment_dfs:
        for env_df in environment_dfs:
            env_cols = ['ambient_temp', 'wind_speed', 'humidity', 'module_temp']
            cols_to_merge = [c for c in env_cols if c in env_df.columns]
            
            if cols_to_merge:
                env_sorted = (
                    env_df[['timestamp'] + cols_to_merge]
                    .drop_duplicates(subset='timestamp')
                    .sort_values('timestamp')
                    .reset_index(drop=True)
                )
                df = pd.merge_asof(
                    df, env_sorted,
                    on='timestamp',
                    tolerance=pd.Timedelta(tolerance),
                    direction='nearest'
                )
    
    # Merge irradiance
    if irradiance_df is not None and 'irradiance' in irradiance_df.columns:
        irr_sorted = (
            irradiance_df[['timestamp', 'irradiance']]
            .drop_duplicates(subset='timestamp')
            .sort_values('timestamp')
            .reset_index(drop=True)
        )
        df = pd.merge_asof(
            df, irr_sorted,
            on='timestamp',
            tolerance=pd.Timedelta(tolerance),
            direction='nearest'
        )
    
    return df


def align_timestamps(
    df: pd.DataFrame,
    freq: str = '15min'
) -> pd.DataFrame:
    """
    Align timestamps to a regular grid.
    
    Raw data often has irregular timestamps like 10:03:45, 10:08:12, etc.
    This function floors them to regular intervals like 10:00:00, 10:15:00.
    
    When multiple readings fall into the same interval, they are combined
    using the schema's aggregation rules (SUM for energy, MEAN for temp).
    """
    df = df.copy()
    
    # Floor timestamps to the target frequency
    df['timestamp'] = df['timestamp'].dt.floor(freq)
    
    # Build aggregation rules from schema
    agg_dict = {}
    for col in df.columns:
        if col in ['timestamp', 'source_id']:
            continue
        if col in SCHEMA:
            agg_dict[col] = SCHEMA[col].aggregation.value
        elif pd.api.types.is_numeric_dtype(df[col]):
            agg_dict[col] = 'mean'
    
    # Group and aggregate
    df_aligned = (
        df
        .groupby(['source_id', 'timestamp'])
        .agg(agg_dict)
        .reset_index()
    )
    
    return df_aligned


def aggregate_to_period(
    df: pd.DataFrame,
    freq: str = '1D'
) -> pd.DataFrame:
    """
    Aggregate data to a target time period like daily or weekly.
    
    Uses the schema's aggregation rules:
    - Energy is summed (because it accumulates)
    - Temperature is averaged (because it's instantaneous)
    - Irradiance is averaged (because it's instantaneous)
    """
    df = df.copy()
    
    # Create period for grouping
    df['_period'] = df['timestamp'].dt.to_period(freq)
    
    # Build aggregation rules
    agg_dict = {}
    for col in df.columns:
        if col in ['timestamp', 'source_id', '_period']:
            continue
        if col in SCHEMA:
            agg_dict[col] = SCHEMA[col].aggregation.value
        elif pd.api.types.is_numeric_dtype(df[col]):
            agg_dict[col] = 'mean'
    
    # Add observation count
    agg_dict['observation_count'] = ('timestamp', 'count')
    
    # Aggregate
    df_agg = (
        df
        .groupby(['source_id', '_period'])
        .agg(**{
            col: (col, method) if col != 'observation_count' else method
            for col, method in agg_dict.items()
        })
        .reset_index()
    )
    
    # Convert period back to timestamp
    df_agg['timestamp'] = df_agg['_period'].dt.to_timestamp()
    df_agg = df_agg.drop(columns=['_period'])
    
    # Reorder columns
    cols = ['timestamp', 'source_id']
    cols += [c for c in df_agg.columns if c not in cols]
    
    return df_agg[cols]


def validate_dataframe(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Validate a DataFrame against the schema.
    
    Checks that required columns are present, timestamp is valid,
    and energy values are non-negative.
    """
    errors = []
    
    # Check required columns
    required = [name for name, field in SCHEMA.items() if field.required]
    for col in required:
        if col not in df.columns:
            errors.append(f"Missing required column: {col}")
    
    # Check timestamp
    if 'timestamp' in df.columns:
        if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
            errors.append("'timestamp' is not datetime type")
        null_ts = df['timestamp'].isna().sum()
        if null_ts > 0:
            errors.append(f"Found {null_ts} null timestamps")
    
    # Check energy
    if 'energy' in df.columns:
        neg = (df['energy'] < 0).sum()
        if neg > 0:
            errors.append(f"Found {neg} negative energy values")
    
    return len(errors) == 0, errors


if __name__ == "__main__":
    print("Processing module loaded")
    print(f"Aggregation rules: {get_aggregation_rules()}")
