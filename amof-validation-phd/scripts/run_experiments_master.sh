#!/bin/bash

# Master Experiment Runner v3.0 - COMPLETE WITH AMOF
# Runs all 24 experiments (18 baseline + 6 AMOF) - Optimized

set -e

# Configuration
PROJECT_DIR=~/amof-validation-phd
SCRIPTS_DIR=$PROJECT_DIR/scripts
DATA_DIR=$PROJECT_DIR/data
LOGS_DIR=$PROJECT_DIR/logs

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Functions
log_info() {
    echo -e "${GREEN}[$(date +%H:%M:%S)]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[$(date +%H:%M:%S)]${NC} $1"
}

log_error() {
    echo -e "${RED}[$(date +%H:%M:%S)]${NC} $1"
}

print_header() {
    echo ""
    echo "=============================================="
    echo "$1"
    echo "=============================================="
    echo ""
}

check_prerequisites() {
    print_header "Checking Prerequisites"
    
    # Check MicroK8s
    if ! microk8s status &>/dev/null; then
        log_error "MicroK8s not running!"
        exit 1
    fi
    log_info "✓ MicroK8s is running"
    
    # Check Online Boutique in gob-apps namespace
    PODS=$(microk8s kubectl get pods -n gob-apps --no-headers | wc -l)
    if [ $PODS -lt 10 ]; then
        log_error "Online Boutique not fully deployed!"
        exit 1
    fi
    log_info "✓ Online Boutique deployed ($PODS pods)"
    
    # Check Prometheus
    if ! microk8s kubectl get svc -n observability | grep prometheus &>/dev/null; then
        log_error "Prometheus not enabled!"
        exit 1
    fi
    log_info "✓ Prometheus is running"
    
    # Test URLs
    if ! curl -s http://prometheus.local/api/v1/query?query=up > /dev/null; then
        log_warn "Cannot reach prometheus.local - check ingress"
    else
        log_info "✓ Prometheus accessible at prometheus.local"
    fi
    
    if ! curl -s http://boutique.local > /dev/null; then
        log_warn "Cannot reach boutique.local - check ingress"
    else
        log_info "✓ Boutique accessible at boutique.local"
    fi
    
    # Check hey tool
    if [ ! -f "$SCRIPTS_DIR/hey" ]; then
        log_error "hey tool not found!"
        exit 1
    fi
    log_info "✓ hey load generator found"
    
    # Check Python packages
    python3 -c "import pandas, numpy, sklearn, torch" 2>/dev/null || {
        log_error "Python packages not installed!"
        exit 1
    }
    log_info "✓ Python packages installed"
    
    # Check scripts exist
    REQUIRED_SCRIPTS=(
        "enhanced_workload_generator.sh"
        "collect_metrics_continuous.py"
        "prepare_data_enhanced.py"
        "train_rfc_enhanced.py"
        "amof_controller.py"
        "analyze_experiments.py"
    )
    
    for script in "${REQUIRED_SCRIPTS[@]}"; do
        if [ ! -f "$SCRIPTS_DIR/$script" ]; then
            log_warn "Missing script: $script"
        fi
    done
}

