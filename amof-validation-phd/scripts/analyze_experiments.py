#!/usr/bin/env python3
"""
Analyze and Compare Experiment Results
Generates comparison tables and plots for journal paper
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import json
import os
import argparse
from datetime import datetime
from scipy import stats
from scipy.stats import t

class ExperimentAnalyzer:
    def __init__(self, input_dir, output_dir):
        self.input_dir = input_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
    def load_all_experiments(self):
        """Load all experiment data"""
        print("="*60)
        print("Loading Experiment Data")
        print("="*60)
        
        experiments = {}
        for file in os.listdir(self.input_dir):
            # Skip coupling files - they're separate design metrics, not performance metrics
            if file.endswith('.csv') and file.startswith('EXP_') and '_coupling' not in file:
                df = pd.read_csv(f"{self.input_dir}/{file}")
                exp_name = file.replace('.csv', '')
                experiments[exp_name] = df
                print(f"  Loaded {exp_name}: {len(df)} samples")
        
        return experiments
    
    def calculate_metrics(self, df):
        """Calculate comprehensive performance metrics for an experiment"""
        metrics = {}
        
        # CPU metrics
        if 'cpu_usage' in df.columns:
            metrics['cpu_mean'] = df['cpu_usage'].mean()
            metrics['cpu_std'] = df['cpu_usage'].std()
            metrics['cpu_p50'] = df['cpu_usage'].quantile(0.50)
            metrics['cpu_p95'] = df['cpu_usage'].quantile(0.95)
            metrics['cpu_p99'] = df['cpu_usage'].quantile(0.99)
            metrics['cpu_max'] = df['cpu_usage'].max()
            metrics['cpu_min'] = df['cpu_usage'].min()
        
        # Memory metrics  
        if 'memory_bytes' in df.columns:
            memory_mb = df['memory_bytes'] / 1e6
            metrics['memory_mean_mb'] = memory_mb.mean()
            metrics['memory_std_mb'] = memory_mb.std()
            metrics['memory_p50_mb'] = memory_mb.quantile(0.50)
            metrics['memory_p95_mb'] = memory_mb.quantile(0.95)
            metrics['memory_p99_mb'] = memory_mb.quantile(0.99)
            metrics['memory_max_mb'] = memory_mb.max()
            metrics['memory_min_mb'] = memory_mb.min()
        
        # Latency metrics
        if 'latency_p95' in df.columns:
            metrics['latency_mean'] = df['latency_p95'].mean()
            metrics['latency_std'] = df['latency_p95'].std()
            metrics['latency_p50'] = df['latency_p95'].quantile(0.50)
            metrics['latency_p95'] = df['latency_p95'].quantile(0.95)
            metrics['latency_p99'] = df['latency_p95'].quantile(0.99)
            metrics['latency_max'] = df['latency_p95'].max()
            metrics['latency_min'] = df['latency_p95'].min()
        
        # Error rate
        if 'error_rate' in df.columns:
            metrics['error_rate'] = df['error_rate'].mean()
            metrics['error_rate_std'] = df['error_rate'].std()
        
        # Pod count (stability indicator)
        if 'pod_count' in df.columns:
            metrics['avg_pods'] = df['pod_count'].mean()
            metrics['pod_std'] = df['pod_count'].std()
            metrics['pod_changes'] = df['pod_count'].diff().abs().sum()
            metrics['pod_max'] = df['pod_count'].max()
            metrics['pod_min'] = df['pod_count'].min()
        
        # Network metrics
        if 'network_receive_bytes' in df.columns:
            metrics['network_rx_mean_mbps'] = df['network_receive_bytes'].mean() / 1e6
            metrics['network_rx_total_mb'] = df['network_receive_bytes'].sum() / 1e6
            metrics['network_rx_std'] = df['network_receive_bytes'].std() / 1e6
            metrics['network_rx_p95'] = df['network_receive_bytes'].quantile(0.95) / 1e6
        
        if 'network_transmit_bytes' in df.columns:
            metrics['network_tx_mean_mbps'] = df['network_transmit_bytes'].mean() / 1e6
            metrics['network_tx_total_mb'] = df['network_transmit_bytes'].sum() / 1e6
            metrics['network_tx_std'] = df['network_transmit_bytes'].std() / 1e6
            metrics['network_tx_p95'] = df['network_transmit_bytes'].quantile(0.95) / 1e6
        
        if 'network_receive_bytes' in df.columns and 'network_transmit_bytes' in df.columns:
            total_rx = df['network_receive_bytes'].mean() / 1e6
            total_tx = df['network_transmit_bytes'].mean() / 1e6
            metrics['network_total_mbps'] = total_rx + total_tx
        
        # Throughput metrics (if request rate available)
        if 'request_rate' in df.columns:
            metrics['throughput_mean'] = df['request_rate'].mean()
            metrics['throughput_std'] = df['request_rate'].std()
            metrics['throughput_p95'] = df['request_rate'].quantile(0.95)
            metrics['throughput_p99'] = df['request_rate'].quantile(0.99)
            metrics['throughput_max'] = df['request_rate'].max()
            metrics['throughput_min'] = df['request_rate'].min()
        
        # Resource utilization efficiency
        if 'cpu_usage' in df.columns and 'pod_count' in df.columns:
            # CPU utilization efficiency (assuming 1 CPU per pod allocated)
            avg_pods = df['pod_count'].mean()
            if avg_pods > 0:
                metrics['cpu_utilization_pct'] = (df['cpu_usage'].mean() / avg_pods) * 100
                metrics['cpu_efficiency'] = df['cpu_usage'].mean() / avg_pods  # CPU per pod
            else:
                metrics['cpu_utilization_pct'] = 0
                metrics['cpu_efficiency'] = 0
        
        if 'memory_bytes' in df.columns and 'pod_count' in df.columns:
            # Memory utilization (assuming ~100MB per pod allocated)
            allocated_memory_per_pod = 100  # MB
            avg_pods = df['pod_count'].mean()
            avg_memory_mb = df['memory_bytes'].mean() / 1e6
            if avg_pods > 0:
                metrics['memory_utilization_pct'] = (avg_memory_mb / (avg_pods * allocated_memory_per_pod)) * 100
                metrics['memory_efficiency_mb_per_pod'] = avg_memory_mb / avg_pods
            else:
                metrics['memory_utilization_pct'] = 0
                metrics['memory_efficiency_mb_per_pod'] = 0
        
        # Pod efficiency (requests per pod)
        if 'request_rate' in df.columns and 'pod_count' in df.columns:
            avg_pods = df['pod_count'].mean()
            avg_throughput = df['request_rate'].mean()
            if avg_pods > 0:
                metrics['requests_per_pod'] = avg_throughput / avg_pods
            else:
                metrics['requests_per_pod'] = 0
        
        # Scaling behavior metrics
        if 'pod_count' in df.columns:
            pod_changes = df['pod_count'].diff().abs()
            metrics['scaling_actions_count'] = (pod_changes > 0).sum()
            metrics['scaling_frequency'] = metrics['scaling_actions_count'] / len(df) if len(df) > 0 else 0
            metrics['pod_changes_total'] = pod_changes.sum()
            metrics['pod_changes_mean'] = pod_changes.mean()
            metrics['pod_changes_std'] = pod_changes.std()
        
        # Design metrics (if available)
        if 'coupling_score' in df.columns:
            metrics['coupling_mean'] = df['coupling_score'].mean()
            metrics['coupling_std'] = df['coupling_score'].std()
            metrics['coupling_max'] = df['coupling_score'].max()
            metrics['coupling_min'] = df['coupling_score'].min()
        
        if 'cohesion_score' in df.columns:
            metrics['cohesion_mean'] = df['cohesion_score'].mean()
            metrics['cohesion_std'] = df['cohesion_score'].std()
            metrics['cohesion_max'] = df['cohesion_score'].max()
            metrics['cohesion_min'] = df['cohesion_score'].min()
        
        if 'granularity_score' in df.columns:
            metrics['granularity_mean'] = df['granularity_score'].mean()
            metrics['granularity_std'] = df['granularity_score'].std()
            metrics['granularity_max'] = df['granularity_score'].max()
            metrics['granularity_min'] = df['granularity_score'].min()
        
        return metrics
    
    def calculate_confidence_interval(self, values, confidence=0.95):
        """Calculate confidence interval for a sample"""
        if len(values) < 2:
            return (np.mean(values), np.mean(values))
        
        mean = np.mean(values)
        std = np.std(values, ddof=1)  # Sample standard deviation
        n = len(values)
        se = std / np.sqrt(n)  # Standard error
        
        # t-distribution for small samples
        t_critical = t.ppf((1 + confidence) / 2, df=n-1)
        margin = t_critical * se
        
        return (mean - margin, mean + margin)
    
    def cohens_d(self, group1, group2):
        """Calculate Cohen's d effect size"""
        if len(group1) < 2 or len(group2) < 2:
            return np.nan
        
        n1, n2 = len(group1), len(group2)
        var1, var2 = np.var(group1, ddof=1), np.var(group2, ddof=1)
        
        # Pooled standard deviation
        pooled_std = np.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2))
        
        if pooled_std == 0:
            return np.nan
        
        d = (np.mean(group1) - np.mean(group2)) / pooled_std
        return d
    
    def paired_ttest(self, group1, group2):
        """Perform paired t-test"""
        if len(group1) != len(group2) or len(group1) < 2:
            return {'statistic': np.nan, 'pvalue': np.nan}
        
        try:
            t_stat, p_val = stats.ttest_rel(group1, group2)
            return {'statistic': t_stat, 'pvalue': p_val}
        except:
            return {'statistic': np.nan, 'pvalue': np.nan}
    
    def get_significance_stars(self, pvalue):
        """Get significance indicator stars"""
        if pd.isna(pvalue):
            return ''
        if pvalue < 0.001:
            return '***'
        elif pvalue < 0.01:
            return '**'
        elif pvalue < 0.05:
            return '*'
        else:
            return 'ns'
    
    def compare_approaches(self, experiments):
        """Compare different approaches"""
        print("\n" + "="*60)
        print("Comparing Approaches")
        print("="*60)
        
        # Group experiments by approach
        approaches = {
            'STATIC': {},
            'HPA': {},
            'RULE_BASED': {},
            'AMOF': {}
        }
        
        for exp_name, df in experiments.items():
            # Skip coupling files if they somehow got through
            if '_coupling' in exp_name:
                continue
                
            for approach in approaches.keys():
                if approach in exp_name:
                    workload = 'W1' if 'W1' in exp_name else ('W2' if 'W2' in exp_name else 'W3')
                    if workload not in approaches[approach]:
                        approaches[approach][workload] = []
                    metrics = self.calculate_metrics(df)
                    approaches[approach][workload].append(metrics)
                    break
        
        # Calculate average metrics per approach per workload with statistics
        results = []
        detailed_results = {}  # Store detailed data for statistical tests
        
        for approach, workloads in approaches.items():
            for workload, metrics_list in workloads.items():
                if metrics_list:
                    # Calculate mean, std, and CI for each metric
                    result_row = {
                        'Approach': approach,
                        'Workload': workload
                    }
                    
                    # Store raw values for statistical tests
                    key = f"{approach}_{workload}"
                    detailed_results[key] = {}
                    
                    for key_name in metrics_list[0].keys():
                        values = [m.get(key_name, 0) for m in metrics_list]
                        mean_val = np.mean(values)
                        std_val = np.std(values, ddof=1) if len(values) > 1 else 0
                        ci_lower, ci_upper = self.calculate_confidence_interval(values) if len(values) >= 2 else (mean_val, mean_val)
                        
                        # Store for statistical tests
                        detailed_results[key][key_name] = values
                        
                        # Add to result row
                        result_row[f'{key_name}_mean'] = mean_val
                        result_row[f'{key_name}_std'] = std_val
                        result_row[f'{key_name}_ci_lower'] = ci_lower
                        result_row[f'{key_name}_ci_upper'] = ci_upper
                    
                    # Main metrics (for backward compatibility)
                    result_row['CPU_Mean'] = result_row.get('cpu_mean_mean', 0)
                    result_row['CPU_Std'] = result_row.get('cpu_mean_std', 0)
                    result_row['CPU_CI_Lower'] = result_row.get('cpu_mean_ci_lower', 0)
                    result_row['CPU_CI_Upper'] = result_row.get('cpu_mean_ci_upper', 0)
                    result_row['CPU_P95'] = result_row.get('cpu_p95_mean', 0)
                    result_row['CPU_P99'] = result_row.get('cpu_p99_mean', 0)
                    
                    result_row['Memory_MB'] = result_row.get('memory_mean_mb_mean', 0)
                    result_row['Memory_Std'] = result_row.get('memory_mean_mb_std', 0)
                    result_row['Memory_CI_Lower'] = result_row.get('memory_mean_mb_ci_lower', 0)
                    result_row['Memory_CI_Upper'] = result_row.get('memory_mean_mb_ci_upper', 0)
                    result_row['Memory_P95'] = result_row.get('memory_p95_mb_mean', 0)
                    result_row['Memory_P99'] = result_row.get('memory_p99_mb_mean', 0)
                    
                    result_row['Latency_ms'] = result_row.get('latency_mean_mean', 0)
                    result_row['Latency_Std'] = result_row.get('latency_mean_std', 0)
                    result_row['Latency_CI_Lower'] = result_row.get('latency_mean_ci_lower', 0)
                    result_row['Latency_CI_Upper'] = result_row.get('latency_mean_ci_upper', 0)
                    result_row['Latency_P50'] = result_row.get('latency_p50_mean', 0)
                    result_row['Latency_P95'] = result_row.get('latency_p95_mean', 0)
                    result_row['Latency_P99'] = result_row.get('latency_p99_mean', 0)
                    
                    result_row['Error_Rate'] = result_row.get('error_rate_mean', 0)
                    result_row['Error_Rate_Std'] = result_row.get('error_rate_std', 0)
                    
                    result_row['Avg_Pods'] = result_row.get('avg_pods_mean', 0)
                    result_row['Pod_Std'] = result_row.get('pod_std_mean', 0)
                    
                    # Network metrics
                    result_row['Network_RX_MBps'] = result_row.get('network_rx_mean_mbps_mean', 0)
                    result_row['Network_TX_MBps'] = result_row.get('network_tx_mean_mbps_mean', 0)
                    result_row['Network_Total_MBps'] = result_row.get('network_total_mbps_mean', 0)
                    
                    # Throughput metrics
                    result_row['Throughput_RPS'] = result_row.get('throughput_mean_mean', 0)
                    result_row['Throughput_Std'] = result_row.get('throughput_std_mean', 0)
                    result_row['Throughput_P95'] = result_row.get('throughput_p95_mean', 0)
                    
                    # Resource utilization efficiency
                    result_row['CPU_Utilization_%'] = result_row.get('cpu_utilization_pct_mean', 0)
                    result_row['Memory_Utilization_%'] = result_row.get('memory_utilization_pct_mean', 0)
                    result_row['Requests_Per_Pod'] = result_row.get('requests_per_pod_mean', 0)
                    
                    # Scaling behavior metrics
                    result_row['Scaling_Actions'] = result_row.get('scaling_actions_count_mean', 0)
                    result_row['Scaling_Frequency'] = result_row.get('scaling_frequency_mean', 0)
                    result_row['Pod_Changes_Total'] = result_row.get('pod_changes_total_mean', 0)
                    
                    # Design metrics
                    result_row['Coupling_Mean'] = result_row.get('coupling_mean_mean', 0)
                    result_row['Cohesion_Mean'] = result_row.get('cohesion_mean_mean', 0)
                    result_row['Granularity_Mean'] = result_row.get('granularity_mean_mean', 0)
                    
                    results.append(result_row)
        
        # Store detailed results for later statistical tests
        self.detailed_results = detailed_results
        
        results_df = pd.DataFrame(results)
        
        # Create simplified version for backward compatibility
        simple_df = results_df[['Approach', 'Workload', 'CPU_Mean', 'CPU_P95', 'Memory_MB', 
                                'Latency_ms', 'Error_Rate', 'Avg_Pods']].copy()
        
        # Save both detailed and simple versions
        results_df.to_csv(f"{self.output_dir}/approach_comparison_detailed.csv", index=False)
        simple_df.to_csv(f"{self.output_dir}/approach_comparison.csv", index=False)
        
        # Print summary table
        print("\nPerformance Comparison (Average Across Runs with Statistics):")
        print(simple_df.to_string())
        
        return results_df
    
    def analyze_scaling_behavior(self, experiments):
        """Analyze scaling behavior for AMOF experiments"""
        print("\n" + "="*60)
        print("SCALING BEHAVIOR ANALYSIS")
        print("="*60)
        
        scaling_data = []
        
        for exp_name, df in experiments.items():
            if 'AMOF' not in exp_name or '_coupling' in exp_name:
                continue
            
            workload = 'W1' if 'W1' in exp_name else ('W2' if 'W2' in exp_name else 'W3')
            run = 'RUN1' if 'RUN1' in exp_name else 'RUN2'
            
            if 'pod_count' in df.columns:
                pod_changes = df['pod_count'].diff().abs()
                scaling_actions = (pod_changes > 0).sum()
                total_changes = pod_changes.sum()
                avg_pods = df['pod_count'].mean()
                pod_std = df['pod_count'].std()
                
                # Calculate time between scaling actions
                scaling_indices = df.index[pod_changes > 0].tolist()
                if len(scaling_indices) > 1:
                    time_between_scales = []
                    for i in range(1, len(scaling_indices)):
                        time_diff = scaling_indices[i] - scaling_indices[i-1]
                        time_between_scales.append(time_diff)
                    avg_time_between_scales = np.mean(time_between_scales) if time_between_scales else 0
                else:
                    avg_time_between_scales = 0
                
                scaling_data.append({
                    'Experiment': exp_name,
                    'Workload': workload,
                    'Run': run,
                    'Scaling_Actions': scaling_actions,
                    'Total_Pod_Changes': total_changes,
                    'Scaling_Frequency': scaling_actions / len(df) if len(df) > 0 else 0,
                    'Avg_Pods': avg_pods,
                    'Pod_Std': pod_std,
                    'Pod_Min': df['pod_count'].min(),
                    'Pod_Max': df['pod_count'].max(),
                    'Avg_Time_Between_Scales': avg_time_between_scales,
                    'Experiment_Duration': len(df) * 10  # Assuming 10s intervals
                })
        
        if scaling_data:
            scaling_df = pd.DataFrame(scaling_data)
            scaling_df.to_csv(f"{self.output_dir}/scaling_behavior.csv", index=False)
            print(f"\n✓ Scaling behavior analysis saved to {self.output_dir}/scaling_behavior.csv")
            print("\nScaling Behavior Summary:")
            print(scaling_df.to_string(index=False))
            
            # Calculate averages per workload
            if len(scaling_df) > 0:
                print("\nAverage Scaling Behavior by Workload:")
                workload_avg = scaling_df.groupby('Workload').agg({
                    'Scaling_Actions': 'mean',
                    'Scaling_Frequency': 'mean',
                    'Avg_Pods': 'mean',
                    'Pod_Std': 'mean',
                    'Pod_Min': 'mean',
                    'Pod_Max': 'mean'
                }).round(3)
                print(workload_avg.to_string())
            
            return scaling_df
        
        print("⚠ No AMOF scaling data found")
        return None
    
    def generate_plots(self, results_df):
        """Generate comparison plots"""
        print("\n" + "="*60)
        print("Generating Plots")
        print("="*60)
        
        # Set style
        sns.set_style("whitegrid")
        
        # Create figure with subplots
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        
        # 1. CPU Usage Comparison
        pivot_cpu = results_df.pivot(index='Workload', columns='Approach', values='CPU_Mean')
        pivot_cpu.plot(kind='bar', ax=axes[0, 0])
        axes[0, 0].set_title('Average CPU Usage')
        axes[0, 0].set_ylabel('CPU Cores')
        axes[0, 0].legend(loc='upper left')
        
        # 2. Memory Usage Comparison
        pivot_mem = results_df.pivot(index='Workload', columns='Approach', values='Memory_MB')
        pivot_mem.plot(kind='bar', ax=axes[0, 1])
        axes[0, 1].set_title('Average Memory Usage')
        axes[0, 1].set_ylabel('Memory (MB)')
        axes[0, 1].legend(loc='upper left')
        
        # 3. Latency Comparison
        pivot_lat = results_df.pivot(index='Workload', columns='Approach', values='Latency_ms')
        pivot_lat.plot(kind='bar', ax=axes[0, 2])
        axes[0, 2].set_title('Average Latency')
        axes[0, 2].set_ylabel('Latency (ms)')
        axes[0, 2].legend(loc='upper left')
        
        # 4. CPU P95 Comparison
        pivot_cpu_p95 = results_df.pivot(index='Workload', columns='Approach', values='CPU_P95')
        pivot_cpu_p95.plot(kind='bar', ax=axes[1, 0])
        axes[1, 0].set_title('95th Percentile CPU Usage')
        axes[1, 0].set_ylabel('CPU Cores')
        axes[1, 0].legend(loc='upper left')
        
        # 5. Pod Count (Scalability)
        pivot_pods = results_df.pivot(index='Workload', columns='Approach', values='Avg_Pods')
        pivot_pods.plot(kind='bar', ax=axes[1, 1])
        axes[1, 1].set_title('Average Pod Count')
        axes[1, 1].set_ylabel('Number of Pods')
        axes[1, 1].legend(loc='upper left')
        
        # 6. Overall Performance Score
        # Calculate composite score (lower is better)
        results_df['Score'] = (
            results_df['CPU_Mean'] * 0.3 +
            results_df['Memory_MB'] / 1000 * 0.2 +
            results_df['Latency_ms'] / 1000 * 0.3 +
            results_df['Error_Rate'] * 100 * 0.2
        )
        pivot_score = results_df.pivot(index='Workload', columns='Approach', values='Score')
        pivot_score.plot(kind='bar', ax=axes[1, 2])
        axes[1, 2].set_title('Overall Performance Score (Lower is Better)')
        axes[1, 2].set_ylabel('Composite Score')
        axes[1, 2].legend(loc='upper left')
        
        plt.tight_layout()
        plt.savefig(f"{self.output_dir}/performance_comparison.png", dpi=150)
        print(f"  ✓ Saved performance comparison plot")
        
    def analyze_adaptations(self):
        """Analyze AMOF adaptations if available"""
        adaptation_files = [f for f in os.listdir(self.input_dir) 
                          if f.endswith('_adaptations.json')]
        
        if not adaptation_files:
            print("\nNo AMOF adaptation logs found")
            return
        
        print("\n" + "="*60)
        print("AMOF Adaptation Analysis")
        print("="*60)
        
        all_adaptations = []
        for file in adaptation_files:
            with open(f"{self.input_dir}/{file}", 'r') as f:
                adaptations = json.load(f)
                all_adaptations.extend(adaptations)
        
        if all_adaptations:
            df = pd.DataFrame(all_adaptations)
            
            print(f"\nTotal adaptations: {len(df)}")
            print(f"Services adapted: {df['service'].nunique()}")
            print(f"Scale-up actions: {(df['action'] == 'scale_up').sum()}")
            print(f"Scale-down actions: {(df['action'] == 'scale_down').sum()}")
            
            # Save adaptation summary
            df.to_csv(f"{self.output_dir}/amof_adaptations.csv", index=False)
            print(f"\n✓ Adaptation details saved to amof_adaptations.csv")
    
    def pairwise_comparison(self, results_df, baseline, target):
        """Generate pairwise comparison with statistical tests"""
        comparison_data = []
        
        for workload in ['W1', 'W2', 'W3']:
            wl_data = results_df[results_df['Workload'] == workload]
            
            baseline_data = wl_data[wl_data['Approach'] == baseline]
            target_data = wl_data[wl_data['Approach'] == target]
            
            if len(baseline_data) > 0 and len(target_data) > 0:
                baseline_row = baseline_data.iloc[0]
                target_row = target_data.iloc[0]
                
                # Get raw values for statistical tests
                baseline_key = f"{baseline}_{workload}"
                target_key = f"{target}_{workload}"
                
                # Calculate improvements (positive = better) with zero checks
                if baseline_row['CPU_Mean'] > 0:
                    cpu_improvement = ((baseline_row['CPU_Mean'] - target_row['CPU_Mean']) / baseline_row['CPU_Mean']) * 100
                else:
                    cpu_improvement = 0.0 if target_row['CPU_Mean'] == 0 else float('inf')
                
                if baseline_row['Memory_MB'] > 0:
                    mem_improvement = ((baseline_row['Memory_MB'] - target_row['Memory_MB']) / baseline_row['Memory_MB']) * 100
                else:
                    mem_improvement = 0.0 if target_row['Memory_MB'] == 0 else float('inf')
                
                if baseline_row['Latency_ms'] > 0:
                    lat_improvement = ((baseline_row['Latency_ms'] - target_row['Latency_ms']) / baseline_row['Latency_ms']) * 100
                else:
                    lat_improvement = 0.0 if target_row['Latency_ms'] == 0 else float('inf')
                
                error_improvement = ((baseline_row['Error_Rate'] - target_row['Error_Rate']) / (baseline_row['Error_Rate'] + 0.001)) * 100
                
                # Statistical tests
                cpu_test = self.paired_ttest(
                    self.detailed_results.get(baseline_key, {}).get('cpu_mean', []),
                    self.detailed_results.get(target_key, {}).get('cpu_mean', [])
                ) if baseline_key in self.detailed_results and target_key in self.detailed_results else {'statistic': np.nan, 'pvalue': np.nan}
                
                mem_test = self.paired_ttest(
                    self.detailed_results.get(baseline_key, {}).get('memory_mean_mb', []),
                    self.detailed_results.get(target_key, {}).get('memory_mean_mb', [])
                ) if baseline_key in self.detailed_results and target_key in self.detailed_results else {'statistic': np.nan, 'pvalue': np.nan}
                
                lat_test = self.paired_ttest(
                    self.detailed_results.get(baseline_key, {}).get('latency_mean', []),
                    self.detailed_results.get(target_key, {}).get('latency_mean', [])
                ) if baseline_key in self.detailed_results and target_key in self.detailed_results else {'statistic': np.nan, 'pvalue': np.nan}
                
                # Effect sizes
                cpu_d = self.cohens_d(
                    self.detailed_results.get(baseline_key, {}).get('cpu_mean', []),
                    self.detailed_results.get(target_key, {}).get('cpu_mean', [])
                ) if baseline_key in self.detailed_results and target_key in self.detailed_results else np.nan
                
                mem_d = self.cohens_d(
                    self.detailed_results.get(baseline_key, {}).get('memory_mean_mb', []),
                    self.detailed_results.get(target_key, {}).get('memory_mean_mb', [])
                ) if baseline_key in self.detailed_results and target_key in self.detailed_results else np.nan
                
                lat_d = self.cohens_d(
                    self.detailed_results.get(baseline_key, {}).get('latency_mean', []),
                    self.detailed_results.get(target_key, {}).get('latency_mean', [])
                ) if baseline_key in self.detailed_results and target_key in self.detailed_results else np.nan
                
                # Handle inf values for CSV export
                cpu_imp_str = 'N/A' if cpu_improvement == float('inf') or cpu_improvement == float('-inf') else cpu_improvement
                mem_imp_str = 'N/A' if mem_improvement == float('inf') or mem_improvement == float('-inf') else mem_improvement
                lat_imp_str = 'N/A' if lat_improvement == float('inf') or lat_improvement == float('-inf') else lat_improvement
                
                comparison_data.append({
                    'Workload': workload,
                    'Baseline': baseline,
                    'Target': target,
                    'CPU_Improvement_%': cpu_imp_str,
                    'CPU_PValue': cpu_test['pvalue'],
                    'CPU_Significance': self.get_significance_stars(cpu_test['pvalue']),
                    'CPU_EffectSize': cpu_d,
                    'Memory_Improvement_%': mem_imp_str,
                    'Memory_PValue': mem_test['pvalue'],
                    'Memory_Significance': self.get_significance_stars(mem_test['pvalue']),
                    'Memory_EffectSize': mem_d,
                    'Latency_Improvement_%': lat_imp_str,
                    'Latency_PValue': lat_test['pvalue'],
                    'Latency_Significance': self.get_significance_stars(lat_test['pvalue']),
                    'Latency_EffectSize': lat_d,
                    'Error_Improvement_%': error_improvement,
                    'Baseline_CPU': baseline_row['CPU_Mean'],
                    'Baseline_CPU_Std': baseline_row.get('CPU_Std', 0),
                    'Baseline_CPU_CI': f"[{baseline_row.get('CPU_CI_Lower', 0):.6f}, {baseline_row.get('CPU_CI_Upper', 0):.6f}]",
                    'Target_CPU': target_row['CPU_Mean'],
                    'Target_CPU_Std': target_row.get('CPU_Std', 0),
                    'Target_CPU_CI': f"[{target_row.get('CPU_CI_Lower', 0):.6f}, {target_row.get('CPU_CI_Upper', 0):.6f}]",
                    'Baseline_Latency': baseline_row['Latency_ms'],
                    'Baseline_Latency_Std': baseline_row.get('Latency_Std', 0),
                    'Baseline_Latency_CI': f"[{baseline_row.get('Latency_CI_Lower', 0):.2f}, {baseline_row.get('Latency_CI_Upper', 0):.2f}]",
                    'Target_Latency': target_row['Latency_ms'],
                    'Target_Latency_Std': target_row.get('Latency_Std', 0),
                    'Target_Latency_CI': f"[{target_row.get('Latency_CI_Lower', 0):.2f}, {target_row.get('Latency_CI_Upper', 0):.2f}]",
                })
        
        return pd.DataFrame(comparison_data)
    
    def generate_pairwise_comparisons(self, results_df):
        """Generate explicit pairwise comparisons: Static vs AMOF, HPA vs AMOF, Rule-Based vs AMOF"""
        print("\n" + "="*60)
        print("PAIRWISE COMPARISONS: BASELINES vs AMOF")
        print("="*60)
        
        comparisons = {}
        
        # Static vs AMOF
        if 'STATIC' in results_df['Approach'].values and 'AMOF' in results_df['Approach'].values:
            static_vs_amof = self.pairwise_comparison(results_df, 'STATIC', 'AMOF')
            comparisons['STATIC_vs_AMOF'] = static_vs_amof
            print("\n📊 STATIC vs AMOF Comparison:")
            print(static_vs_amof.to_string(index=False))
            static_vs_amof.to_csv(f"{self.output_dir}/STATIC_vs_AMOF.csv", index=False)
        
        # HPA vs AMOF
        if 'HPA' in results_df['Approach'].values and 'AMOF' in results_df['Approach'].values:
            hpa_vs_amof = self.pairwise_comparison(results_df, 'HPA', 'AMOF')
            comparisons['HPA_vs_AMOF'] = hpa_vs_amof
            print("\n📊 HPA vs AMOF Comparison:")
            print(hpa_vs_amof.to_string(index=False))
            hpa_vs_amof.to_csv(f"{self.output_dir}/HPA_vs_AMOF.csv", index=False)
        
        # Rule-Based vs AMOF
        if 'RULE_BASED' in results_df['Approach'].values and 'AMOF' in results_df['Approach'].values:
            rule_vs_amof = self.pairwise_comparison(results_df, 'RULE_BASED', 'AMOF')
            comparisons['RULE_BASED_vs_AMOF'] = rule_vs_amof
            print("\n📊 RULE-BASED vs AMOF Comparison:")
            print(rule_vs_amof.to_string(index=False))
            rule_vs_amof.to_csv(f"{self.output_dir}/RULE_BASED_vs_AMOF.csv", index=False)
        
        # Generate summary table
        if comparisons:
            summary_rows = []
            for comp_name, comp_df in comparisons.items():
                for _, row in comp_df.iterrows():
                    summary_rows.append({
                        'Comparison': comp_name.replace('_vs_AMOF', ' vs AMOF'),
                        'Workload': row['Workload'],
                        'CPU_Improvement_%': row['CPU_Improvement_%'],
                        'Memory_Improvement_%': row['Memory_Improvement_%'],
                        'Latency_Improvement_%': row['Latency_Improvement_%'],
                        'Error_Improvement_%': row['Error_Improvement_%'],
                    })
            
            summary_df = pd.DataFrame(summary_rows)
            summary_df.to_csv(f"{self.output_dir}/all_pairwise_comparisons.csv", index=False)
            print(f"\n✓ All pairwise comparisons saved to all_pairwise_comparisons.csv")
        
        return comparisons
    
    def generate_statistical_analysis(self, results_df):
        """Generate comprehensive statistical analysis tables"""
        print("\n" + "="*60)
        print("COMPREHENSIVE STATISTICAL ANALYSIS")
        print("="*60)
        
        # Table 1: Detailed metrics with SD and CI
        detailed_table = []
        for _, row in results_df.iterrows():
            detailed_table.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'CPU_Mean_SD': f"{row['CPU_Mean']:.6f} ± {row.get('CPU_Std', 0):.6f}",
                'CPU_CI_95': f"[{row.get('CPU_CI_Lower', 0):.6f}, {row.get('CPU_CI_Upper', 0):.6f}]",
                'CPU_P95': f"{row.get('CPU_P95', 0):.6f}",
                'CPU_P99': f"{row.get('CPU_P99', 0):.6f}",
                'Memory_Mean_SD': f"{row['Memory_MB']:.2f} ± {row.get('Memory_Std', 0):.2f}",
                'Memory_CI_95': f"[{row.get('Memory_CI_Lower', 0):.2f}, {row.get('Memory_CI_Upper', 0):.2f}]",
                'Memory_P95': f"{row.get('Memory_P95', 0):.2f}",
                'Memory_P99': f"{row.get('Memory_P99', 0):.2f}",
                'Latency_Mean_SD': f"{row['Latency_ms']:.2f} ± {row.get('Latency_Std', 0):.2f}",
                'Latency_CI_95': f"[{row.get('Latency_CI_Lower', 0):.2f}, {row.get('Latency_CI_Upper', 0):.2f}]",
                'Latency_P50': f"{row.get('Latency_P50', 0):.2f}",
                'Latency_P95': f"{row.get('Latency_P95', 0):.2f}",
                'Latency_P99': f"{row.get('Latency_P99', 0):.2f}",
                'Error_Rate': f"{row['Error_Rate']:.6f}",
                'Avg_Pods': f"{row['Avg_Pods']:.3f} ± {row.get('Pod_Std', 0):.3f}",
            })
        
        detailed_df = pd.DataFrame(detailed_table)
        detailed_df.to_csv(f"{self.output_dir}/detailed_statistics.csv", index=False)
        print(f"\n✓ Detailed statistics table saved")
        
        # Table 2: Statistical comparisons with tests
        stat_comparisons = []
        for baseline in ['STATIC', 'HPA', 'RULE_BASED']:
            for workload in ['W1', 'W2', 'W3']:
                baseline_key = f"{baseline}_{workload}"
                amof_key = f"AMOF_{workload}"
                
                if baseline_key in self.detailed_results and amof_key in self.detailed_results:
                    # CPU comparison
                    cpu_baseline = self.detailed_results[baseline_key].get('cpu_mean', [])
                    cpu_amof = self.detailed_results[amof_key].get('cpu_mean', [])
                    
                    if len(cpu_baseline) >= 2 and len(cpu_amof) >= 2:
                        cpu_test = self.paired_ttest(cpu_baseline, cpu_amof)
                        cpu_d = self.cohens_d(cpu_baseline, cpu_amof)
                        cpu_ci = self.calculate_confidence_interval([np.mean(cpu_amof) - np.mean(cpu_baseline)])
                        
                        # Memory comparison
                        mem_baseline = self.detailed_results[baseline_key].get('memory_mean_mb', [])
                        mem_amof = self.detailed_results[amof_key].get('memory_mean_mb', [])
                        mem_test = self.paired_ttest(mem_baseline, mem_amof)
                        mem_d = self.cohens_d(mem_baseline, mem_amof)
                        
                        # Latency comparison
                        lat_baseline = self.detailed_results[baseline_key].get('latency_mean', [])
                        lat_amof = self.detailed_results[amof_key].get('latency_mean', [])
                        lat_test = self.paired_ttest(lat_baseline, lat_amof)
                        lat_d = self.cohens_d(lat_baseline, lat_amof)
                        
                        stat_comparisons.append({
                            'Comparison': f'{baseline} vs AMOF',
                            'Workload': workload,
                            'Metric': 'CPU',
                            'Baseline_Mean': np.mean(cpu_baseline),
                            'AMOF_Mean': np.mean(cpu_amof),
                            'Difference': np.mean(cpu_amof) - np.mean(cpu_baseline),
                            'Difference_%': ((np.mean(cpu_amof) - np.mean(cpu_baseline)) / np.mean(cpu_baseline)) * 100 if np.mean(cpu_baseline) > 0 else np.nan,
                            'T_Statistic': cpu_test['statistic'],
                            'P_Value': cpu_test['pvalue'],
                            'Significance': self.get_significance_stars(cpu_test['pvalue']),
                            'Cohens_D': cpu_d,
                            'Effect_Size': 'Large' if abs(cpu_d) > 0.8 else ('Medium' if abs(cpu_d) > 0.5 else ('Small' if abs(cpu_d) > 0.2 else 'Negligible')),
                        })
                        
                        stat_comparisons.append({
                            'Comparison': f'{baseline} vs AMOF',
                            'Workload': workload,
                            'Metric': 'Memory',
                            'Baseline_Mean': np.mean(mem_baseline),
                            'AMOF_Mean': np.mean(mem_amof),
                            'Difference': np.mean(mem_amof) - np.mean(mem_baseline),
                            'Difference_%': ((np.mean(mem_amof) - np.mean(mem_baseline)) / np.mean(mem_baseline)) * 100 if np.mean(mem_baseline) > 0 else np.nan,
                            'T_Statistic': mem_test['statistic'],
                            'P_Value': mem_test['pvalue'],
                            'Significance': self.get_significance_stars(mem_test['pvalue']),
                            'Cohens_D': mem_d,
                            'Effect_Size': 'Large' if abs(mem_d) > 0.8 else ('Medium' if abs(mem_d) > 0.5 else ('Small' if abs(mem_d) > 0.2 else 'Negligible')),
                        })
                        
                        stat_comparisons.append({
                            'Comparison': f'{baseline} vs AMOF',
                            'Workload': workload,
                            'Metric': 'Latency',
                            'Baseline_Mean': np.mean(lat_baseline),
                            'AMOF_Mean': np.mean(lat_amof),
                            'Difference': np.mean(lat_amof) - np.mean(lat_baseline),
                            'Difference_%': ((np.mean(lat_amof) - np.mean(lat_baseline)) / np.mean(lat_baseline)) * 100 if np.mean(lat_baseline) > 0 else np.nan,
                            'T_Statistic': lat_test['statistic'],
                            'P_Value': lat_test['pvalue'],
                            'Significance': self.get_significance_stars(lat_test['pvalue']),
                            'Cohens_D': lat_d,
                            'Effect_Size': 'Large' if abs(lat_d) > 0.8 else ('Medium' if abs(lat_d) > 0.5 else ('Small' if abs(lat_d) > 0.2 else 'Negligible')),
                        })
        
        stat_df = pd.DataFrame(stat_comparisons)
        if len(stat_df) > 0:
            stat_df.to_csv(f"{self.output_dir}/statistical_tests.csv", index=False)
            print(f"✓ Statistical tests table saved ({len(stat_df)} comparisons)")
            print(f"\nStatistical Significance Legend:")
            print(f"  *** p < 0.001 (highly significant)")
            print(f"  **  p < 0.01  (very significant)")
            print(f"  *   p < 0.05  (significant)")
            print(f"  ns  p >= 0.05 (not significant)")
            print(f"\nEffect Size Interpretation:")
            print(f"  Large: |d| > 0.8")
            print(f"  Medium: 0.5 < |d| <= 0.8")
            print(f"  Small: 0.2 < |d| <= 0.5")
            print(f"  Negligible: |d| <= 0.2")
        
        return stat_df
    
    def generate_summary(self, results_df):
        """Generate final summary for paper"""
        print("\n" + "="*60)
        print("FINAL SUMMARY FOR JOURNAL PAPER")
        print("="*60)
        
        # Generate pairwise comparisons
        comparisons = self.generate_pairwise_comparisons(results_df)
        
        # Calculate improvement percentages
        workloads = results_df['Workload'].unique()
        
        for workload in workloads:
            wl_data = results_df[results_df['Workload'] == workload]
            
            if len(wl_data) > 1:
                print(f"\n{workload} Workload Results:")
                
                # Get baseline (STATIC)
                static = wl_data[wl_data['Approach'] == 'STATIC'].iloc[0] if len(wl_data[wl_data['Approach'] == 'STATIC']) > 0 else None
                
                if static is not None:
                    for _, row in wl_data.iterrows():
                        if row['Approach'] != 'STATIC':
                            # Calculate improvements with zero checks
                            if static['CPU_Mean'] > 0:
                            cpu_improvement = (static['CPU_Mean'] - row['CPU_Mean']) / static['CPU_Mean'] * 100
                            else:
                                cpu_improvement = 0.0 if row['CPU_Mean'] == 0 else float('inf')
                            
                            if static['Memory_MB'] > 0:
                            mem_improvement = (static['Memory_MB'] - row['Memory_MB']) / static['Memory_MB'] * 100
                            else:
                                mem_improvement = 0.0 if row['Memory_MB'] == 0 else float('inf')
                            
                            if static['Latency_ms'] > 0:
                            lat_improvement = (static['Latency_ms'] - row['Latency_ms']) / static['Latency_ms'] * 100
                            else:
                                lat_improvement = 0.0 if row['Latency_ms'] == 0 else float('inf')
                            
                            print(f"  {row['Approach']} vs STATIC:")
                            if cpu_improvement == float('inf'):
                                print(f"    CPU: N/A (baseline is zero)")
                            else:
                            print(f"    CPU: {cpu_improvement:+.1f}%")
                            if mem_improvement == float('inf'):
                                print(f"    Memory: N/A (baseline is zero)")
                            else:
                            print(f"    Memory: {mem_improvement:+.1f}%")
                            if lat_improvement == float('inf'):
                                print(f"    Latency: N/A (baseline is zero)")
                            else:
                            print(f"    Latency: {lat_improvement:+.1f}%")
        
        # Save summary
        with open(f"{self.output_dir}/summary.txt", 'w') as f:
            f.write("EXPERIMENT SUMMARY\n")
            f.write("="*60 + "\n")
            f.write(f"Generated: {datetime.now()}\n")
            f.write(f"Total experiments analyzed: {len(results_df)}\n")
            f.write("\n" + results_df.to_string())
            f.write("\n\nPAIRWISE COMPARISONS:\n")
            f.write("="*60 + "\n")
            for comp_name, comp_df in comparisons.items():
                f.write(f"\n{comp_name}:\n")
                f.write(comp_df.to_string(index=False))
                f.write("\n")
        
        print(f"\n✓ Complete summary saved to {self.output_dir}/summary.txt")
    
    def generate_journal_tables(self, results_df, stat_df):
        """Generate journal-ready tables with proper formatting"""
        print("\n" + "="*60)
        print("GENERATING JOURNAL-READY TABLES")
        print("="*60)
        
        # Table 1: Main results table (Mean ± SD format)
        journal_table1 = []
        for _, row in results_df.iterrows():
            journal_table1.append({
                'Approach': row['Approach'],
                'Workload': row['Workload'],
                'CPU (cores)': f"{row['CPU_Mean']:.6f} ± {row.get('CPU_Std', 0):.6f}",
                'CPU 95% CI': f"[{row.get('CPU_CI_Lower', 0):.6f}, {row.get('CPU_CI_Upper', 0):.6f}]",
                'Memory (MB)': f"{row['Memory_MB']:.2f} ± {row.get('Memory_Std', 0):.2f}",
                'Memory 95% CI': f"[{row.get('Memory_CI_Lower', 0):.2f}, {row.get('Memory_CI_Upper', 0):.2f}]",
                'Latency (ms)': f"{row['Latency_ms']:.2f} ± {row.get('Latency_Std', 0):.2f}",
                'Latency 95% CI': f"[{row.get('Latency_CI_Lower', 0):.2f}, {row.get('Latency_CI_Upper', 0):.2f}]",
                'Latency P95 (ms)': f"{row.get('Latency_P95', 0):.2f}",
                'Latency P99 (ms)': f"{row.get('Latency_P99', 0):.2f}",
                'Error Rate': f"{row['Error_Rate']:.6f}",
                'Avg Pods': f"{row['Avg_Pods']:.3f} ± {row.get('Pod_Std', 0):.3f}",
                'Network RX (MBps)': f"{row.get('Network_RX_MBps', 0):.3f}",
                'Network TX (MBps)': f"{row.get('Network_TX_MBps', 0):.3f}",
                'Throughput (RPS)': f"{row.get('Throughput_RPS', 0):.2f}",
                'CPU Utilization (%)': f"{row.get('CPU_Utilization_%', 0):.2f}",
                'Memory Utilization (%)': f"{row.get('Memory_Utilization_%', 0):.2f}",
                'Requests Per Pod': f"{row.get('Requests_Per_Pod', 0):.2f}",
                'Scaling Actions': f"{row.get('Scaling_Actions', 0):.0f}",
                'Scaling Frequency': f"{row.get('Scaling_Frequency', 0):.4f}",
            })
        
        journal_df1 = pd.DataFrame(journal_table1)
        journal_df1.to_csv(f"{self.output_dir}/journal_table1_results.csv", index=False)
        print(f"✓ Journal Table 1 (Main Results) saved")
        
        # Table 2: Statistical comparisons
        if len(stat_df) > 0:
            journal_table2 = []
            for _, row in stat_df.iterrows():
                journal_table2.append({
                    'Comparison': row['Comparison'],
                    'Workload': row['Workload'],
                    'Metric': row['Metric'],
                    'Baseline Mean': f"{row['Baseline_Mean']:.6f}",
                    'AMOF Mean': f"{row['AMOF_Mean']:.6f}",
                    'Difference': f"{row['Difference']:.6f}",
                    'Difference %': f"{row['Difference_%']:.2f}%" if not pd.isna(row['Difference_%']) else 'N/A',
                    't-statistic': f"{row['T_Statistic']:.4f}" if not pd.isna(row['T_Statistic']) else 'N/A',
                    'p-value': f"{row['P_Value']:.6f}" if not pd.isna(row['P_Value']) else 'N/A',
                    'Significance': row['Significance'],
                    "Cohen's d": f"{row['Cohens_D']:.4f}" if not pd.isna(row['Cohens_D']) else 'N/A',
                    'Effect Size': row['Effect_Size'],
                })
            
            journal_df2 = pd.DataFrame(journal_table2)
            journal_df2.to_csv(f"{self.output_dir}/journal_table2_statistics.csv", index=False)
            print(f"✓ Journal Table 2 (Statistical Tests) saved")
        
        # Table 3: Summary comparison table
        summary_comparison = []
        for baseline in ['STATIC', 'HPA', 'RULE_BASED']:
            baseline_data = stat_df[stat_df['Comparison'] == f'{baseline} vs AMOF'] if len(stat_df) > 0 else pd.DataFrame()
            
            for workload in ['W1', 'W2', 'W3']:
                wl_data = baseline_data[baseline_data['Workload'] == workload] if len(baseline_data) > 0 else pd.DataFrame()
                
                cpu_row = wl_data[wl_data['Metric'] == 'CPU'].iloc[0] if len(wl_data[wl_data['Metric'] == 'CPU']) > 0 else None
                mem_row = wl_data[wl_data['Metric'] == 'Memory'].iloc[0] if len(wl_data[wl_data['Metric'] == 'Memory']) > 0 else None
                lat_row = wl_data[wl_data['Metric'] == 'Latency'].iloc[0] if len(wl_data[wl_data['Metric'] == 'Latency']) > 0 else None
                
                summary_comparison.append({
                    'Baseline': baseline,
                    'Workload': workload,
                    'CPU Improvement %': f"{cpu_row['Difference_%']:.2f}%" if cpu_row is not None and not pd.isna(cpu_row.get('Difference_%', np.nan)) else 'N/A',
                    'CPU p-value': f"{cpu_row['P_Value']:.6f}" if cpu_row is not None and not pd.isna(cpu_row.get('P_Value', np.nan)) else 'N/A',
                    'CPU Significance': cpu_row['Significance'] if cpu_row is not None else '',
                    'Memory Improvement %': f"{mem_row['Difference_%']:.2f}%" if mem_row is not None and not pd.isna(mem_row.get('Difference_%', np.nan)) else 'N/A',
                    'Memory p-value': f"{mem_row['P_Value']:.6f}" if mem_row is not None and not pd.isna(mem_row.get('P_Value', np.nan)) else 'N/A',
                    'Memory Significance': mem_row['Significance'] if mem_row is not None else '',
                    'Latency Improvement %': f"{lat_row['Difference_%']:.2f}%" if lat_row is not None and not pd.isna(lat_row.get('Difference_%', np.nan)) else 'N/A',
                    'Latency p-value': f"{lat_row['P_Value']:.6f}" if lat_row is not None and not pd.isna(lat_row.get('P_Value', np.nan)) else 'N/A',
                    'Latency Significance': lat_row['Significance'] if lat_row is not None else '',
                })
        
        summary_df = pd.DataFrame(summary_comparison)
        summary_df.to_csv(f"{self.output_dir}/journal_table3_summary.csv", index=False)
        print(f"✓ Journal Table 3 (Summary Comparison) saved")
        
        print(f"\n✓ All journal-ready tables generated!")
    
    def run(self):
        """Run complete analysis"""
        # Load data
        experiments = self.load_all_experiments()
        
        if not experiments:
            print("No experiment data found!")
            return
        
        # Compare approaches
        results_df = self.compare_approaches(experiments)
        
        # Generate plots
        self.generate_plots(results_df)
        
        # Analyze adaptations
        self.analyze_adaptations()
        
        # Analyze scaling behavior
        scaling_df = self.analyze_scaling_behavior(experiments)
        
        # Generate statistical analysis
        stat_df = self.generate_statistical_analysis(results_df)
        
        # Generate journal-ready tables
        self.generate_journal_tables(results_df, stat_df)
        
        # Generate summary
        self.generate_summary(results_df)
        
        print("\n" + "="*60)
        print("✅ Analysis Complete!")
        print("="*60)
        print(f"\nResults saved to: {self.output_dir}/")
        print("\nKey files for your paper:")
        print("  - approach_comparison.csv: Numerical results")
        print("  - detailed_statistics.csv: Mean ± SD with 95% CI")
        print("  - statistical_tests.csv: T-tests, p-values, effect sizes")
        print("  - STATIC_vs_AMOF.csv: Detailed comparison with statistics")
        print("  - HPA_vs_AMOF.csv: Detailed comparison with statistics")
        print("  - RULE_BASED_vs_AMOF.csv: Detailed comparison with statistics")
        print("  - performance_comparison.png: Visual comparison")
        print("  - summary.txt: Complete summary")

def main():
    parser = argparse.ArgumentParser(description='Analyze Experiments')
    parser.add_argument('--input', default='../data/raw',
                       help='Input directory with experiment data')
    parser.add_argument('--output', default='../data/analysis',
                       help='Output directory for results')
    
    args = parser.parse_args()
    
    analyzer = ExperimentAnalyzer(args.input, args.output)
    analyzer.run()

if __name__ == "__main__":
    main()
