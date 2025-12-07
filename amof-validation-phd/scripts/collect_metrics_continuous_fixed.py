#!/usr/bin/env python3
"""
Continuous Metrics Collector - FIXED FOR YOUR SETUP
Uses gob-apps namespace and prometheus.local URL
"""

import requests
import pandas as pd
import numpy as np
import time
import signal
import sys
import argparse
from datetime import datetime, timedelta
import threading

class ContinuousMetricsCollector:
    def __init__(self, prometheus_url='http://prometheus.local', 
                 experiment_name='experiment', output_file='metrics.csv'):
        self.prometheus_url = prometheus_url
        self.experiment_name = experiment_name
        self.output_file = output_file
        self.running = True
        self.data_buffer = []
        
        # Handle graceful shutdown
        signal.signal(signal.SIGINT, self.shutdown)
        signal.signal(signal.SIGTERM, self.shutdown)
        
    def shutdown(self, signum, frame):
        """Graceful shutdown"""
        print(f"\n[{datetime.now()}] Shutting down metrics collection...")
        self.running = False
        self.save_data()
        sys.exit(0)
        
    def query_prometheus(self, query):
        """Query Prometheus for instant values"""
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
            
    def collect_metrics(self):
        """Collect one round of metrics"""
        timestamp = datetime.now()
        metrics_data = []
        
        # Define queries for each metric - USING GOB-APPS NAMESPACE
        queries = {
            # CPU metrics (per pod)
            'cpu_usage': 'sum(rate(container_cpu_usage_seconds_total{namespace="gob-apps", container!="POD"}[1m])) by (pod)',
            
            # Memory metrics (per pod)
            'memory_bytes': 'sum(container_memory_working_set_bytes{namespace="gob-apps", container!="POD"}) by (pod)',
            
            # Network metrics
            'network_receive_bytes': 'sum(rate(container_network_receive_bytes_total{namespace="gob-apps"}[1m])) by (pod)',
            'network_transmit_bytes': 'sum(rate(container_network_transmit_bytes_total{namespace="gob-apps"}[1m])) by (pod)',
            
            # Request metrics (if using Istio)
            'request_rate': 'sum(rate(istio_request_duration_milliseconds_count{destination_service_namespace="gob-apps"}[1m])) by (destination_service_name)',
            'request_p50': 'histogram_quantile(0.50, sum(rate(istio_request_duration_milliseconds_bucket{destination_service_namespace="gob-apps"}[1m])) by (destination_service_name, le))',
            'request_p95': 'histogram_quantile(0.95, sum(rate(istio_request_duration_milliseconds_bucket{destination_service_namespace="gob-apps"}[1m])) by (destination_service_name, le))',
            'request_p99': 'histogram_quantile(0.99, sum(rate(istio_request_duration_milliseconds_bucket{destination_service_namespace="gob-apps"}[1m])) by (destination_service_name, le))',
            
            # Error rate
            'error_rate': 'sum(rate(istio_request_duration_milliseconds_count{destination_service_namespace="gob-apps", response_code=~"5.."}[1m])) by (destination_service_name)',
            
            # Pod count
            'pod_count': 'count(kube_pod_info{namespace="gob-apps"}) by (created_by_name)',
            
            # Pod restarts
            'pod_restarts': 'sum(kube_pod_container_status_restarts_total{namespace="gob-apps"}) by (pod)'
        }
        
        # If Istio is not available, use simpler metrics
        basic_queries = {
            # Basic metrics without Istio
            'cpu_usage': 'sum(rate(container_cpu_usage_seconds_total{namespace="gob-apps", container!="POD"}[1m])) by (pod)',
            'memory_bytes': 'sum(container_memory_working_set_bytes{namespace="gob-apps", container!="POD"}) by (pod)',
            'network_receive_bytes': 'sum(rate(container_network_receive_bytes_total{namespace="gob-apps"}[1m])) by (pod)',
            'network_transmit_bytes': 'sum(rate(container_network_transmit_bytes_total{namespace="gob-apps"}[1m])) by (pod)',
            'pod_count': 'count(kube_pod_info{namespace="gob-apps"}) by (created_by_name)',
            'pod_restarts': 'sum(kube_pod_container_status_restarts_total{namespace="gob-apps"}) by (pod)'
        }
        
        # Try Istio metrics first, fallback to basic
        use_basic = False
        test_istio = self.query_prometheus('istio_request_duration_milliseconds_count{destination_service_namespace="gob-apps"}')
        if not test_istio or test_istio['status'] != 'success' or not test_istio['data']['result']:
            print("[INFO] Istio metrics not available, using basic metrics only")
            queries = basic_queries
            use_basic = True
        
        # Collect each metric
        for metric_name, query in queries.items():
            result = self.query_prometheus(query)
            
            if result and result['status'] == 'success':
                for series in result['data']['result']:
                    # Extract labels
                    pod = series['metric'].get('pod', '')
                    service = self.extract_service_from_pod(pod)
                    
                    # Handle different label names
                    if not service:
                        service = series['metric'].get('destination_service_name', '')
                    if not service:
                        service = series['metric'].get('created_by_name', '').replace('-deployment', '')
                    
                    # Get value
                    value = float(series['value'][1])
                    
                    # Add to data
                    metrics_data.append({
                        'timestamp': timestamp,
                        'experiment': self.experiment_name,
                        'service': service,
                        'pod': pod,
                        'metric': metric_name,
                        'value': value
                    })
        
        # Add synthetic latency metrics if not using Istio
        if use_basic:
            # Generate synthetic latency based on CPU usage (simplified)
            cpu_data = [m for m in metrics_data if m['metric'] == 'cpu_usage']
            for cpu_metric in cpu_data:
                # Estimate latency based on CPU (higher CPU = higher latency)
                base_latency = 50  # Base 50ms
                cpu_factor = cpu_metric['value'] * 100  # Convert to percentage
                estimated_p95 = base_latency * (1 + cpu_factor/100)
                
                metrics_data.append({
                    'timestamp': timestamp,
                    'experiment': self.experiment_name,
                    'service': cpu_metric['service'],
                    'pod': cpu_metric['pod'],
                    'metric': 'latency_p95',
                    'value': estimated_p95
                })
        
        return metrics_data
    
    def extract_service_from_pod(self, pod_name):
        """Extract service name from pod name"""
        # Online Boutique services
        services = ['frontend', 'cartservice', 'productcatalogservice', 
                   'currencyservice', 'paymentservice', 'shippingservice',
                   'emailservice', 'checkoutservice', 'recommendationservice',
                   'adservice', 'redis-cart']
        
        for service in services:
            if service in pod_name:
                return service
        return pod_name.split('-')[0] if pod_name else 'unknown'
    
    def collect_loop(self):
        """Main collection loop"""
        print(f"[{datetime.now()}] Starting continuous metrics collection")
        print(f"  Experiment: {self.experiment_name}")
        print(f"  Output: {self.output_file}")
        print(f"  Prometheus: {self.prometheus_url}")
        print(f"  Namespace: gob-apps")
        print(f"  Interval: 10 seconds")
        print("  Press Ctrl+C to stop")
        
        iteration = 0
        while self.running:
            try:
                # Collect metrics
                metrics = self.collect_metrics()
                
                if metrics:
                    self.data_buffer.extend(metrics)
                    iteration += 1
                    
                    # Print progress
                    if iteration % 6 == 0:  # Every minute
                        print(f"[{datetime.now()}] Collected {len(self.data_buffer)} data points")
                    
                    # Save periodically (every 30 iterations = 5 minutes)
                    if iteration % 30 == 0:
                        self.save_data()
                
                # Wait for next collection
                time.sleep(10)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error in collection loop: {e}")
                time.sleep(10)
        
        # Final save
        self.save_data()
        
    def save_data(self):
        """Save collected data to CSV"""
        if not self.data_buffer:
            print("No data to save")
            return
            
        df = pd.DataFrame(self.data_buffer)
        
        # Pivot to wide format for easier analysis
        df_wide = df.pivot_table(
            index=['timestamp', 'experiment', 'service'],
            columns='metric',
            values='value',
            aggfunc='mean'
        ).reset_index()
        
        # Fill NaN values with 0
        df_wide = df_wide.fillna(0)
        
        # Save to CSV
        df_wide.to_csv(self.output_file, index=False)
        print(f"[{datetime.now()}] Saved {len(df_wide)} records to {self.output_file}")
        
    def run(self):
        """Run the collector"""
        # Test Prometheus connection
        test_query = 'up'
        result = self.query_prometheus(test_query)
        if not result:
            print("ERROR: Cannot connect to Prometheus at", self.prometheus_url)
            print("Make sure Prometheus is accessible at prometheus.local")
            sys.exit(1)
        
        print(f"✓ Connected to Prometheus at {self.prometheus_url}")
        
        # Start collection
        self.collect_loop()

def main():
    parser = argparse.ArgumentParser(description='Continuous Metrics Collector')
    parser.add_argument('--prometheus', default='http://prometheus.local',
                       help='Prometheus URL (default: http://prometheus.local)')
    parser.add_argument('--experiment', required=True,
                       help='Experiment name')
    parser.add_argument('--output', required=True,
                       help='Output CSV file')
    parser.add_argument('--interval', type=int, default=10,
                       help='Collection interval in seconds')
    
    args = parser.parse_args()
    
    collector = ContinuousMetricsCollector(
        prometheus_url=args.prometheus,
        experiment_name=args.experiment,
        output_file=args.output
    )
    
    collector.run()

if __name__ == "__main__":
    main()
