# UPDATED FILES FOR YOUR SETUP

> **Note**: This file contains environment-specific setup instructions. The paths (`/mnt/user-data/outputs/`) are specific to a particular deployment environment. Users should adapt these instructions to their own setup.

## Your Configuration
- **Namespace**: gob-apps (not default)
- **Frontend URL**: http://boutique.local
- **Prometheus URL**: http://prometheus.local
- **Ingress**: Already configured (no port-forwarding needed)

## Use These Fixed Files:

### 1. Master Runner Script
```bash
# Adapt this path to your environment
cp /mnt/user-data/outputs/run_experiments_master_fixed.sh ~/amof-validation-phd/scripts/run_experiments_master.sh
chmod +x ~/amof-validation-phd/scripts/run_experiments_master.sh
```

### 2. Workload Generator
```bash
# Adapt this path to your environment
cp /mnt/user-data/outputs/enhanced_workload_generator_fixed.sh ~/amof-validation-phd/scripts/enhanced_workload_generator.sh
chmod +x ~/amof-validation-phd/scripts/enhanced_workload_generator.sh
```

### 3. Metrics Collector
```bash
# Adapt this path to your environment
cp /mnt/user-data/outputs/collect_metrics_continuous_fixed.py ~/amof-validation-phd/scripts/collect_metrics_continuous.py
```

### 4. Data Preparation (No changes needed)
```bash
# Adapt this path to your environment
cp /mnt/user-data/outputs/prepare_data_enhanced.py ~/amof-validation-phd/scripts/prepare_data_enhanced.py
```

### 5. RFC Training (No changes needed)
```bash
# Adapt this path to your environment
cp /mnt/user-data/outputs/train_rfc_enhanced.py ~/amof-validation-phd/scripts/train_rfc_enhanced.py
```

## Key Changes Made:

1. **run_experiments_master_fixed.sh**:
   - Removed all port-forwarding code
   - Changed namespace from "default" to "gob-apps"
   - Added --prometheus http://prometheus.local to all metric collection calls
   - Added URL validation checks

2. **enhanced_workload_generator_fixed.sh**:
   - Set FRONTEND_URL="http://boutique.local"
   - Changed chaos injection to use gob-apps namespace

3. **collect_metrics_continuous_fixed.py**:
   - Default prometheus_url='http://prometheus.local'
   - All queries use namespace="gob-apps"
   - Added fallback for non-Istio environments

## Quick Test Command:
```bash
# Test if everything works
cd ~/amof-validation-phd/scripts
./run_experiments_master.sh
# Choose option 2 for quick validation
```

## Verify Setup:
```bash
# Check boutique is accessible
curl -I http://boutique.local

# Check prometheus is accessible  
curl http://prometheus.local/api/v1/query?query=up

# Check pods in gob-apps namespace
microk8s kubectl get pods -n gob-apps
```

## Important Notes:

- **Path Adaptation**: All paths in this file (`/mnt/user-data/outputs/`, `~/amof-validation-phd/`) should be adapted to your local environment
- **Default Scripts**: The repository already contains working versions of these scripts. This file is for reference if you need to update them from a specific source
- **Configuration**: Update the `PROJECT_DIR` variable in scripts to match your installation path

All files are ready to use with your setup!
