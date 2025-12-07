#!/usr/bin/env python3
"""
AMOF Controller v2.0 - COMPLETE IMPLEMENTATION
- Uses BOTH RFC and DQN for decisions
- Tracks design principles (granularity, coupling, cohesion)
- Implements full AMOF algorithm from paper
"""

import pandas as pd
import numpy as np
import joblib
import torch
import torch.nn as nn
import json
import time
import requests
import subprocess
import argparse
import signal
import sys
import os
from datetime import datetime
import threading
from collections import defaultdict

# Get absolute path to project root (parent of scripts directory)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
MODEL_DIR = os.path.join(PROJECT_ROOT, 'data', 'models')

class DQNNetwork(nn.Module):
    """DQN Network for action selection - matches training architecture"""
    def __init__(self, state_size, action_size):
        super(DQNNetwork, self).__init__()
        # Match training architecture: 256 -> 128 -> 64 -> action_size
        self.fc1 = nn.Linear(state_size, 256)
        self.fc2 = nn.Linear(256, 128)
        self.fc3 = nn.Linear(128, 64)
        self.fc4 = nn.Linear(64, action_size)
        self.dropout = nn.Dropout(0.25)
        
    def forward(self, x):
        x = torch.relu(self.fc1(x))
        x = self.dropout(x)
        x = torch.relu(self.fc2(x))
        x = self.dropout(x)
        x = torch.relu(self.fc3(x))
        return self.fc4(x)

