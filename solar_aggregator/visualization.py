"""
Part 6: Visualization

This module provides visualization functions for solar data analysis,
including time alignment charts, energy production plots, and data
quality dashboards.
"""

import os
import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from datetime import datetime

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import matplotlib.patches as mpatches
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    plt = None


def plot_time_alignment(
    files: List[str],
    output_file: Optional[str] = None,
    show_plot: bool = True,
    figsize: Tuple[int, int] = (14, 8)
) -> Optional[Dict]:
    """
    Visualize the time coverage of multiple data files.
    
    Shows each file's time range as a horizontal bar, with the overlap
    region highlighted. This helps you understand which time period
    is covered by all files.
    """
    if not MATPLOTLIB_AVAILABLE:
        print("Error: matplotlib not installed. Run: pip install matplotlib")
        return None
    
    # Collect time ranges for each file
    file_info = []
    
    for filepath in files:
        if not os.path.exists(filepath):
            print(f"Warning: File not found: {filepath}")
            continue
            
        filename = os.path.basename(filepath)
        
        # Load and find timestamp column
        df = pd.read_csv(filepath, nrows=None)
        
        timestamp_col = None
        for col in df.columns:
            col_lower = col.lower()
            if any(kw in col_lower for kw in ['time', 'date', 'measured', 'timestamp']):
                timestamp_col = col
                break
        
        if timestamp_col is None:
            print(f"Warning: No timestamp column found in {filename}")
            continue
        
        df[timestamp_col] = pd.to_datetime(df[timestamp_col], format='mixed', dayfirst=True)
        
        start_date = df[timestamp_col].min()
        end_date = df[timestamp_col].max()
        row_count = len(df)
        
        # Detect file type based on columns
        cols_lower = [c.lower() for c in df.columns]
        if any('kwh' in c for c in cols_lower):
            file_type = 'inverter'
            color = '#2ecc71'
        elif any('ambient' in c for c in cols_lower):
            file_type = 'environment'
            color = '#3498db'
        elif any('irradiance' in c or 'ghi' in c for c in cols_lower):
            file_type = 'irradiance'
            color = '#f39c12'
        elif any('wind' in c for c in cols_lower):
            file_type = 'environment'
            color = '#9b59b6'
        else:
            file_type = 'unknown'
            color = '#95a5a6'
        
        file_info.append({
            'filename': filename,
            'filepath': filepath,
            'start': start_date,
            'end': end_date,
            'rows': row_count,
            'type': file_type,
            'color': color
        })
    
    if not file_info:
        print("Error: No valid files to analyze")
        return None
    
    # Calculate overlap region
    all_starts = [f['start'] for f in file_info]
    all_ends = [f['end'] for f in file_info]
    
    overlap_start = max(all_starts)
    overlap_end = min(all_ends)
    has_overlap = overlap_start < overlap_end
    
    # Create the plot
    fig, ax = plt.subplots(figsize=figsize)
    
    y_positions = list(range(len(file_info)))
    bar_height = 0.6
    
    for i, info in enumerate(file_info):
        duration = (info['end'] - info['start']).days
        
        ax.barh(
            i, 
            duration,
            left=mdates.date2num(info['start']),
            height=bar_height,
            color=info['color'],
            alpha=0.8,
            edgecolor='black',
            linewidth=1
        )
        
        # File info label
        label = f"{info['filename']}\n({info['type']})"
        ax.text(
            mdates.date2num(info['start']) - 10,
            i,
            label,
            ha='right',
            va='center',
            fontsize=9,
            fontweight='bold'
        )
        
        # Date range label
        date_text = f"{info['start'].strftime('%Y-%m-%d')} to {info['end'].strftime('%Y-%m-%d')}"
        ax.text(
            mdates.date2num(info['end']) + 10,
            i,
            date_text,
            ha='left',
            va='center',
            fontsize=8,
            color='gray'
        )
        
        # Row count label
        mid_point = mdates.date2num(info['start']) + duration/2
        ax.text(
            mid_point,
            i,
            f"{info['rows']:,} rows",
            ha='center',
            va='center',
            fontsize=8,
            color='white',
            fontweight='bold'
        )
    
    # Draw overlap region
    if has_overlap:
        overlap_duration = (overlap_end - overlap_start).days
        
        ax.axvline(
            mdates.date2num(overlap_start),
            color='green',
            linestyle='--',
            linewidth=2,
            alpha=0.7
        )
        ax.axvline(
            mdates.date2num(overlap_end),
            color='red',
            linestyle='--',
            linewidth=2,
            alpha=0.7
        )
        
        ax.axvspan(
            mdates.date2num(overlap_start),
            mdates.date2num(overlap_end),
            alpha=0.15,
            color='green',
            label=f'Overlap: {overlap_start.strftime("%Y-%m-%d")} to {overlap_end.strftime("%Y-%m-%d")}'
        )
    
    # Formatting
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    plt.xticks(rotation=45, ha='right')
    
    ax.set_yticks(y_positions)
    ax.set_yticklabels([''] * len(y_positions))
    
    ax.set_xlabel('Date', fontsize=12)
    ax.set_title('Time Alignment of Data Files', fontsize=14, fontweight='bold')
    
    # Legend
    legend_elements = [
        mpatches.Patch(color='#2ecc71', alpha=0.8, label='Inverter'),
        mpatches.Patch(color='#3498db', alpha=0.8, label='Environment'),
        mpatches.Patch(color='#f39c12', alpha=0.8, label='Irradiance'),
    ]
    
    if has_overlap:
        legend_elements.append(
            mpatches.Patch(color='green', alpha=0.15, label=f'Usable Overlap ({overlap_duration} days)')
        )
    
    ax.legend(handles=legend_elements, loc='upper right')
    
    # Summary box
    summary_text = f"Files: {len(file_info)}\n"
    summary_text += f"Earliest: {min(all_starts).strftime('%Y-%m-%d')}\n"
    summary_text += f"Latest: {max(all_ends).strftime('%Y-%m-%d')}\n"
    if has_overlap:
        summary_text += f"Overlap: {overlap_duration} days\n"
        summary_text += f"({overlap_start.strftime('%Y-%m-%d')} to {overlap_end.strftime('%Y-%m-%d')})"
    else:
        summary_text += "NO OVERLAP!"
    
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.8)
    ax.text(
        0.02, 0.98,
        summary_text,
        transform=ax.transAxes,
        fontsize=9,
        verticalalignment='top',
        bbox=props
    )
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Saved to: {output_file}")
    
    if show_plot:
        plt.show()
    
    return {
        'files': file_info,
        'overlap_start': overlap_start if has_overlap else None,
        'overlap_end': overlap_end if has_overlap else None,
        'overlap_days': (overlap_end - overlap_start).days if has_overlap else 0,
        'has_overlap': has_overlap
    }


