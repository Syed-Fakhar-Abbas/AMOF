#!/usr/bin/env python3
"""
Enhanced Metrics Collector v2.0
Collects performance metrics AND design principle metrics
Tracks coupling, cohesion, and granularity
"""

import requests
import pandas as pd
import numpy as np
import time
import signal
import sys
import argparse
from datetime import datetime
import threading
from collections import defaultdict

class EnhancedMetricsCollector:
    def __init__(self, prometheus_url='http://prometheus.local', 
                 experiment_name='experiment', output_file='metrics.csv'):
        self.prometheus_url = prometheus_url
        self.experiment_name = experiment_name
        self.output_file = output_file
        self.running = True
        self.data_buffer = []
        self.namespace = "gob-apps"
        
        # Service dependency graph (Online Boutique)
        self.service_dependencies = {
            'frontend': ['cartservice', 'productcatalogservice', 'currencyservice', 
                        'recommendationservice', 'shippingservice', 'checkoutservice', 'adservice'],
            'cartservice': ['redis-cart'],
            'productcatalogservice': [],
            'currencyservice': [],
            'paymentservice': [],
            'shippingservice': [],
            'emailservice': [],
            'checkoutservice': ['emailservice', 'paymentservice', 'shippingservice', 
                               'currencyservice', 'productcatalogservice', 'cartservice'],
            'recommendationservice': ['productcatalogservice'],
            'adservice': [],
            'redis-cart': []
        }
        
        # Handle shutdown
        signal.signal(signal.SIGINT, self.shutdown)
        signal.signal(signal.SIGTERM, self.shutdown)
        
    def shutdown(self, signum, frame):
        """Graceful shutdown"""
        print(f"\n[{datetime.now()}] Shutting down metrics collection...")
        self.running = False
        self.save_data()
        sys.exit(0)
        
    def query_prometheus(self, query):
        """Query Prometheus"""
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query",
                params={'query': query},
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            print(f"Error querying Prometheus: {e}")
            return None
    
    def collect_performance_metrics(self):
        """Collect traditional performance metrics"""
        timestamp = datetime.now()
        metrics_data = []
        
        queries = {
            # Performance metrics
            'cpu_usage': f'sum(rate(container_cpu_usage_seconds_total{{namespace="{self.namespace}", container!="POD"}}[1m])) by (pod)',
            'memory_bytes': f'sum(container_memory_working_set_bytes{{namespace="{self.namespace}", container!="POD"}}) by (pod)',
            'network_receive_bytes': f'sum(rate(container_network_receive_bytes_total{{namespace="{self.namespace}"}}[1m])) by (pod)',
            'network_transmit_bytes': f'sum(rate(container_network_transmit_bytes_total{{namespace="{self.namespace}"}}[1m])) by (pod)',
            'pod_count': f'count(kube_pod_info{{namespace="{self.namespace}"}}) by (created_by_name)',
            'pod_restarts': f'sum(kube_pod_container_status_restarts_total{{namespace="{self.namespace}"}}) by (pod)',
            
            # Latency (if Istio available)
            'request_rate': f'sum(rate(istio_request_duration_milliseconds_count{{destination_service_namespace="{self.namespace}"}}[1m])) by (destination_service_name)',
            'latency_p50': f'histogram_quantile(0.50, sum(rate(istio_request_duration_milliseconds_bucket{{destination_service_namespace="{self.namespace}"}}[1m])) by (destination_service_name, le))',
            'latency_p95': f'histogram_quantile(0.95, sum(rate(istio_request_duration_milliseconds_bucket{{destination_service_namespace="{self.namespace}"}}[1m])) by (destination_service_name, le))',
            'latency_p99': f'histogram_quantile(0.99, sum(rate(istio_request_duration_milliseconds_bucket{{destination_service_namespace="{self.namespace}"}}[1m])) by (destination_service_name, le))',
            'error_rate': f'sum(rate(istio_request_duration_milliseconds_count{{destination_service_namespace="{self.namespace}", response_code=~"5.."}}[1m])) by (destination_service_name)'
        }
        
        for metric_name, query in queries.items():
            result = self.query_prometheus(query)
            
            if result and result['status'] == 'success':
                for series in result['data']['result']:
                    pod = series['metric'].get('pod', '')
                    service = self.extract_service_from_pod(pod)
                    
                    if not service:
                        service = series['metric'].get('destination_service_name', '')
                    if not service:
                        service = series['metric'].get('created_by_name', '').replace('-deployment', '')
                    
                    value = float(series['value'][1])
                    
                    metrics_data.append({
                        'timestamp': timestamp,
                        'experiment': self.experiment_name,
                        'service': service,
                        'pod': pod,
                        'metric': metric_name,
                        'value': value
                    })
        
        return metrics_data
    
    def collect_design_metrics(self):
        """Collect design principle metrics"""
        timestamp = datetime.now()
        design_data = []
        
        # 1. COUPLING METRICS - Inter-service communication
        coupling_query = f'''
        sum(rate(istio_request_duration_milliseconds_count{{
            destination_service_namespace="{self.namespace}"
        }}[1m])) by (source_app, destination_app)
        '''
        
        coupling_result = self.query_prometheus(coupling_query)
        service_calls = defaultdict(lambda: defaultdict(float))
        
        if coupling_result and coupling_result['status'] == 'success':
            for series in coupling_result['data']['result']:
                source = series['metric'].get('source_app', 'unknown')
                dest = series['metric'].get('destination_app', 'unknown')
                rate = float(series['value'][1])
                
                if source != 'unknown' and dest != 'unknown':
                    service_calls[source][dest] = rate
                    
                    design_data.append({
                        'timestamp': timestamp,
                        'experiment': self.experiment_name,
                        'source_service': source,
                        'target_service': dest,
                        'metric': 'coupling_calls_per_sec',
                        'value': rate
                    })
        
        # Calculate coupling score for each service
        for service in self.service_dependencies.keys():
            # Count actual vs expected dependencies
            expected_deps = len(self.service_dependencies[service])
            actual_deps = len(service_calls.get(service, {}))
            
            # Coupling score (0-1, higher is worse)
            if expected_deps > 0:
                coupling_score = min(1.0, actual_deps / expected_deps)
            else:
                coupling_score = 0 if actual_deps == 0 else 1.0
            
            design_data.append({
                'timestamp': timestamp,
                'experiment': self.experiment_name,
                'service': service,
                'metric': 'coupling_score',
                'value': coupling_score
            })
        
        # 2. COHESION METRICS - Internal consistency
        # Use response time variance as proxy for cohesion
        cohesion_query = f'''
        stddev(rate(istio_request_duration_milliseconds_sum{{
            destination_service_namespace="{self.namespace}"
        }}[5m])) by (destination_service_name)
        '''
        
        cohesion_result = self.query_prometheus(cohesion_query)
        
        if cohesion_result and cohesion_result['status'] == 'success':
            for series in cohesion_result['data']['result']:
                service = series['metric'].get('destination_service_name', '')
                variance = float(series['value'][1])
                
                # Lower variance = higher cohesion
                # Normalize: cohesion = 1 / (1 + variance)
                cohesion_score = 1 / (1 + variance) if variance >= 0 else 1.0
                
                design_data.append({
                    'timestamp': timestamp,
                    'experiment': self.experiment_name,
                    'service': service,
                    'metric': 'cohesion_score',
                    'value': cohesion_score
                })
        
        # 3. GRANULARITY METRICS - Service size
        for service in self.service_dependencies.keys():
            # Use CPU and memory as proxy for service granularity
            cpu_query = f'avg(container_cpu_usage_seconds_total{{namespace="{self.namespace}", pod=~"{service}.*"}})'
            mem_query = f'avg(container_memory_working_set_bytes{{namespace="{self.namespace}", pod=~"{service}.*"}})'
            
            cpu_result = self.query_prometheus(cpu_query)
            mem_result = self.query_prometheus(mem_query)
            
            cpu_usage = 0
            mem_usage = 0
            
            if cpu_result and cpu_result['status'] == 'success' and cpu_result['data']['result']:
                cpu_usage = float(cpu_result['data']['result'][0]['value'][1])
            
            if mem_result and mem_result['status'] == 'success' and mem_result['data']['result']:
                mem_usage = float(mem_result['data']['result'][0]['value'][1])
            
            # Calculate granularity score
            # Fine-grained services use less resources
            if cpu_usage > 0.5 or mem_usage > 1e9:  # >0.5 CPU or >1GB
                granularity = 'coarse'
                granularity_score = 0.3
            elif cpu_usage > 0.2 or mem_usage > 500e6:
                granularity = 'medium'
                granularity_score = 0.6
            else:
                granularity = 'fine'
                granularity_score = 0.9
            
            design_data.append({
                'timestamp': timestamp,
                'experiment': self.experiment_name,
                'service': service,
                'metric': 'granularity_score',
                'value': granularity_score
            })
            
            design_data.append({
                'timestamp': timestamp,
                'experiment': self.experiment_name,
                'service': service,
                'metric': 'granularity_type',
                'value': {'coarse': 1, 'medium': 2, 'fine': 3}[granularity]
            })
        
        return design_data
    
    def extract_service_from_pod(self, pod_name):
        """Extract service name from pod name"""
        services = list(self.service_dependencies.keys())
        
        for service in services:
            if service in pod_name:
                return service
        return pod_name.split('-')[0] if pod_name else 'unknown'
    
    def collect_loop(self):
        """Main collection loop"""
        print(f"[{datetime.now()}] Starting ENHANCED metrics collection")
        print(f"  Experiment: {self.experiment_name}")
        print(f"  Output: {self.output_file}")
        print(f"  Prometheus: {self.prometheus_url}")
        print(f"  Tracking: Performance + Design Principles")
        print(f"  Interval: 10 seconds")
        print("  Press Ctrl+C to stop")
        
        iteration = 0
        while self.running:
            try:
                # Collect performance metrics
                perf_metrics = self.collect_performance_metrics()
                
                # Collect design metrics every iteration (10s) for better training data quality
                    design_metrics = self.collect_design_metrics()
                
                # Combine all metrics
                all_metrics = perf_metrics + design_metrics
                
                if all_metrics:
                    self.data_buffer.extend(all_metrics)
                    iteration += 1
                    
                    # Progress update
                    if iteration % 6 == 0:  # Every minute
                        print(f"[{datetime.now()}] Collected {len(self.data_buffer)} data points "
                              f"({len(perf_metrics)} perf, {len(design_metrics)} design)")
                    
                    # Save periodically
                    if iteration % 30 == 0:
                        self.save_data()
                
                time.sleep(10)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error in collection: {e}")
                time.sleep(10)
        
        # Final save
        self.save_data()
    
    def save_data(self):
        """Save collected data to CSV"""
        if not self.data_buffer:
            print("No data to save")
            return
        
        df = pd.DataFrame(self.data_buffer)
        
        # Separate performance and design metrics
        perf_metrics = ['cpu_usage', 'memory_bytes', 'latency_p95', 'error_rate', 
                       'pod_count', 'network_receive_bytes', 'network_transmit_bytes']
        design_metrics = ['coupling_score', 'cohesion_score', 'granularity_score']
        
        # Filter and pivot performance metrics
        perf_df = df[df['metric'].isin(perf_metrics)]
        if not perf_df.empty:
            perf_wide = perf_df.pivot_table(
                index=['timestamp', 'experiment', 'service'],
                columns='metric',
                values='value',
                aggfunc='mean'
            ).reset_index()
        else:
            perf_wide = pd.DataFrame()
        
        # Filter and pivot design metrics
        design_df = df[df['metric'].isin(design_metrics)]
        if not design_df.empty:
            design_wide = design_df.pivot_table(
                index=['timestamp', 'experiment', 'service'],
                columns='metric',
                values='value',
                aggfunc='mean'
            ).reset_index()
        else:
            design_wide = pd.DataFrame()
        
        # Merge if both exist
        if not perf_wide.empty and not design_wide.empty:
            final_df = pd.merge(perf_wide, design_wide, 
                               on=['timestamp', 'experiment', 'service'], 
                               how='outer')
        elif not perf_wide.empty:
            final_df = perf_wide
        elif not design_wide.empty:
            final_df = design_wide
        else:
            final_df = pd.DataFrame()
        
        if not final_df.empty:
            final_df = final_df.fillna(0)
            final_df.to_csv(self.output_file, index=False)
            print(f"[{datetime.now()}] Saved {len(final_df)} records to {self.output_file}")
            
            # Also save raw design communication data
            coupling_df = df[df['metric'] == 'coupling_calls_per_sec']
            if not coupling_df.empty:
                coupling_file = self.output_file.replace('.csv', '_coupling.csv')
                coupling_df.to_csv(coupling_file, index=False)
                print(f"  Saved coupling data to {coupling_file}")
    
    def run(self):
        """Run the collector"""
        # Test Prometheus
        test_query = 'up'
        result = self.query_prometheus(test_query)
        if not result:
            print("ERROR: Cannot connect to Prometheus")
            sys.exit(1)
        
        print(f"✓ Connected to Prometheus at {self.prometheus_url}")
        
        # Check if Istio is available
        istio_test = self.query_prometheus(f'istio_request_duration_milliseconds_count{{destination_service_namespace="{self.namespace}"}}')
        if istio_test and istio_test['status'] == 'success' and istio_test['data']['result']:
            print("✓ Istio metrics available - will track full design principles")
        else:
            print("⚠ Istio not available - design metrics will be limited")
        
        # Start collection
        self.collect_loop()

def main():
    parser = argparse.ArgumentParser(description='Enhanced Metrics Collector v2.0')
    parser.add_argument('--prometheus', default='http://prometheus.local',
                       help='Prometheus URL')
    parser.add_argument('--experiment', required=True,
                       help='Experiment name')
    parser.add_argument('--output', required=True,
                       help='Output CSV file')
    
    args = parser.parse_args()
    
    collector = EnhancedMetricsCollector(
        prometheus_url=args.prometheus,
        experiment_name=args.experiment,
        output_file=args.output
    )
    
    collector.run()

if __name__ == "__main__":
    main()
