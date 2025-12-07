#!/usr/bin/env python3
"""
Extract Design Metrics Statistics and Create Comparison Table
"""

import pandas as pd
import numpy as np
from scipy import stats

def extract_design_metrics():
    """Extract design metrics statistics from detailed results"""
    
    # Load detailed results
    df = pd.read_csv('data/analysis/approach_comparison_detailed.csv')
    
    # Extract design metrics
    design_metrics_data = []
    
    for _, row in df.iterrows():
        design_metrics_data.append({
            'Approach': row['Approach'],
            'Workload': row['Workload'],
            'Coupling_Mean': row.get('Coupling_Mean', 0),
            'Coupling_Std': row.get('coupling_mean_std', 0),
            'Coupling_CI_Lower': row.get('coupling_mean_ci_lower', 0),
            'Coupling_CI_Upper': row.get('coupling_mean_ci_upper', 0),
            'Coupling_Min': row.get('coupling_min_mean', 0),
            'Coupling_Max': row.get('coupling_max_mean', 0),
            'Cohesion_Mean': row.get('Cohesion_Mean', 0),
            'Cohesion_Std': row.get('cohesion_mean_std', 0),
            'Cohesion_CI_Lower': row.get('cohesion_mean_ci_lower', 0),
            'Cohesion_CI_Upper': row.get('cohesion_mean_ci_upper', 0),
            'Cohesion_Min': row.get('cohesion_min_mean', 0),
            'Cohesion_Max': row.get('cohesion_max_mean', 0),
            'Granularity_Mean': row.get('Granularity_Mean', 0),
            'Granularity_Std': row.get('granularity_mean_std', 0),
            'Granularity_CI_Lower': row.get('granularity_mean_ci_lower', 0),
            'Granularity_CI_Upper': row.get('granularity_mean_ci_upper', 0),
            'Granularity_Min': row.get('granularity_min_mean', 0),
            'Granularity_Max': row.get('granularity_max_mean', 0),
        })
    
    design_df = pd.DataFrame(design_metrics_data)
    design_df.to_csv('data/analysis/design_metrics_comparison.csv', index=False)
    
    print("Design Metrics Summary:")
    print("="*60)
    print(design_df.to_string(index=False))
    print("\n✓ Design metrics comparison saved to data/analysis/design_metrics_comparison.csv")
    
    # Calculate design quality composite metric
    design_df['Design_Quality'] = (1 - design_df['Coupling_Mean']) * design_df['Cohesion_Mean'] * \
                                   (1 - np.abs(design_df['Granularity_Mean'] - 0.5))
    
    print("\nDesign Quality (Composite Metric):")
    print("="*60)
    quality_summary = design_df.groupby('Approach')['Design_Quality'].agg(['mean', 'std', 'min', 'max'])
    print(quality_summary.to_string())
    
    return design_df

if __name__ == "__main__":
    extract_design_metrics()