def print_time_alignment_report(files: List[str]) -> Dict:
    """
    Print a text-based time alignment report.
    
    Use this when matplotlib is not available.
    """
    print("=" * 70)
    print("TIME ALIGNMENT REPORT")
    print("=" * 70)
    
    file_info = []
    
    for filepath in files:
        if not os.path.exists(filepath):
            print(f"File not found: {filepath}")
            continue
        
        filename = os.path.basename(filepath)
        df = pd.read_csv(filepath, nrows=1000)
        
        timestamp_col = None
        for col in df.columns:
            if any(kw in col.lower() for kw in ['time', 'date', 'measured']):
                timestamp_col = col
                break
        
        if not timestamp_col:
            print(f"No timestamp in: {filename}")
            continue
        
        df_full = pd.read_csv(filepath, usecols=[timestamp_col])
        df_full[timestamp_col] = pd.to_datetime(df_full[timestamp_col], format='mixed', dayfirst=True)
        
        start = df_full[timestamp_col].min()
        end = df_full[timestamp_col].max()
        rows = len(df_full)
        
        file_info.append({
            'filename': filename,
            'start': start,
            'end': end,
            'rows': rows
        })
        
        print(f"\n{filename}")
        print(f"   Rows: {rows:,}")
        print(f"   From: {start}")
        print(f"   To:   {end}")
        print(f"   Duration: {(end - start).days} days")
    
    if len(file_info) < 2:
        print("\nNeed at least 2 files to check alignment")
        return {'files': file_info, 'has_overlap': False}
    
    # Calculate overlap
    overlap_start = max(f['start'] for f in file_info)
    overlap_end = min(f['end'] for f in file_info)
    has_overlap = overlap_start < overlap_end
    
    print("\n" + "=" * 70)
    print("ALIGNMENT ANALYSIS")
    print("=" * 70)
    
    if has_overlap:
        overlap_days = (overlap_end - overlap_start).days
        print(f"\nOVERLAP FOUND: {overlap_days} days")
        print(f"   From: {overlap_start}")
        print(f"   To:   {overlap_end}")
        
        # ASCII visualization
        print("\n   Time Coverage:")
        all_start = min(f['start'] for f in file_info)
        all_end = max(f['end'] for f in file_info)
        total_days = (all_end - all_start).days
        
        for f in file_info:
            bar_width = 50
            file_start_pct = (f['start'] - all_start).days / total_days
            file_end_pct = (f['end'] - all_start).days / total_days
            
            bar = [' '] * bar_width
            start_pos = int(file_start_pct * bar_width)
            end_pos = int(file_end_pct * bar_width)
            
            for i in range(start_pos, min(end_pos + 1, bar_width)):
                bar[i] = '#'
            
            print(f"   {''.join(bar)} {f['filename'][:20]}")
        
        # Show overlap
        overlap_start_pct = (overlap_start - all_start).days / total_days
        overlap_end_pct = (overlap_end - all_start).days / total_days
        
        overlap_bar = [' '] * bar_width
        start_pos = int(overlap_start_pct * bar_width)
        end_pos = int(overlap_end_pct * bar_width)
        for i in range(start_pos, min(end_pos + 1, bar_width)):
            overlap_bar[i] = '='
        
        print(f"   {''.join(overlap_bar)} OVERLAP ({overlap_days} days)")
        
    else:
        print("\nNO OVERLAP - Files don't have common time period!")
    
    print("\n" + "=" * 70)
    
    return {
        'files': file_info,
        'overlap_start': overlap_start if has_overlap else None,
        'overlap_end': overlap_end if has_overlap else None,
        'overlap_days': (overlap_end - overlap_start).days if has_overlap else 0,
        'has_overlap': has_overlap
    }


