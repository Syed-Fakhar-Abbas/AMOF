#!/usr/bin/env python3
"""
Enhanced DQN Training for AMOF
Includes design principles in state representation
"""

import json
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
import random
import os

class DQNNetwork(nn.Module):
    """DQN Network with design principle awareness"""
    def __init__(self, state_size=10, action_size=7):
        super(DQNNetwork, self).__init__()
        # Larger network for complex state space
        self.fc1 = nn.Linear(state_size, 256)
        self.fc2 = nn.Linear(256, 128)
        self.fc3 = nn.Linear(128, 64)
        self.fc4 = nn.Linear(64, action_size)
        
        # Increased dropout for better regularization (0.2-0.3)
        self.dropout = nn.Dropout(0.25)
        
    def forward(self, x):
        x = torch.relu(self.fc1(x))
        x = self.dropout(x)
        x = torch.relu(self.fc2(x))
        x = self.dropout(x)
        x = torch.relu(self.fc3(x))
        return self.fc4(x)

class EnhancedDQNTrainer:
    def __init__(self):
        # State includes: cpu, memory, pods, request_rate, error_rate,
        # coupling, cohesion, granularity, design_quality, dependencies
        self.state_size = 10
        # Expanded action space: maintain, scale_up, scale_up_by_2, scale_down, scale_down_by_2, scale_to_target_3, scale_to_target_5
        self.action_size = 7
        
        self.memory = deque(maxlen=5000)
        self.epsilon = 1.0
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.995
        self.learning_rate = 0.0005  # Reduced to prevent divergence
        self.gamma = 0.95
        self.batch_size = 32
        
        # Neural networks
        self.q_network = DQNNetwork(self.state_size, self.action_size)
        self.target_network = DQNNetwork(self.state_size, self.action_size)
        self.optimizer = optim.Adam(self.q_network.parameters(), lr=self.learning_rate)
        
        # Service dependencies for design metrics
        self.service_dependencies = {
            'frontend': 7, 'cartservice': 1, 'productcatalogservice': 0,
            'currencyservice': 0, 'paymentservice': 0, 'shippingservice': 0,
            'emailservice': 0, 'checkoutservice': 6, 'recommendationservice': 1,
            'adservice': 0, 'redis-cart': 0
        }
        
    def load_training_data(self):
        """Load and prepare training data from experiments"""
        print("="*60)
        print("Loading Training Data for DQN")
        print("="*60)
        
        training_sequences = []
        data_dir = "../data/raw"
        
        # Load experiment CSVs
        for file in os.listdir(data_dir):
            if file.endswith('.csv') and 'EXP_' in file:
                df = pd.read_csv(f"{data_dir}/{file}")
                
                # Determine experiment type
                if 'STATIC' in file:
                    experiment_type = 'static'
                elif 'HPA' in file:
                    experiment_type = 'hpa'
                elif 'RULE' in file:
                    experiment_type = 'rule_based'
                else:
                    continue
                
                # Check if design metrics exist
                has_design = 'coupling_score' in df.columns
                
                # Group by service and create sequences
                for service in df['service'].unique() if 'service' in df.columns else []:
                    service_data = df[df['service'] == service].sort_values('timestamp')
                    
                    for i in range(len(service_data) - 1):
                        state_row = service_data.iloc[i]
                        next_state_row = service_data.iloc[i + 1]
                        
                        # Create state vector with design principles
                        state = self.create_state_vector(state_row, service, has_design)
                        next_state = self.create_state_vector(next_state_row, service, has_design)
                        
                        # Determine action based on pod count change (expanded action space)
                        if 'pod_count' in state_row:
                            current_pods = state_row.get('pod_count', 1)
                            next_pods = next_state_row.get('pod_count', 1)
                            pod_change = next_pods - current_pods
                            
                            if pod_change == 0:
                                action = 0  # maintain
                            elif pod_change == 1:
                                action = 1  # scale_up
                            elif pod_change == 2:
                                action = 2  # scale_up_by_2
                            elif pod_change == -1:
                                action = 3  # scale_down
                            elif pod_change == -2:
                                action = 4  # scale_down_by_2
                            elif next_pods == 3:
                                action = 5  # scale_to_target_3
                            elif next_pods == 5:
                                action = 6  # scale_to_target_5
                            else:
                                action = 0  # maintain (fallback)
                        else:
                            # Default action based on experiment type
                            action = 0 if experiment_type == 'static' else 1
                        
                        # Calculate reward with design principles
                        reward = self.calculate_reward(state_row, next_state_row, has_design)
                        
                        training_sequences.append({
                            'state': state,
                            'action': action,
                            'reward': reward,
                            'next_state': next_state,
                            'done': (i == len(service_data) - 2)
                        })
        
        print(f"Loaded {len(training_sequences)} training sequences")
        
        # Always add balanced synthetic data to ensure action diversity
        print(f"Generating balanced synthetic training data...")
        synthetic_count = max(2000, len(training_sequences) * 2)  # At least 2x real data
        training_sequences.extend(self.generate_synthetic_sequences(synthetic_count))
        
        # Print action distribution
        action_dist = {}
        for seq in training_sequences:
            action = seq['action']
            action_dist[action] = action_dist.get(action, 0) + 1
        print(f"Training data action distribution: {action_dist}")
        
        return training_sequences
    
    def create_state_vector(self, row, service, has_design):
        """Create state vector including design metrics"""
        state = [
            row.get('cpu_usage', 0),
            row.get('memory_bytes', 0) / 1e9,  # Convert to GB
            row.get('pod_count', 1),
            row.get('latency_p95', 0) / 1000,  # Convert to seconds
            row.get('error_rate', 0),
            row.get('coupling_score', 0.5) if has_design else 0.5,
            row.get('cohesion_score', 0.7) if has_design else 0.7,
            row.get('granularity_score', 0.6) if has_design else 0.6,
            0.6,  # Default design quality
            self.service_dependencies.get(service, 0) / 10  # Normalized dependencies
        ]
        return np.array(state, dtype=np.float32)
    
    def calculate_reward(self, state_row, next_state_row, has_design):
        """Calculate reward considering both performance and design principles"""
        reward = 0
        
        # Performance rewards
        cpu_improved = state_row.get('cpu_usage', 0) - next_state_row.get('cpu_usage', 0)
        memory_improved = state_row.get('memory_bytes', 0) - next_state_row.get('memory_bytes', 0)
        latency_improved = state_row.get('latency_p95', 100) - next_state_row.get('latency_p95', 100)
        
        reward += cpu_improved * 10  # Reward CPU reduction
        reward += (memory_improved / 1e9) * 5  # Reward memory reduction
        reward += (latency_improved / 100) * 20  # Reward latency reduction
        
        # Error penalty
        error_increase = next_state_row.get('error_rate', 0) - state_row.get('error_rate', 0)
        reward -= error_increase * 100
        
        # Design principle rewards (if available)
        if has_design:
            # Reward low coupling
            coupling_improved = state_row.get('coupling_score', 0.5) - next_state_row.get('coupling_score', 0.5)
            reward += coupling_improved * 15
            
            # Reward high cohesion
            cohesion_improved = next_state_row.get('cohesion_score', 0.7) - state_row.get('cohesion_score', 0.7)
            reward += cohesion_improved * 15
            
            # Reward fine granularity
            granularity_improved = next_state_row.get('granularity_score', 0.6) - state_row.get('granularity_score', 0.6)
            reward += granularity_improved * 10
        
        # Clamp reward
        return np.clip(reward, -100, 100)
    
    def generate_synthetic_sequences(self, num_sequences):
        """Generate synthetic training sequences with balanced action distribution"""
        sequences = []
        
        # Ensure balanced action distribution
        actions_per_type = num_sequences // self.action_size
        action_counts = [actions_per_type] * self.action_size
        
        # Distribute remainder
        for i in range(num_sequences % self.action_size):
            action_counts[i] += 1
        
        action_idx = 0
        action_counter = 0
        
        for _ in range(num_sequences):
            # Random initial state
            state = np.random.rand(self.state_size)
            state[2] = np.random.randint(1, 6)  # Pod count 1-5
            
            # Balanced action selection
            if action_counter >= action_counts[action_idx]:
                action_idx = (action_idx + 1) % self.action_size
                action_counter = 0
            action = action_idx
            action_counter += 1
            
            # Simulate state transition
            next_state = state.copy()
            
            # Expanded action space handling
            if action == 0:  # maintain
                # Maintain is only good if CPU is in optimal range
                if 0.3 < state[0] < 0.7:
                    reward = 20  # Good to maintain when balanced (increased)
                elif state[0] > 0.8:
                    reward = -15  # Bad to maintain when overloaded
                elif state[0] < 0.2:
                    reward = -10  # Bad to maintain when underutilized
                else:
                    reward = 5  # Small positive reward
            elif action == 1:  # scale_up
                next_state[2] = min(5, state[2] + 1)
                next_state[0] *= 0.8  # CPU decreases
                next_state[3] *= 0.9  # Latency improves
                reward = 20 if state[0] > 0.7 else -5 if state[0] < 0.3 else 5
            elif action == 2:  # scale_up_by_2
                next_state[2] = min(5, state[2] + 2)
                next_state[0] *= 0.7  # CPU decreases more
                next_state[3] *= 0.8  # Latency improves more
                # Prefer incremental scaling over target actions
                reward = 35 if state[0] > 0.8 else -5 if state[0] < 0.3 else 10
            elif action == 3:  # scale_down
                next_state[2] = max(1, state[2] - 1)
                next_state[0] *= 1.2  # CPU increases
                next_state[3] *= 1.1  # Latency worsens
                if state[0] < 0.3:
                    reward = 15  # Good to scale down when underutilized
                elif state[0] > 0.7:
                    reward = -10  # Bad to scale down when overloaded
                else:
                    reward = 3  # Moderate when balanced
            elif action == 4:  # scale_down_by_2
                next_state[2] = max(1, state[2] - 2)
                next_state[0] *= 1.3  # CPU increases more
                next_state[3] *= 1.2  # Latency worsens more
                if state[0] < 0.2:
                    reward = 20  # Good to scale down significantly when very underutilized
                elif state[0] > 0.6:
                    reward = -15  # Bad to scale down when load is moderate/high
                else:
                    reward = -5  # Penalty otherwise
            elif action == 5:  # scale_to_target_3
                next_state[2] = 3
                current_pods = state[2]
                # Context-dependent: only good when CPU is moderate and pods need adjustment
                # Reduce rewards - prefer incremental actions
                if 0.4 < state[0] < 0.7 and abs(current_pods - 3) > 1:
                    reward = 10  # Reduced from 15 - prefer incremental scaling
                elif state[0] > 0.8:
                    reward = -15  # Bad to scale to 3 when overloaded (need more)
                elif state[0] < 0.3:
                    reward = -15  # Bad to scale to 3 when underutilized (waste)
                elif abs(current_pods - 3) <= 1:
                    reward = -10  # Penalty if already close to 3
                else:
                    reward = 0  # Neutral reward
            elif action == 6:  # scale_to_target_5
                next_state[2] = 5
                current_pods = state[2]
                # Only high reward if extreme overload AND currently under-scaled
                # Prefer scale_up_by_2 for most cases, only use this for extreme cases
                if state[0] > 0.9 and current_pods < 2:
                    reward = 30  # Extreme overload, very under-scaled
                elif state[0] > 0.85 and current_pods < 3:
                    reward = 25  # Extreme overload, under-scaled (reduced from 30)
                elif state[0] > 0.8:
                    reward = 10  # High load but prefer incremental (reduced from 20)
                elif state[0] < 0.5:
                    reward = -20  # Low load, bad to scale to 5 pods (waste resources)
                elif state[0] < 0.3:
                    reward = -25  # Very low load, very bad to scale to 5
                else:
                    reward = -5  # Penalty otherwise - prefer incremental actions
            
            # Design principle effects
            if action in [1, 2] and state[5] > 0.7:  # High coupling, scale up
                reward += 5
            if action in [3, 4] and state[6] > 0.8:  # High cohesion, scale down OK
                reward += 3
            
            sequences.append({
                'state': state,
                'action': action,
                'reward': reward,
                'next_state': next_state,
                'done': False
            })
        
        return sequences
    
    def train(self):
        """Train DQN with design principles"""
        print("="*60)
        print("ENHANCED DQN TRAINING")
        print("State Space: Performance + Design Principles")
        print("="*60)
        
        # Load training data
        sequences = self.load_training_data()
        
        if not sequences:
            print("No training data available!")
            return
        
        # Fill replay memory
        for seq in sequences:
            self.memory.append((
                seq['state'], seq['action'], seq['reward'],
                seq['next_state'], seq['done']
            ))
        
        print(f"\nTraining with {len(self.memory)} experiences")
        print("Training for 100 epochs...")
        
        # Training loop
        for epoch in range(100):
            total_loss = 0
            num_updates = 0
            
            # Train on batches
            for _ in range(min(100, len(self.memory) // self.batch_size)):
                if len(self.memory) >= self.batch_size:
                    loss = self.replay()
                    if loss is not None:
                        total_loss += loss
                        num_updates += 1
            
            # Update target network
            if epoch % 5 == 0:
                self.target_network.load_state_dict(self.q_network.state_dict())
            
            # Progress
            avg_loss = total_loss / max(1, num_updates)
            if epoch % 10 == 0 or epoch == 99:
                print(f"Epoch {epoch+1}/100: Loss={avg_loss:.4f}, Epsilon={self.epsilon:.3f}")
        
        # Save trained model
        print("\nSaving trained DQN model...")
        os.makedirs("../data/models", exist_ok=True)
        
        torch.save(self.q_network.state_dict(), "../data/models/dqn_model.pth")
        
        # Save configuration
        config = {
            'state_size': self.state_size,
            'action_size': self.action_size,
            'features': [
                'cpu_usage', 'memory_gb', 'pod_count', 'latency_sec', 'error_rate',
                'coupling_score', 'cohesion_score', 'granularity_score',
                'design_quality', 'dependency_count'
            ],
            'actions': [
                'maintain', 'scale_up', 'scale_up_by_2', 'scale_down', 
                'scale_down_by_2', 'scale_to_target_3', 'scale_to_target_5'
            ],
            'trained_epochs': 100,
            'training_samples': len(self.memory)
        }
        
        with open("../data/models/dqn_config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        print("✓ DQN model saved to ../data/models/dqn_model.pth")
        print("✓ Configuration saved to ../data/models/dqn_config.json")
        
        # Test the model
        self.test_model()
    
    def replay(self):
        """Train on batch of experiences"""
        if len(self.memory) < self.batch_size:
            return None
        
        batch = random.sample(self.memory, self.batch_size)
        states = torch.FloatTensor([e[0] for e in batch])
        actions = torch.LongTensor([e[1] for e in batch])
        rewards = torch.FloatTensor([e[2] for e in batch])
        next_states = torch.FloatTensor([e[3] for e in batch])
        dones = torch.FloatTensor([e[4] for e in batch])
        
        current_q_values = self.q_network(states).gather(1, actions.unsqueeze(1))
        next_q_values = self.target_network(next_states).max(1)[0].detach()
        target_q_values = rewards + (self.gamma * next_q_values * (1 - dones))
        
        loss = nn.MSELoss()(current_q_values.squeeze(), target_q_values)
        
        self.optimizer.zero_grad()
        loss.backward()
        # Add gradient clipping to prevent divergence
        torch.nn.utils.clip_grad_norm_(self.q_network.parameters(), max_norm=1.0)
        self.optimizer.step()
        
        # Decay epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
        
        return loss.item()
    
    def test_model(self):
        """Test the trained model and calculate accuracy"""
        print("\n" + "="*60)
        print("Testing DQN Model")
        print("="*60)
        
        test_scenarios = [
            {
                'name': 'High Load + High Coupling',
                'state': [0.9, 2.0, 2, 3.0, 0.1, 0.8, 0.5, 0.4, 0.4, 0.7],
                'expected': 'scale_up_by_2'
            },
            {
                'name': 'Low Load + High Cohesion',
                'state': [0.2, 0.5, 3, 0.5, 0.0, 0.2, 0.9, 0.8, 0.8, 0.1],
                'expected': 'scale_down'
            },
            {
                'name': 'Normal Load + Good Design',
                'state': [0.5, 1.0, 2, 1.0, 0.01, 0.3, 0.8, 0.7, 0.7, 0.3],
                'expected': 'maintain'
            },
            {
                'name': 'Extreme Load',
                'state': [0.95, 3.0, 2, 5.0, 0.2, 0.9, 0.3, 0.2, 0.2, 0.8],
                'expected': 'scale_to_target_5'
            }
        ]
        
        self.q_network.eval()
        actions = ['maintain', 'scale_up', 'scale_up_by_2', 'scale_down', 
                  'scale_down_by_2', 'scale_to_target_3', 'scale_to_target_5']
        
        correct = 0
        total = len(test_scenarios)
        q_values_list = []
        action_distribution = {action: 0 for action in actions}
        scenario_results = []
        
        for scenario in test_scenarios:
            state = torch.FloatTensor(scenario['state']).unsqueeze(0)
            
            with torch.no_grad():
                q_values = self.q_network(state)
                action_idx = q_values.argmax().item()
                action = actions[action_idx]
                q_values_np = q_values.numpy()[0]
                q_values_list.append(q_values_np.tolist())
            
            action_distribution[action] += 1
            
            is_correct = (action == scenario['expected'])
            if is_correct:
                correct += 1
            
            scenario_results.append({
                'scenario': scenario['name'],
                'expected': scenario['expected'],
                'predicted': action,
                'correct': is_correct,
                'q_values': q_values_np.tolist(),
                'max_q_value': float(np.max(q_values_np))
            })
            
            print(f"\nScenario: {scenario['name']}")
            print(f"  State: CPU={scenario['state'][0]:.1f}, Coupling={scenario['state'][5]:.1f}, "
                  f"Cohesion={scenario['state'][6]:.1f}")
            print(f"  Q-values: {q_values_np}")
            print(f"  Action: {action} (expected: {scenario['expected']})")
            print(f"  {'✓ Correct!' if is_correct else '✗ Incorrect'}")
        
        accuracy = (correct / total) * 100
        avg_q_value = np.mean([np.max(qv) for qv in q_values_list])
        max_q_value = np.max([np.max(qv) for qv in q_values_list])
        min_q_value = np.min([np.max(qv) for qv in q_values_list])
        
        print(f"\n{'='*60}")
        print(f"DQN Test Results:")
        print(f"  Test Accuracy: {accuracy:.1f}% ({correct}/{total})")
        print(f"  Average Q-value: {avg_q_value:.4f}")
        print(f"  Max Q-value: {max_q_value:.4f}")
        print(f"  Min Q-value: {min_q_value:.4f}")
        print(f"  Action Distribution: {action_distribution}")
        
        # Save test results to config
        config_path = "../data/models/dqn_config.json"
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = json.load(f)
            config['test_accuracy'] = accuracy
            config['test_scenarios'] = total
            config['correct_predictions'] = correct
            config['average_q_value'] = float(avg_q_value)
            config['max_q_value'] = float(max_q_value)
            config['min_q_value'] = float(min_q_value)
            config['action_distribution'] = action_distribution
            config['test_results'] = scenario_results
            with open(config_path, 'w') as f:
                json.dump(config, f, indent=2)
            print(f"  ✓ Test results saved to {config_path}")
        
        print("\n✅ DQN Training Complete!")
        print("The model is ready for AMOF controller integration")

if __name__ == "__main__":
    trainer = EnhancedDQNTrainer()
    trainer.train()
