#!/usr/bin/env python3
"""
Generate Journal-Quality SVG Tables
Creates publication-ready tables in SVG format
"""

import pandas as pd
import matplotlib
matplotlib.use('SVG')
import matplotlib.pyplot as plt
from matplotlib.table import Table
import numpy as np

class SVGTableGenerator:
    def __init__(self, input_dir='data/analysis', output_dir='data/analysis/svg/tables'):
        self.input_dir = input_dir
        self.output_dir = output_dir
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        # Load data
        self.journal_table1 = pd.read_csv(f"{input_dir}/journal_table1_results.csv")
        self.journal_table2 = pd.read_csv(f"{input_dir}/journal_table2_statistics.csv")
        self.design_metrics = pd.read_csv(f"{input_dir}/design_metrics_comparison.csv")
        
    def create_table_svg(self, data, title, filename, figsize=(12, 8)):
        """Create a table as SVG"""
        fig, ax = plt.subplots(figsize=figsize)
        ax.axis('tight')
        ax.axis('off')
        
        # Create table
        table = ax.table(cellText=data.values,
                        rowLabels=data.index if hasattr(data, 'index') else None,
                        colLabels=data.columns,
                        cellLoc='center',
                        loc='center',
                        bbox=[0, 0, 1, 1])
        
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        table.scale(1, 2)
        
        # Style header
        for i in range(len(data.columns)):
            table[(0, i)].set_facecolor('#4472C4')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        # Style rows
        for i in range(1, len(data) + 1):
            if i % 2 == 0:
                for j in range(len(data.columns)):
                    table[(i, j)].set_facecolor('#D9E1F2')
        
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        
        plt.savefig(f"{self.output_dir}/{filename}", format='svg', bbox_inches='tight', dpi=300)
        plt.close()
        print(f"✓ {filename} saved")
    
    def parse_numeric(self, value):
        """Parse numeric value from string like '0.072668 ± 0.002657'"""
        if isinstance(value, (int, float)):
            return value
        if isinstance(value, str):
            # Extract first number before ±
            parts = value.split(' ± ')
            try:
                return float(parts[0])
            except:
                try:
                    return float(value)
                except:
                    return 0.0
        return 0.0
    
    def generate_table1_main_results(self):
        """Table 1: Main Results (Performance + Design Metrics)"""
        # Prepare data with design metrics
        table_data = []
        for _, row in self.journal_table1.iterrows():
            # Get design metrics for this approach/workload
            design_row = self.design_metrics[
                (self.design_metrics['Approach'] == row['Approach']) &
                (self.design_metrics['Workload'] == row['Workload'])
            ]
            
            coupling = design_row['Coupling_Mean'].values[0] if len(design_row) > 0 else 0
            cohesion = design_row['Cohesion_Mean'].values[0] if len(design_row) > 0 else 0
            granularity = design_row['Granularity_Mean'].values[0] if len(design_row) > 0 else 0
            
            cpu_val = self.parse_numeric(row['CPU (cores)'])
            mem_val = self.parse_numeric(row['Memory (MB)'])
            lat_val = self.parse_numeric(row['Latency (ms)'])
            thr_val = self.parse_numeric(row.get('Throughput (RPS)', 0))
            
            table_data.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'CPU (cores)': f"{cpu_val:.4f}",
                'Memory (MB)': f"{mem_val:.2f}",
                'Latency (ms)': f"{lat_val:.2f}",
                'Throughput (RPS)': f"{thr_val:.1f}",
                'Coupling': f"{coupling:.4f}",
                'Cohesion': f"{cohesion:.4f}",
                'Granularity': f"{granularity:.4f}"
            })
        
        df = pd.DataFrame(table_data)
        self.create_table_svg(df, 'Table 1: Main Results (Performance + Design Metrics)', 
                             'table1_main_results.svg', figsize=(14, 10))
    
    def generate_table2_statistics(self):
        """Table 2: Statistical Tests (All metrics including design)"""
        # Add design metrics to statistical tests
        stat_data = []
        for _, row in self.journal_table2.iterrows():
            cohens_d_key = "Cohen's d"
            cohens_d_val = self.parse_numeric(row.get(cohens_d_key, 0))
            baseline_mean = self.parse_numeric(row.get('Baseline Mean', 0))
            amof_mean = self.parse_numeric(row.get('AMOF Mean', 0))
            diff_pct = self.parse_numeric(row.get('Difference %', 0))
            pval = self.parse_numeric(row.get('p-value', 1.0))
            
            stat_data.append({
                'Comparison': row['Comparison'],
                'Workload': row['Workload'],
                'Metric': row['Metric'],
                'Baseline Mean': f"{baseline_mean:.4f}",
                'AMOF Mean': f"{amof_mean:.4f}",
                'Difference_Pct': f"{diff_pct:.2f}%",
                'p-value': f"{pval:.4f}",
                'Significance': row.get('Significance', 'ns'),
                'Cohens_d': f"{cohens_d_val:.4f}"
            })
        
        df = pd.DataFrame(stat_data)
        self.create_table_svg(df, 'Table 2: Statistical Tests (All Metrics)', 
                             'table2_statistics.svg', figsize=(14, 12))
    
    def generate_table3_summary(self):
        """Table 3: Summary Comparisons"""
        summary_data = []
        
        # Average across workloads for each approach
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            approach_data = self.journal_table1[self.journal_table1['Approach'] == approach]
            design_data = self.design_metrics[self.design_metrics['Approach'] == approach]
            
            if len(approach_data) > 0:
                avg_cpu = approach_data['CPU (cores)'].apply(self.parse_numeric).mean()
                avg_mem = approach_data['Memory (MB)'].apply(self.parse_numeric).mean()
                avg_latency = approach_data['Latency (ms)'].apply(self.parse_numeric).mean()
                avg_coupling = design_data['Coupling_Mean'].mean() if len(design_data) > 0 else 0
                avg_cohesion = design_data['Cohesion_Mean'].mean() if len(design_data) > 0 else 0
                avg_granularity = design_data['Granularity_Mean'].mean() if len(design_data) > 0 else 0
                
                summary_data.append({
                    'Approach': approach,
                    'Avg CPU (cores)': f"{avg_cpu:.4f}",
                    'Avg Memory (MB)': f"{avg_mem:.2f}",
                    'Avg Latency (ms)': f"{avg_latency:.2f}",
                    'Avg Coupling': f"{avg_coupling:.4f}",
                    'Avg Cohesion': f"{avg_cohesion:.4f}",
                    'Avg Granularity': f"{avg_granularity:.4f}"
                })
        
        df = pd.DataFrame(summary_data)
        self.create_table_svg(df, 'Table 3: Summary Comparisons (Averaged Across Workloads)', 
                             'table3_summary.svg', figsize=(12, 6))
    
    def generate_table4_design_metrics(self):
        """Table 4: Design Metrics Detailed Analysis"""
        design_summary = []
        
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            design_data = self.design_metrics[self.design_metrics['Approach'] == approach]
            
            if len(design_data) > 0:
                design_summary.append({
                    'Approach': approach,
                    'Coupling Mean ± SD': f"{design_data['Coupling_Mean'].mean():.4f} ± {design_data['Coupling_Std'].mean():.4f}",
                    'Coupling Range': f"[{design_data['Coupling_Min'].min():.4f}, {design_data['Coupling_Max'].max():.4f}]",
                    'Cohesion Mean ± SD': f"{design_data['Cohesion_Mean'].mean():.4f} ± {design_data['Cohesion_Std'].mean():.4f}",
                    'Cohesion Range': f"[{design_data['Cohesion_Min'].min():.4f}, {design_data['Cohesion_Max'].max():.4f}]",
                    'Granularity Mean ± SD': f"{design_data['Granularity_Mean'].mean():.4f} ± {design_data['Granularity_Std'].mean():.4f}",
                    'Granularity Range': f"[{design_data['Granularity_Min'].min():.4f}, {design_data['Granularity_Max'].max():.4f}]"
                })
        
        df = pd.DataFrame(design_summary)
        self.create_table_svg(df, 'Table 4: Design Metrics Detailed Analysis', 
                             'table4_design_metrics.svg', figsize=(14, 6))
    
    def generate_all_tables(self):
        """Generate all tables"""
        print("="*60)
        print("GENERATING JOURNAL-QUALITY SVG TABLES")
        print("="*60)
        
        self.generate_table1_main_results()
        self.generate_table2_statistics()
        self.generate_table3_summary()
        self.generate_table4_design_metrics()
        
        print("\n" + "="*60)
        print(f"✓ All tables saved to {self.output_dir}/")
        print("="*60)

if __name__ == "__main__":
    generator = SVGTableGenerator()
    generator.generate_all_tables()