run_baseline_experiments() {
    local BASELINE_TYPE=$1
    local BASELINE_NUM=$2
    print_header "Running $BASELINE_TYPE Experiments"
    
    # Apply configuration
    case $BASELINE_TYPE in
        STATIC)
            log_info "Configuring static resource allocation..."
            for service in $(microk8s kubectl get deploy -n gob-apps -o name); do
                microk8s kubectl patch $service -n gob-apps -p '{"spec":{"replicas":1}}' &>/dev/null || true
            done
            # Remove any HPA
            for hpa in $(microk8s kubectl get hpa -n gob-apps -o name 2>/dev/null); do
                microk8s kubectl delete $hpa -n gob-apps &>/dev/null || true
            done
            ;;
        HPA)
            log_info "Configuring HPA autoscaling..."
            for service in $(microk8s kubectl get deploy -n gob-apps -o name | grep -v redis); do
                SERVICE_NAME=$(echo $service | cut -d'/' -f2)
                microk8s kubectl autoscale $service -n gob-apps \
                    --min=1 --max=5 \
                    --cpu-percent=70 &>/dev/null || true
            done
            ;;
        RULE_BASED)
            log_info "Configuring rule-based scaling..."
            for service in $(microk8s kubectl get deploy -n gob-apps -o name | grep -v redis); do
                SERVICE_NAME=$(echo $service | cut -d'/' -f2)
                microk8s kubectl autoscale $service -n gob-apps \
                    --min=2 --max=3 \
                    --cpu-percent=60 &>/dev/null || true
            done
            ;;
    esac
    
    # Run experiments for each workload
    WORKLOAD_NUM=0
    for WORKLOAD in W1 W2 W3; do
        WORKLOAD_NUM=$((WORKLOAD_NUM + 1))
        for RUN in 1 2; do
            EXPERIMENT_NAME="EXP_${BASELINE_TYPE}_${WORKLOAD}_RUN${RUN}"
            log_info "Starting $EXPERIMENT_NAME"
            
            # Start metrics collection
            log_info "  Starting metrics collection..."
            python3 $SCRIPTS_DIR/collect_metrics_continuous.py \
                --prometheus http://prometheus.local \
                --experiment $EXPERIMENT_NAME \
                --output $DATA_DIR/raw/${EXPERIMENT_NAME}.csv &
            METRICS_PID=$!
            sleep 3
            
            # Run workload
            log_info "  Running workload $WORKLOAD (run $RUN)..."
            bash $SCRIPTS_DIR/enhanced_workload_generator.sh \
                $WORKLOAD $RUN $EXPERIMENT_NAME \
                2>&1 | tee $LOGS_DIR/experiments/${EXPERIMENT_NAME}.log
            
            # Stop metrics collection
            sleep 3
            kill $METRICS_PID 2>/dev/null || true
            wait $METRICS_PID 2>/dev/null || true
            
            # Cool-down period
            log_info "  Cool-down period (15 seconds)..."
            sleep 15
            
            # Verify data collection
            if [ -f "$DATA_DIR/raw/${EXPERIMENT_NAME}.csv" ]; then
                LINES=$(wc -l < "$DATA_DIR/raw/${EXPERIMENT_NAME}.csv")
                log_info "  ✓ Collected $LINES data points"
            else
                log_error "  ✗ No data collected!"
            fi
            
            # Progress update
            TOTAL_BASELINE=$((3 * 3 * 2))  # 3 approaches × 3 workloads × 2 runs
            COMPLETED=$(((BASELINE_NUM - 1) * 6 + (WORKLOAD_NUM - 1) * 2 + RUN))
            PROGRESS=$((COMPLETED * 100 / TOTAL_BASELINE))
            log_info "Baseline Progress: $COMPLETED/$TOTAL_BASELINE ($PROGRESS%)"
        done
    done
}

train_models() {
    print_header "Training Models"
    
    # Prepare data
    log_info "Preparing training data..."
    python3 $SCRIPTS_DIR/prepare_data_enhanced.py
    
    # Train RFC
    log_info "Training Random Forest Classifier..."
    python3 $SCRIPTS_DIR/train_rfc_enhanced.py
    
    # Train DQN (required for AMOF)
    if [ -f "$SCRIPTS_DIR/train_dqn_enhanced.py" ]; then
        log_info "Training DQN model..."
        python3 $SCRIPTS_DIR/train_dqn_enhanced.py || log_warn "DQN training failed (AMOF will use RFC only)"
    else
        log_warn "DQN training script not found (AMOF will use RFC only)"
    fi
}