def plot_energy_production(
    df: pd.DataFrame,
    output_file: Optional[str] = None,
    show_plot: bool = True
):
    """Plot energy production over time."""
    if not MATPLOTLIB_AVAILABLE:
        print("Error: matplotlib not installed")
        return
    
    fig, axes = plt.subplots(2, 1, figsize=(14, 10))
    
    # Daily energy by source
    ax1 = axes[0]
    for source in df['source_id'].unique():
        source_df = df[df['source_id'] == source]
        ax1.plot(
            pd.to_datetime(source_df['timestamp']),
            source_df['energy'],
            label=source,
            alpha=0.7
        )
    
    ax1.set_xlabel('Date')
    ax1.set_ylabel('Energy (kWh)')
    ax1.set_title('Daily Energy Production by Source')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Monthly totals
    ax2 = axes[1]
    df_copy = df.copy()
    df_copy['month'] = pd.to_datetime(df_copy['timestamp']).dt.to_period('M')
    monthly = df_copy.groupby(['month', 'source_id'])['energy'].sum().unstack()
    monthly.plot(kind='bar', ax=ax2, width=0.8)
    
    ax2.set_xlabel('Month')
    ax2.set_ylabel('Energy (kWh)')
    ax2.set_title('Monthly Energy Production')
    ax2.legend(title='Source')
    ax2.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Saved to: {output_file}")
    
    if show_plot:
        plt.show()


def plot_data_quality(
    df: pd.DataFrame,
    output_file: Optional[str] = None,
    show_plot: bool = True
):
    """Plot data quality metrics."""
    if not MATPLOTLIB_AVAILABLE:
        print("Error: matplotlib not installed")
        return
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    
    # Data completeness
    ax1 = axes[0, 0]
    completeness = (df.notna().sum() / len(df) * 100).sort_values()
    colors = ['green' if v > 90 else 'orange' if v > 50 else 'red' for v in completeness]
    completeness.plot(kind='barh', ax=ax1, color=colors)
    ax1.set_xlabel('Completeness (%)')
    ax1.set_title('Data Completeness by Column')
    ax1.axvline(x=90, color='green', linestyle='--', alpha=0.5)
    ax1.axvline(x=50, color='orange', linestyle='--', alpha=0.5)
    
    # Observations per day
    ax2 = axes[0, 1]
    if 'observation_count' in df.columns:
        ax2.hist(df['observation_count'], bins=30, edgecolor='black', alpha=0.7)
        ax2.set_xlabel('Observations per Day')
        ax2.set_ylabel('Frequency')
        ax2.set_title('Distribution of Daily Observation Counts')
        ax2.axvline(df['observation_count'].mean(), color='red', linestyle='--', 
                   label=f"Mean: {df['observation_count'].mean():.1f}")
        ax2.legend()
    
    # Energy distribution
    ax3 = axes[1, 0]
    if 'energy' in df.columns:
        df[df['energy'] > 0]['energy'].hist(bins=50, ax=ax3, edgecolor='black', alpha=0.7)
        ax3.set_xlabel('Daily Energy (kWh)')
        ax3.set_ylabel('Frequency')
        ax3.set_title('Distribution of Daily Energy Production')
    
    # Missing data over time
    ax4 = axes[1, 1]
    df_copy = df.copy()
    df_copy['timestamp'] = pd.to_datetime(df_copy['timestamp'])
    df_copy['month'] = df_copy['timestamp'].dt.to_period('M')
    
    numeric_cols = df_copy.select_dtypes(include=[np.number]).columns
    monthly_missing = df_copy.groupby('month')[numeric_cols].apply(lambda x: x.isna().sum().sum())
    monthly_missing.plot(ax=ax4, marker='o')
    ax4.set_xlabel('Month')
    ax4.set_ylabel('Missing Values')
    ax4.set_title('Missing Data Over Time')
    ax4.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        print(f"Saved to: {output_file}")
    
    if show_plot:
        plt.show()


if __name__ == "__main__":
    print("Visualization module loaded")
    print(f"Matplotlib available: {MATPLOTLIB_AVAILABLE}")
