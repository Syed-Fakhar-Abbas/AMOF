#!/bin/bash
# Complete Missing Steps Script
# Fixes: Missing STATIC W3 RUN2, DQN training, AMOF experiments

set -e

cd ~/amof-validation-phd/scripts

echo "=========================================="
echo "COMPLETING MISSING STEPS"
echo "=========================================="

# Step 1: Run missing STATIC W3 RUN2
echo ""
echo "Step 1: Running missing STATIC W3 RUN2 experiment..."
echo "=========================================="

# Ensure static configuration
for service in $(microk8s kubectl get deploy -n gob-apps -o name); do
    microk8s kubectl scale $service -n gob-apps --replicas=1 &>/dev/null || true
done
# Remove any HPA
for hpa in $(microk8s kubectl get hpa -n gob-apps -o name 2>/dev/null); do
    microk8s kubectl delete $hpa -n gob-apps &>/dev/null || true
done

sleep 3

# Start metrics collection
python3 collect_metrics_continuous.py \
    --prometheus http://prometheus.local \
    --experiment EXP_STATIC_W3_RUN2 \
    --output ../data/raw/EXP_STATIC_W3_RUN2.csv &
METRICS_PID=$!
sleep 3

# Run workload
./enhanced_workload_generator.sh W3 2 EXP_STATIC_W3_RUN2

# Stop metrics
sleep 3
kill $METRICS_PID 2>/dev/null || true
wait $METRICS_PID 2>/dev/null || true
sleep 15

echo "✓ STATIC W3 RUN2 completed"

# Step 2: Train DQN model
echo ""
echo "Step 2: Training DQN model..."
echo "=========================================="
python3 train_dqn_enhanced.py
echo "✓ DQN model trained"

# Step 3: Run AMOF experiments
echo ""
echo "Step 3: Running AMOF experiments..."
echo "=========================================="
./run_experiments_master.sh <<EOF
3
EOF

# Step 4: Re-run analysis
echo ""
echo "Step 4: Re-running analysis..."
echo "=========================================="
python3 analyze_experiments.py --input ../data/raw --output ../data/analysis

echo ""
echo "=========================================="
echo "✅ ALL STEPS COMPLETED!"
echo "=========================================="
echo ""
echo "Check results:"
echo "  cat ../data/analysis/summary.txt"
echo "  cat ../data/analysis/STATIC_vs_AMOF.csv"
echo "  cat ../data/analysis/HPA_vs_AMOF.csv"
echo "  cat ../data/analysis/RULE_BASED_vs_AMOF.csv"