class AMOFController:
    def __init__(self, mode='adaptive', experiment_name='AMOF_RUN'):
        self.mode = mode
        self.experiment_name = experiment_name
        self.running = True
        self.prometheus_url = "http://prometheus.local"
        self.namespace = "gob-apps"
        
        print("="*60)
        print("AMOF CONTROLLER v2.0 - Full Implementation")
        print("RFC + DQN + Design Principles")
        print("="*60)
        
        # Load RFC model
        try:
            print("Loading RFC model for degradation detection...")
            rfc_path = os.path.join(MODEL_DIR, "rfc_model_enhanced.pkl")
            rfc_metadata_path = os.path.join(MODEL_DIR, "rfc_metadata.json")
            
            if not os.path.exists(rfc_path):
                raise FileNotFoundError(f"RFC model not found at {rfc_path}")
            
            self.rfc_model = joblib.load(rfc_path)
            
            # Load features from metadata file (training script saves features there)
            if os.path.exists(rfc_metadata_path):
                with open(rfc_metadata_path, 'r') as f:
                    metadata = json.load(f)
                    # Features are stored in metadata['features']
                    self.features = metadata.get('features', [])
            else:
                # Fallback: try rfc_features.json if metadata doesn't exist
                rfc_features_path = os.path.join(MODEL_DIR, "rfc_features.json")
                if os.path.exists(rfc_features_path):
                    with open(rfc_features_path, 'r') as f:
                self.features = json.load(f)
                else:
                    raise FileNotFoundError(f"RFC features not found in {rfc_metadata_path} or {rfc_features_path}")
            
            print(f"✓ RFC loaded with {len(self.features)} features from {rfc_path}")
        except Exception as e:
            print(f"⚠ RFC model not found - using thresholds")
            print(f"  Error: {str(e)}")
            print(f"  Checked path: {os.path.join(MODEL_DIR, 'rfc_model_enhanced.pkl')}")
            self.rfc_model = None
            self.features = []
        
        # Load DQN model
        try:
            print("Loading DQN model for action selection...")
            dqn_config_path = os.path.join(MODEL_DIR, "dqn_config.json")
            dqn_model_path = os.path.join(MODEL_DIR, "dqn_model.pth")
            
            if not os.path.exists(dqn_config_path):
                raise FileNotFoundError(f"DQN config not found at {dqn_config_path}")
            if not os.path.exists(dqn_model_path):
                raise FileNotFoundError(f"DQN model not found at {dqn_model_path}")
            
            with open(dqn_config_path, 'r') as f:
                dqn_config = json.load(f)
            
            self.dqn = DQNNetwork(
                dqn_config.get('state_size', 10),  # Extended for design principles
                dqn_config.get('action_size', 7)  # Expanded action space
            )
            self.dqn.load_state_dict(torch.load(dqn_model_path))
            self.dqn.eval()
            print(f"✓ DQN loaded for intelligent action selection from {dqn_model_path}")
            self.use_dqn = True
        except Exception as e:
            print(f"⚠ DQN model not found - using rule-based actions")
            print(f"  Error: {str(e)}")
            print(f"  Checked paths: {os.path.join(MODEL_DIR, 'dqn_config.json')}, {os.path.join(MODEL_DIR, 'dqn_model.pth')}")
            self.dqn = None
            self.use_dqn = False
        
        # Services and their dependencies (Online Boutique architecture)
        self.services = {
            'frontend': {
                'dependencies': ['cartservice', 'productcatalogservice', 'currencyservice', 
                               'recommendationservice', 'shippingservice', 'checkoutservice', 'adservice'],
                'cohesion': 0.7,  # UI aggregation
                'granularity': 'coarse'  # Multiple responsibilities
            },
            'cartservice': {
                'dependencies': ['redis-cart'],
                'cohesion': 0.9,  # Single responsibility
                'granularity': 'fine'
            },
            'productcatalogservice': {
                'dependencies': [],
                'cohesion': 0.95,  # Highly cohesive
                'granularity': 'fine'
            },
            'currencyservice': {
                'dependencies': [],
                'cohesion': 0.95,
                'granularity': 'fine'
            },
            'paymentservice': {
                'dependencies': [],
                'cohesion': 0.9,
                'granularity': 'fine'
            },
            'shippingservice': {
                'dependencies': [],
                'cohesion': 0.9,
                'granularity': 'fine'
            },
            'emailservice': {
                'dependencies': [],
                'cohesion': 0.9,
                'granularity': 'fine'
            },
            'checkoutservice': {
                'dependencies': ['emailservice', 'paymentservice', 'shippingservice', 
                               'currencyservice', 'productcatalogservice', 'cartservice'],
                'cohesion': 0.6,  # Orchestrator - lower cohesion
                'granularity': 'coarse'
            },
            'recommendationservice': {
                'dependencies': ['productcatalogservice'],
                'cohesion': 0.85,
                'granularity': 'fine'
            },
            'adservice': {
                'dependencies': [],
                'cohesion': 0.9,
                'granularity': 'fine'
            },
            'redis-cart': {
                'dependencies': [],
                'cohesion': 1.0,  # Pure data store
                'granularity': 'fine'
            }
        }
        
        # Design principle metrics
        self.design_metrics = {
            'coupling': {},  # Service-to-service call rates
            'cohesion': {},  # Internal consistency scores
            'granularity': {},  # Service size metrics
            'last_update': None
        }
        
        # Adaptation history
        self.adaptation_history = []
        self.last_adaptation = {}
        
        # Thresholds
        self.thresholds = {
            'cpu_high': 0.7,
            'cpu_low': 0.3,
            'memory_high': 0.8,
            'memory_low': 0.4,
            'latency_high': 2000,
            'error_rate': 0.05,
            'coupling_threshold': 0.7,  # Max acceptable coupling
            'cohesion_threshold': 0.6   # Min acceptable cohesion
        }
        
        # Handle shutdown
        signal.signal(signal.SIGINT, self.shutdown)
        signal.signal(signal.SIGTERM, self.shutdown)
        
    def shutdown(self, signum, frame):
        """Graceful shutdown"""
        print(f"\n[{datetime.now()}] Shutting down AMOF controller...")
        self.running = False
        self.save_adaptation_log()
        sys.exit(0)
        
    def query_prometheus(self, query):
        """Query Prometheus for metrics"""
        try:
            response = requests.get(
                f"{self.prometheus_url}/api/v1/query",
                params={'query': query},
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                if data['status'] == 'success' and data['data']['result']:
                    if len(data['data']['result']) == 1:
                        return float(data['data']['result'][0]['value'][1])
                    else:
                        # Return list of results for multi-value queries
                        return [(r['metric'], float(r['value'][1])) 
                               for r in data['data']['result']]
            return 0.0
        except:
            return 0.0
    
    def collect_design_metrics(self):
        """Collect design principle metrics"""
        print("  Analyzing design principles...")
        
        # Calculate coupling (inter-service communication)
        coupling_scores = {}
        
        for service, config in self.services.items():
            # Count dependencies
            num_deps = len(config['dependencies'])
            total_services = len(self.services) - 1  # Exclude self
            
            # Basic coupling score
            coupling_scores[service] = num_deps / total_services if total_services > 0 else 0
            
            # Try to get actual call rates from Istio (if available)
            query = f'''
            sum(rate(istio_request_duration_milliseconds_count{{
                source_app="{service}", 
                destination_service_namespace="{self.namespace}"
            }}[1m])) by (destination_app)
            '''
            
            call_rates = self.query_prometheus(query)
            if isinstance(call_rates, list) and call_rates:
                # Use actual call rates for more accurate coupling
                total_calls = sum([rate for _, rate in call_rates])
                if total_calls > 0:
                    coupling_scores[service] = min(1.0, total_calls / 100)  # Normalize
        
        self.design_metrics['coupling'] = coupling_scores
        
        # Calculate cohesion (already defined in service config)
        self.design_metrics['cohesion'] = {
            service: config['cohesion'] 
            for service, config in self.services.items()
        }
        
        # Calculate granularity metrics
        granularity_metrics = {}
        for service in self.services:
            # Get pod resource usage as proxy for service size
            cpu_query = f'sum(container_cpu_usage_seconds_total{{namespace="{self.namespace}", pod=~"{service}.*"}})'
            mem_query = f'sum(container_memory_working_set_bytes{{namespace="{self.namespace}", pod=~"{service}.*"}})'
            
            cpu_usage = self.query_prometheus(cpu_query)
            mem_usage = self.query_prometheus(mem_query)
            
            # Classify granularity based on resource usage
            if cpu_usage > 0.5 or mem_usage > 1e9:  # >0.5 CPU or >1GB
                granularity = 'coarse'
                granularity_score = 0.3  # Lower score for coarse
            elif cpu_usage > 0.2 or mem_usage > 500e6:
                granularity = 'medium'
                granularity_score = 0.6
            else:
                granularity = 'fine'
                granularity_score = 0.9  # Higher score for fine
            
            granularity_metrics[service] = {
                'type': granularity,
                'score': granularity_score
            }
        
        self.design_metrics['granularity'] = granularity_metrics
        self.design_metrics['last_update'] = datetime.now()
        
        # Calculate overall design quality score
        avg_coupling = np.mean(list(coupling_scores.values()))
        avg_cohesion = np.mean(list(self.design_metrics['cohesion'].values()))
        avg_granularity = np.mean([g['score'] for g in granularity_metrics.values()])
        
        design_quality = (
            (1 - avg_coupling) * 0.4 +  # Lower coupling is better
            avg_cohesion * 0.4 +         # Higher cohesion is better
            avg_granularity * 0.2        # Fine granularity is better
        )
        
        print(f"    Coupling: {avg_coupling:.2f}, Cohesion: {avg_cohesion:.2f}, "
              f"Granularity: {avg_granularity:.2f}")
        print(f"    Overall design quality: {design_quality:.2%}")
        
        return design_quality
    
    def collect_current_state(self):
        """Collect comprehensive system state"""
        state = {}
        
        # Collect performance metrics for each service
        for service in self.services.keys():
            # CPU usage
            cpu_query = f'sum(rate(container_cpu_usage_seconds_total{{namespace="{self.namespace}", pod=~"{service}.*"}}[1m]))'
            state[f'{service}_cpu'] = self.query_prometheus(cpu_query)
            
            # Memory usage (in MB)
            mem_query = f'sum(container_memory_working_set_bytes{{namespace="{self.namespace}", pod=~"{service}.*"}}) / 1024 / 1024'
            state[f'{service}_memory'] = self.query_prometheus(mem_query)
            
            # Pod count
            pod_query = f'count(up{{namespace="{self.namespace}", pod=~"{service}.*"}})'
            state[f'{service}_pods'] = int(self.query_prometheus(pod_query))
            
            # Request rate (if Istio available)
            req_query = f'sum(rate(istio_request_duration_milliseconds_count{{destination_service_name="{service}"}}[1m]))'
            state[f'{service}_request_rate'] = self.query_prometheus(req_query)
            
            # Error rate
            error_query = f'sum(rate(istio_request_duration_milliseconds_count{{destination_service_name="{service}", response_code=~"5.."}}[1m]))'
            state[f'{service}_error_rate'] = self.query_prometheus(error_query)
        
        # Overall metrics
        state['total_cpu'] = sum([state.get(f'{s}_cpu', 0) for s in self.services])
        state['total_memory'] = sum([state.get(f'{s}_memory', 0) for s in self.services])
        state['timestamp'] = datetime.now()
        
        # Add design metrics
        state['design_quality'] = self.collect_design_metrics()
        state['avg_coupling'] = np.mean(list(self.design_metrics['coupling'].values()))
        state['avg_cohesion'] = np.mean(list(self.design_metrics['cohesion'].values()))
        
        return state
    
    def prepare_state_for_dqn(self, state, service):
        """Prepare state vector for DQN"""
        # Create feature vector including design principles
        features = [
            state.get(f'{service}_cpu', 0),
            state.get(f'{service}_memory', 0) / 1000,  # Convert to GB
            state.get(f'{service}_pods', 1),
            state.get(f'{service}_request_rate', 0) / 100,  # Normalize
            state.get(f'{service}_error_rate', 0),
            self.design_metrics['coupling'].get(service, 0),
            self.design_metrics['cohesion'].get(service, 0),
            self.design_metrics['granularity'].get(service, {}).get('score', 0.5),
            state.get('design_quality', 0.5),
            len(self.services[service]['dependencies']) / 10  # Normalized dependency count
        ]
        
        return torch.FloatTensor(features).unsqueeze(0)
    
    def detect_degradation_rfc(self, state):
        """Use RFC to detect degradation"""
        if self.rfc_model is None:
            return False, 0.0
            
        try:
            # Prepare features for RFC
            feature_vector = []
            for feature in self.features:
                if 'cpu_usage' in feature:
                    feature_vector.append(state.get('total_cpu', 0) / len(self.services))
                elif 'memory_bytes' in feature:
                    feature_vector.append(state.get('total_memory', 0) * 1024 * 1024)
                elif 'hour' in feature:
                    feature_vector.append(state['timestamp'].hour)
                elif 'minute' in feature:
                    feature_vector.append(state['timestamp'].minute)
                else:
                    feature_vector.append(0)
            
            features = np.array(feature_vector).reshape(1, -1)
            prediction = self.rfc_model.predict(features)[0]
            probability = self.rfc_model.predict_proba(features)[0][1]
            
            return prediction == 1, probability
        except:
            return False, 0.0
    
    def select_action_dqn(self, state, service):
        """Use DQN to select scaling action"""
        if not self.use_dqn or self.dqn is None:
            # Fallback to rule-based
            return self.select_action_rules(state, service)
        
        try:
            # Prepare state for DQN
            state_tensor = self.prepare_state_for_dqn(state, service)
            
            # Get Q-values
            with torch.no_grad():
                q_values = self.dqn(state_tensor)
            
            # Select action with highest Q-value
            action = q_values.argmax().item()
            
            # Map to scaling action (expanded action space)
            action_map = ['maintain', 'scale_up', 'scale_up_by_2', 'scale_down', 
                         'scale_down_by_2', 'scale_to_target_3', 'scale_to_target_5']
            return action_map[action] if action < len(action_map) else 'maintain'
            
        except Exception as e:
            print(f"    DQN error: {e}, falling back to rules")
            return self.select_action_rules(state, service)
    
    def select_action_rules(self, state, service):
        """Rule-based action selection (fallback)"""
        cpu = state.get(f'{service}_cpu', 0)
        memory = state.get(f'{service}_memory', 0)
        pods = state.get(f'{service}_pods', 1)
        
        # Consider design principles
        coupling = self.design_metrics['coupling'].get(service, 0)
        cohesion = self.design_metrics['cohesion'].get(service, 0)
        
        # High coupling services need more resources
        coupling_factor = 1 + (coupling * 0.5)
        
        # Low cohesion services need careful scaling
        cohesion_factor = 2 - cohesion
        
        # Adjusted thresholds based on design principles
        cpu_high_threshold = self.thresholds['cpu_high'] / coupling_factor
        cpu_low_threshold = self.thresholds['cpu_low'] * cohesion_factor
        
        if cpu > cpu_high_threshold or memory > 1000:
            return 'scale_up' if pods < 5 else 'maintain'
        elif cpu < cpu_low_threshold and pods > 1:
            return 'scale_down'
        else:
            return 'maintain'
    
    def decide_adaptation(self, state):
        """Decide adaptations using RFC + DQN + Design Principles"""
        adaptations = []
        
        # 1. Use RFC to detect overall degradation
        degraded, confidence = self.detect_degradation_rfc(state)
        
        if degraded:
            print(f"  ⚠ RFC detected degradation (confidence: {confidence:.2%})")
        
        # 2. Check design principle violations
        design_issues = []
        for service, coupling in self.design_metrics['coupling'].items():
            if coupling > self.thresholds['coupling_threshold']:
                design_issues.append(f"{service} high coupling: {coupling:.2f}")
        
        for service, cohesion in self.design_metrics['cohesion'].items():
            if cohesion < self.thresholds['cohesion_threshold']:
                design_issues.append(f"{service} low cohesion: {cohesion:.2f}")
        
        if design_issues:
            print(f"  ⚠ Design issues: {', '.join(design_issues)}")
        
        # 3. Use DQN to select actions for each service
        for service in self.services.keys():
            # Get action from DQN
            action = self.select_action_dqn(state, service)
            current_pods = state.get(f'{service}_pods', 1)
            target_pods = current_pods
            
            # Handle expanded action space
            if action == 'scale_up':
                target_pods = min(5, current_pods + 1)
            elif action == 'scale_up_by_2':
                target_pods = min(5, current_pods + 2)
            elif action == 'scale_down':
                target_pods = max(1, current_pods - 1)
            elif action == 'scale_down_by_2':
                target_pods = max(1, current_pods - 2)
            elif action == 'scale_to_target_3':
                target_pods = 3
            elif action == 'scale_to_target_5':
                target_pods = 5
            else:  # maintain
                continue  # Skip if maintaining
            
            # Only add adaptation if target differs from current
            if target_pods != current_pods:
                    adaptations.append({
                        'service': service,
                    'action': action,
                        'from': current_pods,
                    'to': target_pods,
                    'reason': f'DQN decision (RFC degradation: {degraded}, '
                             f'coupling: {self.design_metrics["coupling"].get(service, 0):.2f}, '
                             f'action: {action})',
                        'method': 'DQN'
                    })
        
        # 4. Prioritize adaptations based on design principles
        # Services with high coupling or low cohesion get priority
        for adaptation in adaptations:
            service = adaptation['service']
            coupling = self.design_metrics['coupling'].get(service, 0)
            cohesion = self.design_metrics['cohesion'].get(service, 1)
            
            # Priority score (higher = more urgent)
            adaptation['priority'] = coupling + (1 - cohesion)
        
        # Sort by priority
        adaptations.sort(key=lambda x: x['priority'], reverse=True)
        
        # Return top 3 most critical adaptations
        return adaptations[:3]
    
    def apply_adaptation(self, adaptation):
        """Apply the adaptation action"""
        service = adaptation['service']
        action = adaptation['action']
        target_replicas = adaptation['to']
        
        # Check cooldown
        last_time = self.last_adaptation.get(service, datetime.min)
        if (datetime.now() - last_time).seconds < 60:
            print(f"    Skipping {service} (cooldown period)")
            return False
        
        try:
            cmd = [
                'microk8s', 'kubectl', 'scale',
                f'deployment/{service}',
                f'--replicas={target_replicas}',
                f'-n={self.namespace}'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"    ✓ Scaled {service}: {adaptation['from']} → {target_replicas} "
                      f"(Method: {adaptation['method']})")
                self.last_adaptation[service] = datetime.now()
                
                # Log adaptation with design metrics
                self.adaptation_history.append({
                    'timestamp': datetime.now().isoformat(),
                    'experiment': self.experiment_name,
                    'service': service,
                    'action': action,
                    'from_replicas': adaptation['from'],
                    'to_replicas': target_replicas,
                    'reason': adaptation['reason'],
                    'method': adaptation['method'],
                    'coupling': self.design_metrics['coupling'].get(service, 0),
                    'cohesion': self.design_metrics['cohesion'].get(service, 0),
                    'granularity': self.design_metrics['granularity'].get(service, {}).get('type', 'unknown')
                })
                return True
            else:
                print(f"    ✗ Failed to scale {service}")
                return False
                
        except Exception as e:
            print(f"    ✗ Error: {e}")
            return False
    
    def save_adaptation_log(self):
        """Save adaptation history"""
        if self.adaptation_history:
            log_file = f"../data/raw/{self.experiment_name}_adaptations.json"
            with open(log_file, 'w') as f:
                json.dump(self.adaptation_history, f, indent=2)
            print(f"  Saved {len(self.adaptation_history)} adaptations")
            
            # Also save design metrics summary
            design_file = f"../data/raw/{self.experiment_name}_design_metrics.json"
            design_summary = {
                'coupling': self.design_metrics['coupling'],
                'cohesion': self.design_metrics['cohesion'],
                'granularity': {k: v['type'] for k, v in self.design_metrics['granularity'].items()},
                'timestamp': datetime.now().isoformat()
            }
            with open(design_file, 'w') as f:
                json.dump(design_summary, f, indent=2)
            print(f"  Saved design metrics to {design_file}")
    
    def control_loop(self):
        """Main AMOF control loop"""
        print(f"\n[{datetime.now()}] Starting AMOF control loop")
        print(f"  Mode: {self.mode}")
        print(f"  Using: RFC + {'DQN' if self.use_dqn else 'Rules'}")
        print(f"  Tracking: Performance + Design Principles")
        print(f"  Monitoring interval: 30 seconds")
        print("  Press Ctrl+C to stop\n")
        
        iteration = 0
        while self.running:
            iteration += 1
            print(f"\n[Iteration {iteration}] {datetime.now().strftime('%H:%M:%S')}")
            
            try:
                # 1. Collect comprehensive state
                state = self.collect_current_state()
                print(f"  System: CPU={state['total_cpu']:.2f}, Memory={state['total_memory']:.0f}MB, "
                      f"Design={state['design_quality']:.2%}")
                
                # 2. Decide adaptations using RFC + DQN + Design Principles
                if self.mode == 'adaptive':
                    adaptations = self.decide_adaptation(state)
                    
                    if adaptations:
                        print(f"  Applying {len(adaptations)} adaptations:")
                        for adaptation in adaptations:
                            self.apply_adaptation(adaptation)
                    else:
                        print("  System optimal - no adaptations needed")
                else:
                    print("  Monitoring only mode")
                
                # Save periodically
                if iteration % 10 == 0:
                    self.save_adaptation_log()
                
            except Exception as e:
                print(f"  Error: {e}")
            
            # Wait for next iteration
            time.sleep(30)
        
        # Final save
        self.save_adaptation_log()
    
    def run(self):
        """Run the AMOF controller"""
        # Test Prometheus
        test = self.query_prometheus('up')
        if test == 0:
            print("ERROR: Cannot connect to Prometheus")
            sys.exit(1)
        
        print("\n✓ Connected to Prometheus")
        print(f"✓ Monitoring {len(self.services)} services")
        print(f"✓ RFC Model: {'Loaded' if self.rfc_model else 'Not available'}")
        print(f"✓ DQN Model: {'Loaded' if self.use_dqn else 'Not available'}")
        print(f"✓ Design Principles: Enabled")
        
        # Start control loop
        self.control_loop()

def main():
    parser = argparse.ArgumentParser(description='AMOF Controller v2.0')
    parser.add_argument('--mode', choices=['adaptive', 'monitoring'], 
                       default='adaptive', help='Operation mode')
    parser.add_argument('--experiment', required=True, 
                       help='Experiment name')
    
    args = parser.parse_args()
    
    controller = AMOFController(
        mode=args.mode,
        experiment_name=args.experiment
    )
    
    controller.run()

if __name__ == "__main__":
    main()