run_amof_experiments() {
    print_header "Running AMOF Experiments"
    
    # Check if RFC model exists
    if [ ! -f "$DATA_DIR/models/rfc_model_enhanced.pkl" ]; then
        log_error "RFC model not found! Train models first."
        return 1
    fi
    
    log_info "RFC model found - AMOF ready"
    
    EXPERIMENT_NUM=0
    for WORKLOAD in W1 W2 W3; do
        for RUN in 1 2; do
            EXPERIMENT_NUM=$((EXPERIMENT_NUM + 1))
            EXPERIMENT_NAME="EXP_AMOF_${WORKLOAD}_RUN${RUN}"
            log_info "Starting $EXPERIMENT_NAME"
            
            # Reset to baseline state
            log_info "  Resetting to baseline state..."
            for service in $(microk8s kubectl get deploy -n gob-apps -o name); do
                microk8s kubectl scale $service -n gob-apps --replicas=1 &>/dev/null || true
            done
            sleep 3
            
            # Start AMOF controller
            log_info "  Starting AMOF controller..."
            python3 $SCRIPTS_DIR/amof_controller.py \
                --mode adaptive \
                --experiment $EXPERIMENT_NAME &
            AMOF_PID=$!
            sleep 3
            
            # Start metrics collection
            log_info "  Starting metrics collection..."
            python3 $SCRIPTS_DIR/collect_metrics_continuous.py \
                --prometheus http://prometheus.local \
                --experiment $EXPERIMENT_NAME \
                --output $DATA_DIR/raw/${EXPERIMENT_NAME}.csv &
            METRICS_PID=$!
            sleep 3
            
            # Run workload
            log_info "  Running workload $WORKLOAD with AMOF adaptation..."
            bash $SCRIPTS_DIR/enhanced_workload_generator.sh \
                $WORKLOAD $RUN $EXPERIMENT_NAME \
                2>&1 | tee $LOGS_DIR/experiments/${EXPERIMENT_NAME}.log
            
            # Stop processes
            sleep 3
            log_info "  Stopping AMOF controller..."
            kill $AMOF_PID 2>/dev/null || true
            kill $METRICS_PID 2>/dev/null || true
            wait $AMOF_PID 2>/dev/null || true
            wait $METRICS_PID 2>/dev/null || true
            
            # Cool-down
            log_info "  Cool-down period..."
            sleep 15
            
            # Verify data
            if [ -f "$DATA_DIR/raw/${EXPERIMENT_NAME}.csv" ]; then
                LINES=$(wc -l < "$DATA_DIR/raw/${EXPERIMENT_NAME}.csv")
                log_info "  ✓ Collected $LINES data points"
            fi
            
            # Check for adaptation log
            if [ -f "$DATA_DIR/raw/${EXPERIMENT_NAME}_adaptations.json" ]; then
                ADAPTATIONS=$(grep -c "action" "$DATA_DIR/raw/${EXPERIMENT_NAME}_adaptations.json" || echo "0")
                log_info "  ✓ AMOF performed $ADAPTATIONS adaptations"
            fi
            
            # Progress
            PROGRESS=$((EXPERIMENT_NUM * 100 / 6))
            log_info "AMOF Progress: $EXPERIMENT_NUM/6 ($PROGRESS%)"
        done
    done
}

analyze_results() {
    print_header "Analyzing Results"
    
    python3 $SCRIPTS_DIR/analyze_experiments.py \
        --input $DATA_DIR/raw \
        --output $DATA_DIR/analysis
    
    log_info "✓ Analysis complete"
    log_info "Results saved to: $DATA_DIR/analysis/"
}

cleanup() {
    log_warn "Cleaning up..."
    
    # Reset deployments to default
    for service in $(microk8s kubectl get deploy -n gob-apps -o name); do
        microk8s kubectl scale $service -n gob-apps --replicas=1 &>/dev/null || true
    done
    
    # Remove all HPA
    for hpa in $(microk8s kubectl get hpa -n gob-apps -o name 2>/dev/null); do
        microk8s kubectl delete $hpa -n gob-apps &>/dev/null || true
    done
    
    log_info "✓ Cleanup complete"
}

