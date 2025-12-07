#!/usr/bin/env python3
"""
Generate Journal-Quality SVG Visualizations
Creates comprehensive graphs and tables for publication
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('SVG')  # Use SVG backend
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Rectangle
import os
from scipy import stats

class SVGVisualizationGenerator:
    def __init__(self, input_dir='data/analysis', output_dir='data/analysis/svg'):
        self.input_dir = input_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        os.makedirs(f"{output_dir}/tables", exist_ok=True)
        
        # Journal-quality settings
        plt.rcParams['figure.dpi'] = 300
        plt.rcParams['savefig.dpi'] = 300
        plt.rcParams['font.family'] = 'sans-serif'
        plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans', 'Helvetica']
        plt.rcParams['font.size'] = 10
        plt.rcParams['axes.labelsize'] = 11
        plt.rcParams['axes.titlesize'] = 12
        plt.rcParams['xtick.labelsize'] = 9
        plt.rcParams['ytick.labelsize'] = 9
        plt.rcParams['legend.fontsize'] = 9
        plt.rcParams['figure.titlesize'] = 13
        
        # Colorblind-safe palette
        self.colors = {
            'STATIC': '#1f77b4',      # Blue
            'HPA': '#ff7f0e',          # Orange
            'RULE_BASED': '#2ca02c',   # Green
            'AMOF': '#d62728'          # Red
        }
        
        # Load data
        self.results_df = pd.read_csv(f"{input_dir}/approach_comparison_detailed.csv")
        self.journal_table1 = pd.read_csv(f"{input_dir}/journal_table1_results.csv")
        self.journal_table2 = pd.read_csv(f"{input_dir}/journal_table2_statistics.csv")
        
    def plot_cpu_comparison(self):
        """CPU Usage Comparison Bar Chart"""
        fig, ax = plt.subplots(figsize=(7, 5))
        
        pivot = self.journal_table1.pivot(index='Workload', columns='Approach', values='CPU (cores)')
        pivot_numeric = pivot.apply(lambda x: x.str.split(' ± ').str[0].astype(float))
        
        x = np.arange(len(pivot_numeric.index))
        width = 0.2
        
        for i, approach in enumerate(['STATIC', 'HPA', 'RULE_BASED', 'AMOF']):
            if approach in pivot_numeric.columns:
                values = pivot_numeric[approach].values
                ax.bar(x + i*width, values, width, label=approach, color=self.colors[approach], alpha=0.8)
        
        ax.set_xlabel('Workload', fontweight='bold')
        ax.set_ylabel('CPU Usage (cores)', fontweight='bold')
        ax.set_title('CPU Usage Comparison Across Approaches', fontweight='bold', pad=15)
        ax.set_xticks(x + width * 1.5)
        ax.set_xticklabels(pivot_numeric.index)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/cpu_comparison.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ CPU comparison saved")
    
    def plot_memory_comparison(self):
        """Memory Usage Comparison Bar Chart"""
        fig, ax = plt.subplots(figsize=(7, 5))
        
        pivot = self.journal_table1.pivot(index='Workload', columns='Approach', values='Memory (MB)')
        pivot_numeric = pivot.apply(lambda x: x.str.split(' ± ').str[0].astype(float))
        
        x = np.arange(len(pivot_numeric.index))
        width = 0.2
        
        for i, approach in enumerate(['STATIC', 'HPA', 'RULE_BASED', 'AMOF']):
            if approach in pivot_numeric.columns:
                values = pivot_numeric[approach].values
                ax.bar(x + i*width, values, width, label=approach, color=self.colors[approach], alpha=0.8)
        
        ax.set_xlabel('Workload', fontweight='bold')
        ax.set_ylabel('Memory Usage (MB)', fontweight='bold')
        ax.set_title('Memory Usage Comparison Across Approaches', fontweight='bold', pad=15)
        ax.set_xticks(x + width * 1.5)
        ax.set_xticklabels(pivot_numeric.index)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/memory_comparison.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Memory comparison saved")
    
    def plot_latency_comparison(self):
        """Latency Comparison (P50, P95, P99) Grouped Bar Chart"""
        fig, ax = plt.subplots(figsize=(8, 5))
        
        # Extract latency values
        latency_data = []
        for _, row in self.journal_table1.iterrows():
            latency_str = row['Latency (ms)']
            latency_val = float(latency_str.split(' ± ')[0])
            latency_data.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'Latency_Mean': latency_val,
                'Latency_P95': row.get('Latency P95 (ms)', 0),
                'Latency_P99': row.get('Latency P99 (ms)', 0)
            })
        
        latency_df = pd.DataFrame(latency_data)
        
        workloads = ['W1', 'W2', 'W3']
        approaches = ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']
        x = np.arange(len(workloads))
        width = 0.2
        
        for i, approach in enumerate(approaches):
            approach_data = latency_df[latency_df['Approach'] == approach]
            values = []
            for wl in workloads:
                wl_data = approach_data[approach_data['Workload'] == wl]
                if len(wl_data) > 0:
                    values.append(wl_data.iloc[0]['Latency_Mean'])
                else:
                    values.append(0)
            ax.bar(x + i*width, values, width, label=approach, color=self.colors[approach], alpha=0.8)
        
        ax.set_xlabel('Workload', fontweight='bold')
        ax.set_ylabel('Latency (ms)', fontweight='bold')
        ax.set_title('Latency Comparison (Mean) Across Approaches', fontweight='bold', pad=15)
        ax.set_xticks(x + width * 1.5)
        ax.set_xticklabels(workloads)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/latency_comparison.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Latency comparison saved")
    
    def plot_design_metrics_comparison(self):
        """Design Metrics Comparison (Coupling, Cohesion, Granularity)"""
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        
        design_metrics = ['Coupling_Mean', 'Cohesion_Mean', 'Granularity_Mean']
        metric_names = ['Coupling Score', 'Cohesion Score', 'Granularity Score']
        ylabels = ['Coupling (lower is better)', 'Cohesion (higher is better)', 'Granularity (optimal ~0.5)']
        
        for idx, (metric, name, ylabel) in enumerate(zip(design_metrics, metric_names, ylabels)):
            ax = axes[idx]
            
            pivot_data = []
            for _, row in self.results_df.iterrows():
                pivot_data.append({
                    'Approach': row['Approach'],
                    'Workload': row['Workload'],
                    'Value': row.get(metric, 0)
                })
            
            pivot_df = pd.DataFrame(pivot_data)
            pivot = pivot_df.pivot(index='Workload', columns='Approach', values='Value')
            
            x = np.arange(len(pivot.index))
            width = 0.2
            
            for i, approach in enumerate(['STATIC', 'HPA', 'RULE_BASED', 'AMOF']):
                if approach in pivot.columns:
                    values = pivot[approach].values
                    ax.bar(x + i*width, values, width, label=approach, color=self.colors[approach], alpha=0.8)
            
            ax.set_xlabel('Workload', fontweight='bold')
            ax.set_ylabel(ylabel, fontweight='bold')
            ax.set_title(name, fontweight='bold', pad=10)
            ax.set_xticks(x + width * 1.5)
            ax.set_xticklabels(pivot.index)
            if idx == 0:
                ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
            ax.grid(True, alpha=0.3, linestyle='--', axis='y')
            ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/design_metrics_comparison.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Design metrics comparison saved")
    
    def plot_network_comparison(self):
        """Network I/O Comparison (RX/TX)"""
        fig, ax = plt.subplots(figsize=(8, 5))
        
        network_data = []
        for _, row in self.journal_table1.iterrows():
            network_data.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'RX': row.get('Network RX (MBps)', 0),
                'TX': row.get('Network TX (MBps)', 0)
            })
        
        network_df = pd.DataFrame(network_data)
        
        workloads = ['W1', 'W2', 'W3']
        approaches = ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']
        x = np.arange(len(workloads))
        width = 0.2
        
        # Plot RX
        for i, approach in enumerate(approaches):
            approach_data = network_df[network_df['Approach'] == approach]
            values = []
            for wl in workloads:
                wl_data = approach_data[approach_data['Workload'] == wl]
                if len(wl_data) > 0:
                    values.append(wl_data.iloc[0]['RX'])
                else:
                    values.append(0)
            ax.bar(x + i*width, values, width, label=f'{approach} (RX)', 
                   color=self.colors[approach], alpha=0.6, hatch='//')
        
        # Plot TX (slightly offset)
        for i, approach in enumerate(approaches):
            approach_data = network_df[network_df['Approach'] == approach]
            values = []
            for wl in workloads:
                wl_data = approach_data[approach_data['Workload'] == wl]
                if len(wl_data) > 0:
                    values.append(wl_data.iloc[0]['TX'])
                else:
                    values.append(0)
            ax.bar(x + i*width + width*4, values, width, label=f'{approach} (TX)', 
                   color=self.colors[approach], alpha=0.8)
        
        ax.set_xlabel('Workload', fontweight='bold')
        ax.set_ylabel('Network I/O (MBps)', fontweight='bold')
        ax.set_title('Network I/O Comparison (RX/TX)', fontweight='bold', pad=15)
        ax.set_xticks(x + width * 2.5)
        ax.set_xticklabels(workloads)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True, ncol=2)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/network_comparison.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Network comparison saved")
    
    def plot_throughput_comparison(self):
        """Throughput Comparison"""
        fig, ax = plt.subplots(figsize=(7, 5))
        
        throughput_data = []
        for _, row in self.journal_table1.iterrows():
            throughput_val = row.get('Throughput (RPS)', 0)
            if isinstance(throughput_val, str):
                throughput_val = float(throughput_val.split(' ± ')[0]) if ' ± ' in throughput_val else float(throughput_val)
            throughput_data.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'Throughput': throughput_val
            })
        
        throughput_df = pd.DataFrame(throughput_data)
        pivot = throughput_df.pivot(index='Workload', columns='Approach', values='Throughput')
        
        x = np.arange(len(pivot.index))
        width = 0.2
        
        for i, approach in enumerate(['STATIC', 'HPA', 'RULE_BASED', 'AMOF']):
            if approach in pivot.columns:
                values = pivot[approach].values
                ax.bar(x + i*width, values, width, label=approach, color=self.colors[approach], alpha=0.8)
        
        ax.set_xlabel('Workload', fontweight='bold')
        ax.set_ylabel('Throughput (requests/second)', fontweight='bold')
        ax.set_title('Throughput Comparison Across Approaches', fontweight='bold', pad=15)
        ax.set_xticks(x + width * 1.5)
        ax.set_xticklabels(pivot.index)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/throughput_comparison.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Throughput comparison saved")
    
    def plot_resource_utilization(self):
        """Resource Utilization Efficiency (CPU%, Memory%)"""
        fig, ax = plt.subplots(figsize=(8, 5))
        
        util_data = []
        for _, row in self.journal_table1.iterrows():
            cpu_util = row.get('CPU Utilization (%)', 0)
            mem_util = row.get('Memory Utilization (%)', 0)
            if isinstance(cpu_util, str):
                cpu_util = float(cpu_util.split(' ± ')[0]) if ' ± ' in cpu_util else float(cpu_util)
            if isinstance(mem_util, str):
                mem_util = float(mem_util.split(' ± ')[0]) if ' ± ' in mem_util else float(mem_util)
            util_data.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'CPU_Util': cpu_util,
                'Memory_Util': mem_util
            })
        
        util_df = pd.DataFrame(util_data)
        
        workloads = ['W1', 'W2', 'W3']
        approaches = ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']
        x = np.arange(len(workloads))
        width = 0.2
        
        # Plot CPU utilization
        for i, approach in enumerate(approaches):
            approach_data = util_df[util_df['Approach'] == approach]
            values = []
            for wl in workloads:
                wl_data = approach_data[approach_data['Workload'] == wl]
                if len(wl_data) > 0:
                    values.append(wl_data.iloc[0]['CPU_Util'])
                else:
                    values.append(0)
            ax.bar(x + i*width, values, width, label=f'{approach} (CPU)', 
                   color=self.colors[approach], alpha=0.6, hatch='//')
        
        # Plot Memory utilization (offset)
        for i, approach in enumerate(approaches):
            approach_data = util_df[util_df['Approach'] == approach]
            values = []
            for wl in workloads:
                wl_data = approach_data[approach_data['Workload'] == wl]
                if len(wl_data) > 0:
                    values.append(wl_data.iloc[0]['Memory_Util'])
                else:
                    values.append(0)
            ax.bar(x + i*width + width*4, values, width, label=f'{approach} (Memory)', 
                   color=self.colors[approach], alpha=0.8)
        
        ax.set_xlabel('Workload', fontweight='bold')
        ax.set_ylabel('Utilization (%)', fontweight='bold')
        ax.set_title('Resource Utilization Efficiency', fontweight='bold', pad=15)
        ax.set_xticks(x + width * 2.5)
        ax.set_xticklabels(workloads)
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True, ncol=2)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/resource_utilization.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Resource utilization saved")
    
    def plot_scaling_behavior(self):
        """Scaling Actions and Frequency"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        
        scaling_data = []
        for _, row in self.journal_table1.iterrows():
            scaling_data.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'Actions': row.get('Scaling Actions', 0),
                'Frequency': row.get('Scaling Frequency', 0)
            })
        
        scaling_df = pd.DataFrame(scaling_data)
        
        workloads = ['W1', 'W2', 'W3']
        approaches = ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']
        x = np.arange(len(workloads))
        width = 0.2
        
        # Scaling Actions
        pivot_actions = scaling_df.pivot(index='Workload', columns='Approach', values='Actions')
        for i, approach in enumerate(approaches):
            if approach in pivot_actions.columns:
                values = pivot_actions[approach].values
                ax1.bar(x + i*width, values, width, label=approach, color=self.colors[approach], alpha=0.8)
        
        ax1.set_xlabel('Workload', fontweight='bold')
        ax1.set_ylabel('Scaling Actions Count', fontweight='bold')
        ax1.set_title('Scaling Actions Count', fontweight='bold', pad=10)
        ax1.set_xticks(x + width * 1.5)
        ax1.set_xticklabels(workloads)
        ax1.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax1.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax1.set_axisbelow(True)
        
        # Scaling Frequency
        pivot_freq = scaling_df.pivot(index='Workload', columns='Approach', values='Frequency')
        for i, approach in enumerate(approaches):
            if approach in pivot_freq.columns:
                values = pivot_freq[approach].values
                ax2.bar(x + i*width, values, width, label=approach, color=self.colors[approach], alpha=0.8)
        
        ax2.set_xlabel('Workload', fontweight='bold')
        ax2.set_ylabel('Scaling Frequency', fontweight='bold')
        ax2.set_title('Scaling Frequency', fontweight='bold', pad=10)
        ax2.set_xticks(x + width * 1.5)
        ax2.set_xticklabels(workloads)
        ax2.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax2.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax2.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/scaling_behavior.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Scaling behavior saved")
    
    def plot_effect_sizes(self):
        """Effect Sizes (Cohen's d) Bar Chart"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Extract effect sizes from statistical table
        effect_data = []
        for _, row in self.journal_table2.iterrows():
            effect_data.append({
                'Comparison': row['Comparison'],
                'Workload': row['Workload'],
                'Metric': row['Metric'],
                'Effect_Size': row.get("Cohen's d", 0)
            })
        
        effect_df = pd.DataFrame(effect_data)
        
        # Filter for key metrics
        key_metrics = ['CPU', 'Memory', 'Latency']
        effect_df_filtered = effect_df[effect_df['Metric'].isin(key_metrics)]
        
        # Create grouped bar chart
        comparisons = effect_df_filtered['Comparison'].unique()
        metrics = effect_df_filtered['Metric'].unique()
        
        x = np.arange(len(comparisons))
        width = 0.25
        
        for i, metric in enumerate(metrics):
            metric_data = effect_df_filtered[effect_df_filtered['Metric'] == metric]
            values = []
            for comp in comparisons:
                comp_data = metric_data[metric_data['Comparison'] == comp]
                if len(comp_data) > 0:
                    # Average across workloads
                    values.append(comp_data['Effect_Size'].mean())
                else:
                    values.append(0)
            ax.bar(x + i*width, values, width, label=metric, alpha=0.8)
        
        ax.set_xlabel('Comparison', fontweight='bold')
        ax.set_ylabel("Cohen's d (Effect Size)", fontweight='bold')
        ax.set_title("Effect Sizes: AMOF vs Baselines", fontweight='bold', pad=15)
        ax.set_xticks(x + width)
        ax.set_xticklabels(comparisons, rotation=45, ha='right')
        ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=True)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/effect_sizes.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Effect sizes saved")
    
    def plot_pvalue_heatmap(self):
        """P-values Heatmap (Significance Matrix)"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Extract p-values
        pvalue_data = []
        for _, row in self.journal_table2.iterrows():
            pval = row.get('p-value', 1.0)
            if isinstance(pval, str):
                try:
                    pval = float(pval)
                except:
                    pval = 1.0
            pvalue_data.append({
                'Comparison': row['Comparison'],
                'Workload': row['Workload'],
                'Metric': row['Metric'],
                'P_Value': pval
            })
        
        pvalue_df = pd.DataFrame(pvalue_data)
        
        # Create heatmap data
        comparisons = pvalue_df['Comparison'].unique()
        metrics = pvalue_df['Metric'].unique()
        
        heatmap_data = []
        for comp in comparisons:
            row_data = []
            for metric in metrics:
                comp_metric_data = pvalue_df[(pvalue_df['Comparison'] == comp) & (pvalue_df['Metric'] == metric)]
                if len(comp_metric_data) > 0:
                    # Average p-value across workloads
                    avg_pval = comp_metric_data['P_Value'].mean()
                    row_data.append(avg_pval)
                else:
                    row_data.append(1.0)
            heatmap_data.append(row_data)
        
        heatmap_array = np.array(heatmap_data)
        
        im = ax.imshow(heatmap_array, cmap='RdYlGn_r', aspect='auto', vmin=0, vmax=0.05)
        
        ax.set_xticks(np.arange(len(metrics)))
        ax.set_yticks(np.arange(len(comparisons)))
        ax.set_xticklabels(metrics)
        ax.set_yticklabels(comparisons)
        
        # Add text annotations
        for i in range(len(comparisons)):
            for j in range(len(metrics)):
                pval = heatmap_array[i, j]
                text_color = 'white' if pval < 0.025 else 'black'
                significance = '***' if pval < 0.001 else '**' if pval < 0.01 else '*' if pval < 0.05 else 'ns'
                ax.text(j, i, f'{pval:.3f}\n{significance}', ha='center', va='center', 
                       color=text_color, fontweight='bold')
        
        ax.set_xlabel('Metric', fontweight='bold')
        ax.set_ylabel('Comparison', fontweight='bold')
        ax.set_title('Statistical Significance Heatmap (P-values)', fontweight='bold', pad=15)
        
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('P-value', fontweight='bold')
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/pvalue_heatmap.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ P-value heatmap saved")
    
    def plot_improvement_percentages(self):
        """Improvement Percentages Grouped Bar Chart"""
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Extract improvement percentages
        improvement_data = []
        for _, row in self.journal_table2.iterrows():
            diff_pct = row.get('Difference %', 0)
            if isinstance(diff_pct, str):
                diff_pct = float(diff_pct.replace('%', ''))
            improvement_data.append({
                'Comparison': row['Comparison'],
                'Workload': row['Workload'],
                'Metric': row['Metric'],
                'Improvement': diff_pct
            })
        
        improvement_df = pd.DataFrame(improvement_data)
        
        # Filter for key metrics
        key_metrics = ['CPU', 'Memory', 'Latency']
        improvement_df_filtered = improvement_df[improvement_df['Metric'].isin(key_metrics)]
        
        comparisons = improvement_df_filtered['Comparison'].unique()
        metrics = improvement_df_filtered['Metric'].unique()
        
        x = np.arange(len(comparisons))
        width = 0.25
        
        for i, metric in enumerate(metrics):
            metric_data = improvement_df_filtered[improvement_df_filtered['Metric'] == metric]
            values = []
            for comp in comparisons:
                comp_data = metric_data[metric_data['Comparison'] == comp]
                if len(comp_data) > 0:
                    # Average across workloads
                    values.append(comp_data['Improvement'].mean())
                else:
                    values.append(0)
            ax.bar(x + i*width, values, width, label=metric, alpha=0.8)
        
        ax.set_xlabel('Comparison', fontweight='bold')
        ax.set_ylabel('Improvement (%)', fontweight='bold')
        ax.set_title('AMOF Improvement Over Baselines', fontweight='bold', pad=15)
        ax.set_xticks(x + width)
        ax.set_xticklabels(comparisons, rotation=45, ha='right')
        ax.legend(loc='upper right', frameon=True, fancybox=True, shadow=True)
        ax.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/improvement_percentages.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Improvement percentages saved")
    
    def plot_box_plots(self):
        """Box Plots for Distribution Comparison"""
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        # Load raw data for box plots
        raw_data = []
        for file in os.listdir(self.input_dir.replace('analysis', 'raw')):
            if file.endswith('.csv') and file.startswith('EXP_') and '_coupling' not in file:
                df = pd.read_csv(f"{self.input_dir.replace('analysis', 'raw')}/{file}")
                exp_name = file.replace('.csv', '')
                parts = exp_name.split('_')
                if len(parts) >= 3:
                    approach = parts[1]
                    workload = parts[2]
                    if 'cpu_usage' in df.columns:
                        raw_data.append({
                            'Approach': approach,
                            'Workload': workload,
                            'CPU': df['cpu_usage'].values,
                            'Memory': df['memory_bytes'].values / 1e6 if 'memory_bytes' in df.columns else [],
                            'Latency': df['latency_p95'].values if 'latency_p95' in df.columns else []
                        })
        
        # CPU Box Plot
        ax = axes[0, 0]
        cpu_data_list = []
        labels_list = []
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            approach_data = [d['CPU'] for d in raw_data if d['Approach'] == approach]
            if approach_data:
                cpu_data_list.append(np.concatenate(approach_data))
                labels_list.append(approach)
        
        if cpu_data_list:
            bp = ax.boxplot(cpu_data_list, labels=labels_list, patch_artist=True)
            for patch, approach in zip(bp['boxes'], labels_list):
                patch.set_facecolor(self.colors.get(approach, 'gray'))
                patch.set_alpha(0.7)
            ax.set_ylabel('CPU Usage (cores)', fontweight='bold')
            ax.set_title('CPU Usage Distribution', fontweight='bold')
            ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        
        # Memory Box Plot
        ax = axes[0, 1]
        mem_data_list = []
        labels_list = []
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            approach_data = [d['Memory'] for d in raw_data if d['Approach'] == approach and len(d['Memory']) > 0]
            if approach_data:
                mem_data_list.append(np.concatenate(approach_data))
                labels_list.append(approach)
        
        if mem_data_list:
            bp = ax.boxplot(mem_data_list, labels=labels_list, patch_artist=True)
            for patch, approach in zip(bp['boxes'], labels_list):
                patch.set_facecolor(self.colors.get(approach, 'gray'))
                patch.set_alpha(0.7)
            ax.set_ylabel('Memory Usage (MB)', fontweight='bold')
            ax.set_title('Memory Usage Distribution', fontweight='bold')
            ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        
        # Latency Box Plot
        ax = axes[1, 0]
        lat_data_list = []
        labels_list = []
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            approach_data = [d['Latency'] for d in raw_data if d['Approach'] == approach and len(d['Latency']) > 0]
            if approach_data:
                lat_data_list.append(np.concatenate(approach_data))
                labels_list.append(approach)
        
        if lat_data_list:
            bp = ax.boxplot(lat_data_list, labels=labels_list, patch_artist=True)
            for patch, approach in zip(bp['boxes'], labels_list):
                patch.set_facecolor(self.colors.get(approach, 'gray'))
                patch.set_alpha(0.7)
            ax.set_ylabel('Latency (ms)', fontweight='bold')
            ax.set_title('Latency Distribution', fontweight='bold')
            ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        
        # Design Quality Box Plot (if available)
        ax = axes[1, 1]
        design_data_list = []
        labels_list = []
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            approach_data = self.results_df[self.results_df['Approach'] == approach]
            if len(approach_data) > 0:
                # Calculate design quality: (1-coupling) * cohesion * (1-|granularity-0.5|)
                coupling = approach_data['Coupling_Mean'].values
                cohesion = approach_data['Cohesion_Mean'].values
                granularity = approach_data['Granularity_Mean'].values
                design_quality = (1 - coupling) * cohesion * (1 - np.abs(granularity - 0.5))
                design_data_list.append(design_quality)
                labels_list.append(approach)
        
        if design_data_list:
            bp = ax.boxplot(design_data_list, labels=labels_list, patch_artist=True)
            for patch, approach in zip(bp['boxes'], labels_list):
                patch.set_facecolor(self.colors.get(approach, 'gray'))
                patch.set_alpha(0.7)
            ax.set_ylabel('Design Quality Score', fontweight='bold')
            ax.set_title('Design Quality Distribution', fontweight='bold')
            ax.grid(True, alpha=0.3, linestyle='--', axis='y')
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/box_plots.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Box plots saved")
    
    def plot_radar_chart(self):
        """Radar/Spider Chart for Multi-Metric Comparison"""
        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
        
        # Normalize metrics to 0-1 scale for radar chart
        metrics = ['CPU', 'Memory', 'Latency', 'Throughput', 'Coupling', 'Cohesion']
        
        # Get average values per approach
        approach_data = {}
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            approach_df = self.journal_table1[self.journal_table1['Approach'] == approach]
            if len(approach_df) > 0:
                # Normalize each metric
                cpu_vals = []
                mem_vals = []
                lat_vals = []
                for _, row in approach_df.iterrows():
                    cpu_str = row['CPU (cores)']
                    cpu_vals.append(float(cpu_str.split(' ± ')[0]))
                    mem_str = row['Memory (MB)']
                    mem_vals.append(float(mem_str.split(' ± ')[0]))
                    lat_str = row['Latency (ms)']
                    lat_vals.append(float(lat_str.split(' ± ')[0]))
                
                # Normalize to 0-1 (inverse for CPU, Memory, Latency - lower is better)
                max_cpu = max([max(cpu_vals) for cpu_vals in [cpu_vals]]) if cpu_vals else 1
                max_mem = max([max(mem_vals) for mem_vals in [mem_vals]]) if mem_vals else 1
                max_lat = max([max(lat_vals) for lat_vals in [lat_vals]]) if lat_vals else 1
                
                approach_data[approach] = {
                    'CPU': 1 - (np.mean(cpu_vals) / max_cpu) if max_cpu > 0 else 0,
                    'Memory': 1 - (np.mean(mem_vals) / max_mem) if max_mem > 0 else 0,
                    'Latency': 1 - (np.mean(lat_vals) / max_lat) if max_lat > 0 else 0,
                }
        
        # Create radar chart
        angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist()
        angles += angles[:1]  # Complete the circle
        
        for approach in ['STATIC', 'HPA', 'RULE_BASED', 'AMOF']:
            if approach in approach_data:
                values = [
                    approach_data[approach].get('CPU', 0),
                    approach_data[approach].get('Memory', 0),
                    approach_data[approach].get('Latency', 0),
                    0.5,  # Throughput placeholder
                    0.5,  # Coupling placeholder
                    0.5   # Cohesion placeholder
                ]
                values += values[:1]  # Complete the circle
                ax.plot(angles, values, 'o-', linewidth=2, label=approach, color=self.colors[approach])
                ax.fill(angles, values, alpha=0.25, color=self.colors[approach])
        
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(metrics)
        ax.set_ylim(0, 1)
        ax.set_title('Multi-Metric Comparison (Radar Chart)', fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), frameon=True, fancybox=True, shadow=True)
        ax.grid(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/radar_chart.svg", format='svg', bbox_inches='tight')
        plt.close()
        print(f"✓ Radar chart saved")
    
    def generate_all_visualizations(self):
        """Generate all visualizations"""
        print("="*60)
        print("GENERATING JOURNAL-QUALITY SVG VISUALIZATIONS")
        print("="*60)
        
        self.plot_cpu_comparison()
        self.plot_memory_comparison()
        self.plot_latency_comparison()
        self.plot_design_metrics_comparison()
        self.plot_network_comparison()
        self.plot_throughput_comparison()
        self.plot_resource_utilization()
        self.plot_scaling_behavior()
        self.plot_effect_sizes()
        self.plot_pvalue_heatmap()
        self.plot_improvement_percentages()
        self.plot_box_plots()
        self.plot_radar_chart()
        
        print("\n" + "="*60)
        print(f"✓ All visualizations saved to {self.output_dir}/")
        print("="*60)

if __name__ == "__main__":
    generator = SVGVisualizationGenerator()
    generator.generate_all_visualizations()

