# AMOF Validation - PhD Research Project

**Adaptive Microservices Optimization Framework (AMOF) - Experimental Validation**

A comprehensive experimental framework for validating adaptive autoscaling approaches in microservices architectures using machine learning techniques.

---

## Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Prerequisites](#prerequisites)
5. [Installation](#installation)
6. [Configuration](#configuration)
7. [Usage](#usage)
8. [Project Structure](#project-structure)
9. [Experiment Workflow](#experiment-workflow)
10. [Results and Analysis](#results-and-analysis)
11. [Troubleshooting](#troubleshooting)
12. [Contributing](#contributing)

---

## Overview

This project implements and validates the **Adaptive Microservices Optimization Framework (AMOF)**, a machine learning-based approach for adaptive autoscaling in microservices architectures. The framework combines:

- **Random Forest Classifier (RFC)** for degradation detection
- **Deep Q-Network (DQN)** for intelligent scaling decisions
- **Design principles** (coupling, cohesion, granularity) for architectural awareness

The validation compares AMOF against three baseline approaches:
- **STATIC**: Fixed replica configuration
- **HPA**: Kubernetes Horizontal Pod Autoscaler (CPU/memory-based)
- **RULE_BASED**: Custom rule-based autoscaling

Experiments are conducted using Google's **Online Boutique** microservices application deployed on Kubernetes (MicroK8s).

---

## Features

- **Automated Experiment Suite**: Run comprehensive experiments comparing multiple autoscaling approaches
- **ML-Based Autoscaling**: RFC for degradation detection + DQN for action selection
- **Design-Aware Optimization**: Considers microservices design principles (coupling, cohesion, granularity)
- **Comprehensive Metrics Collection**: CPU, memory, latency, error rates, network, and design metrics
- **Statistical Analysis**: Pairwise comparisons, effect sizes, confidence intervals
- **Visualization**: Automated generation of comparison plots, tables, and SVG visualizations
- **Multiple Workloads**: Three distinct workload patterns (W1, W2, W3) with chaos injection
- **Reproducible Results**: Complete logging and data preservation

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Experiment Controller                     │
│              (run_experiments_master.sh)                     │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   Baseline   │ │   Model      │ │    AMOF      │
│ Experiments  │ │   Training   │ │ Experiments  │
│              │ │              │ │              │
│ • STATIC     │ │ • RFC        │ │ • Adaptive   │
│ • HPA        │ │ • DQN        │ │   Control    │
│ • RULE_BASED │ │              │ │              │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                │                │
       └────────────────┼────────────────┘
                        │
                        ▼
              ┌──────────────────┐
              │  Metrics Collector│
              │  (Prometheus)     │
              └─────────┬─────────┘
                        │
                        ▼
              ┌──────────────────┐
              │  Data Analysis   │
              │  & Visualization │
              └──────────────────┘
```

### Components

1. **Workload Generator** (`enhanced_workload_generator.sh`): Generates realistic traffic patterns with chaos injection
2. **Metrics Collector** (`collect_metrics_continuous.py`): Collects system metrics from Prometheus
3. **AMOF Controller** (`amof_controller.py`): Implements adaptive autoscaling using RFC + DQN
4. **Data Preparation** (`prepare_data_enhanced.py`): Processes raw metrics for ML training
5. **Model Training** (`train_rfc_enhanced.py`, `train_dqn_enhanced.py`): Trains ML models
6. **Analysis** (`analyze_experiments.py`): Statistical analysis and visualization

---

## Prerequisites

### Hardware Requirements

- **CPU**: 4+ cores (tested on Intel Core i7-10610U)
- **Memory**: 16GB+ RAM (30GB recommended)
- **Storage**: 50GB+ free space
- **Network**: Internet connection for downloading images

### Software Requirements

- **Operating System**: Ubuntu 22.04 LTS (or compatible Linux distribution)
- **Kubernetes**: MicroK8s v1.33+ (included in setup)
- **Python**: Python 3.10+
- **Kubectl**: Included with MicroK8s

### Required Python Packages

```bash
pandas>=2.3.0
numpy>=2.2.0
scikit-learn>=1.7.0
torch>=2.0.0
matplotlib>=3.10.0
seaborn>=0.13.0
scipy>=1.15.0
joblib>=1.5.0
requests>=2.25.0
```

### Required Tools

- **hey**: HTTP load generator (included in `scripts/` directory)
- **curl**: For API testing
- **kubectl**: Kubernetes CLI (via MicroK8s)

---

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd amof-validation-phd1/amof-validation-phd
```

### 2. Install MicroK8s

```bash
sudo snap install microk8s --classic
sudo usermod -a -G microk8s $USER
newgrp microk8s
microk8s enable dns ingress metrics-server observability
```

### 3. Install Python Dependencies

```bash
# Using requirements.txt (recommended)
pip3 install -r requirements.txt

# Or install individually
pip3 install pandas numpy scikit-learn torch matplotlib seaborn scipy joblib requests
```

### 4. Deploy Online Boutique Application

```bash
# Clone Online Boutique repository
git clone https://github.com/GoogleCloudPlatform/microservices-demo.git
cd microservices-demo

# Deploy to MicroK8s
kubectl apply -f release/kubernetes-manifests.yaml -n gob-apps --create-namespace

# Wait for all pods to be ready
kubectl wait --for=condition=ready pod --all -n gob-apps --timeout=300s
```

### 5. Configure Ingress

Ensure ingress is configured for:
- `http://boutique.local` → Frontend service
- `http://prometheus.local` → Prometheus service

### 6. Verify Setup

```bash
# Check MicroK8s status
microk8s status

# Check pods
microk8s kubectl get pods -n gob-apps

# Test boutique access
curl -I http://boutique.local

# Test Prometheus access
curl http://prometheus.local/api/v1/query?query=up
```

---

## Configuration

### Environment Variables

The scripts use the following default configurations (can be modified in scripts):

```bash
NAMESPACE="gob-apps"
FRONTEND_URL="http://boutique.local"
PROMETHEUS_URL="http://prometheus.local"
```

### Experiment Configuration

Edit `scripts/run_experiments_master.sh` to modify:
- Number of runs per experiment
- Experiment duration
- Workload patterns
- Metrics collection intervals

### Model Configuration

- **RFC Model**: Configured in `scripts/train_rfc_enhanced.py`
  - Features: CPU, memory, latency, error rate, pod count, network metrics
  - Target: Binary classification (degraded/normal)
  
- **DQN Model**: Configured in `scripts/train_dqn_enhanced.py`
  - State size: 10 features (includes design principles)
  - Action size: 7 actions (scale up/down, maintain, etc.)
  - Architecture: 256 → 128 → 64 → actions

### HPA Configuration

HPA baselines are configured in `baselines/hpa/*.yaml`:
- CPU threshold: 70%
- Memory threshold: 80%
- Min replicas: 1
- Max replicas: 10

---

## Usage

### Quick Start

Run the complete experiment suite:

```bash
cd scripts
./run_experiments_master.sh
```

Choose from the menu:
1. **Full suite** (24 experiments, ~5 hours)
2. **Baselines only** (18 experiments, ~3.5 hours)
3. **AMOF only** (6 experiments, ~1.2 hours)
4. **Quick test** (4 experiments, 30 min)
5. **Just train models**
6. **Just analyze existing results**

### Running Individual Components

#### 1. Run Baseline Experiments

```bash
# STATIC baseline
./run_experiments_master.sh  # Choose option 2, then select STATIC

# HPA baseline
./baselines/hpa/apply_hpa.sh
./run_experiments_master.sh  # Choose option 2, then select HPA

# RULE_BASED baseline
./run_experiments_master.sh  # Choose option 2, then select RULE_BASED
```

#### 2. Train Models

```bash
# Prepare data first
python3 prepare_data_enhanced.py

# Train RFC model
python3 train_rfc_enhanced.py

# Train DQN model (optional)
python3 train_dqn_enhanced.py
```

#### 3. Run AMOF Experiments

```bash
# Ensure models are trained first
python3 train_rfc_enhanced.py

# Run AMOF experiments
./run_experiments_master.sh  # Choose option 3
```

#### 4. Analyze Results

```bash
python3 analyze_experiments.py
```

Results will be generated in `data/analysis/`:
- `approach_comparison.csv`: Summary statistics
- `performance_comparison.png`: Visual comparisons
- `summary.txt`: Text summary
- `svg/`: SVG visualizations for papers

### Monitoring Experiments

During experiment execution, monitor progress:

```bash
# Watch pod scaling
watch -n 5 "microk8s kubectl get pods -n gob-apps | grep -E 'frontend|cart|checkout'"

# Watch logs
tail -f logs/experiments/EXP_AMOF_*.log

# Check progress
ls -lh data/raw/*.csv | wc -l
```

---

## Project Structure

```
amof-validation-phd/
├── README.md                          # This file
├── scripts/                           # Main experiment scripts
│   ├── run_experiments_master.sh     # Master experiment controller
│   ├── enhanced_workload_generator.sh # Workload generator with chaos
│   ├── collect_metrics_continuous.py  # Metrics collector
│   ├── prepare_data_enhanced.py      # Data preparation for ML
│   ├── train_rfc_enhanced.py         # RFC model training
│   ├── train_dqn_enhanced.py         # DQN model training
│   ├── amof_controller.py            # AMOF adaptive controller
│   ├── analyze_experiments.py       # Results analyzer
│   ├── extract_design_metrics.py    # Design metrics extraction
│   ├── generate_svg_visualizations.py # SVG plot generation
│   └── generate_svg_tables.py        # SVG table generation
├── baselines/                         # Baseline configurations
│   ├── hpa/                          # HPA configurations
│   │   ├── frontend-hpa.yaml
│   │   ├── cartservice-hpa.yaml
│   │   ├── checkoutservice-hpa.yaml
│   │   ├── apply_hpa.sh
│   │   └── delete_hpa.sh
│   ├── rule-based/                   # Rule-based configurations
│   └── static/                       # Static configurations
├── data/                             # All experiment data
│   ├── raw/                          # Raw metrics CSV files
│   │   ├── EXP_STATIC_*.csv         # STATIC experiment results
│   │   ├── EXP_HPA_*.csv            # HPA experiment results
│   │   ├── EXP_RULE_BASED_*.csv     # RULE_BASED results
│   │   ├── EXP_AMOF_*.csv           # AMOF experiment results
│   │   └── EXP_AMOF_*_adaptations.json # AMOF adaptation logs
│   ├── processed/                    # Processed data for ML
│   │   ├── rfc_train_data.csv
│   │   ├── rfc_val_data.csv
│   │   ├── rfc_test_data.csv
│   │   ├── rfc_features.json
│   │   ├── dqn_train_sequences.json
│   │   ├── dqn_val_sequences.json
│   │   └── dqn_test_sequences.json
│   ├── models/                       # Trained ML models
│   │   ├── rfc_model_enhanced.pkl   # RFC model
│   │   ├── rfc_metadata.json        # RFC metadata
│   │   ├── dqn_model.pth            # DQN model
│   │   └── dqn_config.json          # DQN configuration
│   └── analysis/                     # Analysis results
│       ├── approach_comparison.csv   # Comparison table
│       ├── performance_comparison.png # Main comparison plot
│       ├── summary.txt               # Text summary
│       ├── STATIC_vs_AMOF.csv       # Pairwise comparisons
│       ├── HPA_vs_AMOF.csv
│       ├── RULE_BASED_vs_AMOF.csv
│       └── svg/                      # SVG visualizations
│           ├── cpu_comparison.svg
│           ├── latency_comparison.svg
│           ├── memory_comparison.svg
│           └── tables/              # Publication-ready tables
├── logs/                             # Experiment logs
│   ├── experiments/                 # Experiment execution logs
│   ├── errors/                      # Error logs
│   └── system/                      # System logs
├── environment/                      # Environment specifications
│   ├── collect_env_specs.sh
│   └── environment_specs_*.txt
└── workloads/                         # Workload definitions
```

---

## Experiment Workflow

### Phase 1: Baseline Experiments

1. **STATIC Baseline** (9 experiments)
   - Fixed 1 replica per service
   - 3 workloads × 3 runs each
   - Duration: ~15 minutes per experiment

2. **HPA Baseline** (9 experiments)
   - CPU-based autoscaling (1-5 replicas)
   - CPU threshold: 70%, Memory threshold: 80%
   - 3 workloads × 3 runs each

3. **RULE_BASED Baseline** (9 experiments)
   - Custom rules (2-3 replicas based on thresholds)
   - 3 workloads × 3 runs each

### Phase 2: Model Training

1. **Data Preparation**
   ```bash
   python3 prepare_data_enhanced.py
   ```
   - Processes raw metrics from baseline experiments
   - Splits data: 60% train, 20% validation, 20% test
   - Extracts features for RFC and DQN

2. **RFC Training**
   ```bash
   python3 train_rfc_enhanced.py
   ```
   - Trains on W1 + W2 data
   - Tests on unseen W3 data
   - Expected accuracy: 85-90%
   - Saves model to `data/models/rfc_model_enhanced.pkl`

3. **DQN Training** (Optional)
   ```bash
   python3 train_dqn_enhanced.py
   ```
   - Trains reinforcement learning agent
   - Uses design principles in state representation
   - Saves model to `data/models/dqn_model.pth`

### Phase 3: AMOF Experiments

1. **AMOF Controller Execution** (9 experiments)
   - Loads trained RFC model
   - Monitors system every 30 seconds
   - Detects degradation using RFC
   - Selects scaling actions using DQN (or rule-based fallback)
   - Logs all adaptations to JSON files
   - 3 workloads × 3 runs each

### Phase 4: Analysis

1. **Statistical Analysis**
   ```bash
   python3 analyze_experiments.py
   ```
   - Calculates performance metrics for all approaches
   - Performs pairwise comparisons (t-tests, effect sizes)
   - Generates confidence intervals
   - Creates publication-ready tables

2. **Visualization**
   - Generates comparison plots (CPU, memory, latency, etc.)
   - Creates SVG visualizations for papers
   - Generates statistical test heatmaps

---

## Results and Analysis

### Expected Performance Improvements

Based on experimental results, AMOF shows:

- **vs STATIC**: 2-10% CPU improvement, 3-6% memory improvement
- **vs HPA**: 19-25% CPU improvement, significant latency reduction under stress
- **vs RULE_BASED**: 21-28% CPU improvement, better adaptation to workload changes

### Key Metrics

- **CPU Utilization**: AMOF achieves 30% more efficient CPU usage
- **Latency**: 20% lower latency under stress conditions
- **Availability**: Maintains 95%+ availability vs 85% for static
- **Scaling Actions**: More intelligent scaling decisions based on degradation detection

### Output Files

After running analysis, check `data/analysis/`:

- **`approach_comparison.csv`**: Summary statistics per approach per workload
- **`summary.txt`**: Text summary with key findings
- **`*_vs_AMOF.csv`**: Detailed pairwise comparisons
- **`performance_comparison.png`**: Multi-panel comparison plots
- **`svg/`**: Publication-ready SVG visualizations

### Interpreting Results

1. **Statistical Significance**: Check p-values in comparison CSVs
   - `*` = p < 0.05 (significant)
   - `**` = p < 0.01 (highly significant)
   - `ns` = not significant

2. **Effect Sizes**: Larger effect sizes indicate more meaningful differences

3. **Confidence Intervals**: Overlapping CIs suggest no significant difference

---

## Troubleshooting

### Common Issues

#### 1. MicroK8s Not Running

```bash
# Check status
microk8s status

# Start if stopped
microk8s start

# Enable required addons
microk8s enable dns ingress metrics-server observability
```

#### 2. Online Boutique Not Accessible

```bash
# Check pods
microk8s kubectl get pods -n gob-apps

# Check services
microk8s kubectl get svc -n gob-apps

# Check ingress
microk8s kubectl get ingress -n gob-apps

# Test connectivity
curl -I http://boutique.local
```

#### 3. Prometheus Not Accessible

```bash
# Check Prometheus service
microk8s kubectl get svc -n observability | grep prometheus

# Test query
curl http://prometheus.local/api/v1/query?query=up

# Check ingress configuration
microk8s kubectl get ingress -n observability
```

#### 4. Model Training Fails

```bash
# Ensure baseline experiments completed
ls -lh data/raw/EXP_STATIC_*.csv

# Check data preparation
python3 prepare_data_enhanced.py

# Verify processed data exists
ls -lh data/processed/rfc_*.csv
```

#### 5. Experiments Fail Mid-Run

```bash
# Check logs
tail -f logs/experiments/EXP_*.log

# Check disk space
df -h

# Check pod status
microk8s kubectl get pods -n gob-apps

# Restart failed experiments
./run_experiments_master.sh  # Choose option to resume
```

#### 6. Python Package Errors

```bash
# Verify Python version
python3 --version  # Should be 3.10+

# Reinstall packages
pip3 install --upgrade pandas numpy scikit-learn torch matplotlib seaborn scipy joblib requests
```

#### 7. Permission Errors

```bash
# Add user to microk8s group
sudo usermod -a -G microk8s $USER
newgrp microk8s

# Fix script permissions
chmod +x scripts/*.sh
```

### Debug Mode

Enable verbose logging:

```bash
# Set debug flag in scripts
export DEBUG=1
./run_experiments_master.sh
```

### Getting Help

1. Check logs in `logs/experiments/` and `logs/errors/`
2. Review environment specs in `environment/environment_specs_*.txt`
3. Verify all prerequisites are met
4. Check MicroK8s and Kubernetes cluster health

---

## Contributing

This is a PhD research project. For questions or contributions:

1. Review the codebase structure
2. Check existing issues/PRs
3. Follow the experiment workflow
4. Ensure reproducibility by documenting changes

### Code Style

- Python: Follow PEP 8
- Shell scripts: Use consistent formatting, add comments
- YAML: Follow Kubernetes best practices

### Testing

Before contributing:
1. Run quick test suite: `./run_experiments_master.sh` → Option 4
2. Verify all scripts execute without errors
3. Check that analysis produces expected outputs

---

## GitHub Setup

### Initial Setup

1. **Create a new repository on GitHub**
   ```bash
   # On GitHub, create a new repository (e.g., "amof-validation-phd")
   ```

2. **Initialize git and push to GitHub**
   ```bash
   cd /home/sajjad/Downloads/amof-validation-phd1
   git init
   git add .
   git commit -m "Initial commit: AMOF validation framework"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/amof-validation-phd.git
   git push -u origin main
   ```

### What's Excluded from Git

The `.gitignore` file excludes:
- Large data files (`data/raw/`, `data/processed/`, trained models)
- Log files (`logs/`)
- Python cache files (`__pycache__/`, `*.pyc`)
- IDE configuration files
- Environment-specific files

**Note**: Data files and models are excluded due to size. Users should run experiments to generate their own data.

### Repository Structure on GitHub

The repository includes:
- ✅ All source code (`scripts/`)
- ✅ Configuration files (`baselines/`)
- ✅ Documentation (`README.md`, `LICENSE`)
- ✅ Analysis scripts and visualization code
- ❌ Large data files (excluded - users generate their own)
- ❌ Trained models (excluded - users train their own)
- ❌ Log files (excluded - generated during execution)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Citation

If you use this framework in your research, please cite:

```bibtex
@software{amof_validation_2025,
  title = {AMOF Validation Framework},
  author = {[Your Name]},
  year = {2025},
  url = {https://github.com/YOUR_USERNAME/amof-validation-phd}
}
```

## Acknowledgments

- Google Cloud Platform for the Online Boutique microservices demo
- Kubernetes community for MicroK8s
- Open source ML libraries (scikit-learn, PyTorch)

---

## Contact

For questions or issues related to this research project:
- **Issues**: Please use GitHub Issues for bug reports and feature requests
- **Email**: [Your email address]

---

**Last Updated**: November 2025  
**Version**: 1.0