# Main execution
main() {
    print_header "AMOF VALIDATION EXPERIMENT RUNNER v3.0"
    log_info "Complete Suite: 24 Experiments (Optimized)"
    log_info "Configuration:"
    log_info "  Namespace: gob-apps"
    log_info "  Frontend: http://boutique.local"
    log_info "  Prometheus: http://prometheus.local"
    
    # Setup trap for cleanup
    trap cleanup EXIT
    
    # Check prerequisites
    check_prerequisites
    
    echo ""
    echo "Experiment Options:"
    echo "1) Full suite (24 experiments, ~5 hours)"
    echo "2) Baselines only (18 experiments, ~3.5 hours)"
    echo "3) AMOF only (6 experiments, ~1.2 hours)"
    echo "4) Quick test (4 experiments, 30 min)"
    echo "5) Just train models"
    echo "6) Just analyze existing results"
    read -p "Enter choice [1-6]: " CHOICE
    
    START_TIME=$(date +%s)
    
    case $CHOICE in
        1)
            # Full suite
            log_info "Running FULL SUITE (24 experiments)"
            
            # Run baselines
            BASELINE_NUM=1
            for BASELINE in STATIC HPA RULE_BASED; do
                run_baseline_experiments $BASELINE $BASELINE_NUM
                BASELINE_NUM=$((BASELINE_NUM + 1))
            done
            
            # Train models
            train_models
            
            # Run AMOF
            run_amof_experiments
            
            # Analyze
            analyze_results
            ;;
            
        2)
            # Baselines only
            log_info "Running BASELINES ONLY (18 experiments)"
            
            BASELINE_NUM=1
            for BASELINE in STATIC HPA RULE_BASED; do
                run_baseline_experiments $BASELINE $BASELINE_NUM
                BASELINE_NUM=$((BASELINE_NUM + 1))
            done
            
            train_models
            analyze_results
            ;;
            
        3)
            # AMOF only
            log_info "Running AMOF ONLY (6 experiments)"
            
            # Check if model exists
            if [ ! -f "$DATA_DIR/models/rfc_model_enhanced.pkl" ]; then
                log_warn "No trained model found. Training on existing data..."
                train_models
            fi
            
            run_amof_experiments
            analyze_results
            ;;
            
        4)
            # Quick test
            log_info "Running QUICK TEST (4 experiments)"
            
            # One of each type
            for BASELINE in STATIC HPA; do
                for WORKLOAD in W1 W3; do
                    for RUN in 1; do
                        EXPERIMENT_NAME="EXP_${BASELINE}_${WORKLOAD}_RUN${RUN}"
                        log_info "Quick test: $EXPERIMENT_NAME"
                        
                        python3 $SCRIPTS_DIR/collect_metrics_continuous.py \
                            --prometheus http://prometheus.local \
                            --experiment $EXPERIMENT_NAME \
                            --output $DATA_DIR/raw/${EXPERIMENT_NAME}.csv &
                        METRICS_PID=$!
                        sleep 3
                        
                        bash $SCRIPTS_DIR/enhanced_workload_generator.sh \
                            $WORKLOAD $RUN $EXPERIMENT_NAME
                        
                        kill $METRICS_PID 2>/dev/null || true
                        sleep 3
                    done
                done
            done
            
            train_models
            ;;
            
        5)
            # Just train
            train_models
            ;;
            
        6)
            # Just analyze
            analyze_results
            ;;
            
        *)
            log_error "Invalid choice!"
            exit 1
            ;;
    esac
    
    # Calculate total time
    END_TIME=$(date +%s)
    DURATION=$((END_TIME - START_TIME))
    HOURS=$((DURATION / 3600))
    MINUTES=$(((DURATION % 3600) / 60))
    
    print_header "EXPERIMENT COMPLETE!"
    
    log_info "Summary:"
    log_info "  Duration: ${HOURS}h ${MINUTES}m"
    log_info "  Total experiments: $(ls $DATA_DIR/raw/*.csv 2>/dev/null | wc -l)"
    log_info "  Models trained: $(ls $DATA_DIR/models/*.pkl 2>/dev/null | wc -l)"
    log_info "  Logs: $LOGS_DIR/experiments/"
    log_info "  Analysis: $DATA_DIR/analysis/"
    
    # Show model performance if available
    if [ -f "$DATA_DIR/models/rfc_metadata.json" ]; then
        echo ""
        log_info "Model Performance:"
        python3 -c "
import json
with open('$DATA_DIR/models/rfc_metadata.json') as f:
    meta = json.load(f)
    if 'results' in meta:
        test_acc = meta['results'].get('test', {}).get('accuracy', 0)
        print(f'  Test Accuracy (W3): {test_acc:.1%}')
"
    fi
    
    # Show key results if available
    if [ -f "$DATA_DIR/analysis/summary.txt" ]; then
        echo ""
        log_info "Key Results:"
        tail -n 20 "$DATA_DIR/analysis/summary.txt"
    fi
}

# Run main
main "$@"
