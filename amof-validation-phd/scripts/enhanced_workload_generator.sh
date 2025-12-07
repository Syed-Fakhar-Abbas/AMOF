#!/bin/bash

# Enhanced Workload Generator with Realistic Variability - FIXED VERSION 2
# Fixes bash arithmetic error with chaos probability

set -e

WORKLOAD_TYPE=$1
RUN_NUMBER=$2
EXPERIMENT_NAME=$3

if [ $# -ne 3 ]; then
    echo "Usage: $0 <W1|W2|W3> <run_number> <experiment_name>"
    echo "Example: $0 W1 1 EXP_STATIC_W1_RUN1"
    exit 1
fi

echo "=========================================="
echo "Enhanced Workload Generator v2.1 (Fixed)"
echo "=========================================="
echo "Type: $WORKLOAD_TYPE"
echo "Run: $RUN_NUMBER" 
echo "Experiment: $EXPERIMENT_NAME"
echo "=========================================="

# Use your configured URL
FRONTEND_URL="http://boutique.local"

# Define base parameters
case $WORKLOAD_TYPE in
    W1)
        BASE_DURATION="10m"
        BASE_CONCURRENT=100
        BASE_QPS=83  # ~5000 req/min
        ;;
    W2)
        BASE_DURATION="5m"
        BASE_CONCURRENT=200
        BASE_QPS=166  # ~10000 req/min
        ;;
    W3)
        BASE_DURATION="5m"
        BASE_CONCURRENT=300
        BASE_QPS=500  # ~30000 req/min
        ;;
    *)
        echo "Invalid workload type. Use W1, W2, or W3"
        exit 1
        ;;
esac

# Add realistic variability based on run number
SEED=$((RUN_NUMBER * 1337))
RANDOM=$SEED

# Variable concurrent users (±20% variation)
VARIANCE=$((RANDOM % 40 - 20))  # -20% to +20%
CONCURRENT=$((BASE_CONCURRENT + (BASE_CONCURRENT * VARIANCE / 100)))

# Variable QPS (±15% variation)
QPS_VARIANCE=$((RANDOM % 30 - 15))  # -15% to +15%
QPS=$((BASE_QPS + (BASE_QPS * QPS_VARIANCE / 100)))

echo ""
echo "Target URL: $FRONTEND_URL"
echo "Adjusted Parameters (with variability):"
echo "  Concurrent Users: $CONCURRENT (base: $BASE_CONCURRENT)"
echo "  QPS: $QPS (base: $BASE_QPS)"
echo "  Duration: $BASE_DURATION"
echo ""

# Create chaos events function (FIXED - using integer arithmetic)
inject_chaos() {
    local duration_seconds=$1
    local chaos_probability=10  # 10% chance (using integer instead of 0.1)
    
    # Schedule random service disruptions
    for i in {1..3}; do
        sleep_time=$((RANDOM % duration_seconds))
        (
            sleep $sleep_time
            # Use integer comparison (10 out of 100 = 10%)
            if [ $((RANDOM % 100)) -lt $chaos_probability ]; then
                echo "[CHAOS] Injecting network latency at $sleep_time seconds"
                # Add 100ms latency to a random service in gob-apps namespace
                SERVICE=$(microk8s kubectl get pods -n gob-apps -o name 2>/dev/null | shuf -n 1)
                if [ ! -z "$SERVICE" ]; then
                    microk8s kubectl exec -n gob-apps $SERVICE -- tc qdisc add dev eth0 root netem delay 100ms 2>/dev/null || true
                    sleep 30
                    microk8s kubectl exec -n gob-apps $SERVICE -- tc qdisc del dev eth0 root netem 2>/dev/null || true
                fi
            fi
        ) &
    done
}

# Start metrics collection marker
echo "[$(date +%Y-%m-%d\ %H:%M:%S)] Starting workload generation"
echo "WORKLOAD_START:$(date +%s)" > /tmp/${EXPERIMENT_NAME}_markers.txt

# Inject chaos for W2 and W3
if [[ "$WORKLOAD_TYPE" == "W2" ]] || [[ "$WORKLOAD_TYPE" == "W3" ]]; then
    duration_seconds=$(($(echo $BASE_DURATION | sed 's/m//') * 60))
    inject_chaos $duration_seconds &
    CHAOS_PID=$!
fi

# Run hey with variable load pattern
echo "Starting hey load generator..."

# Create a more realistic load pattern with ramp-up
if [[ "$WORKLOAD_TYPE" == "W1" ]]; then
    # Normal load - steady state with small variations
    ~/amof-validation-phd/scripts/hey \
        -z $BASE_DURATION \
        -c $CONCURRENT \
        -q $QPS \
        -H "User-Agent: Workload-$WORKLOAD_TYPE-Run-$RUN_NUMBER" \
        $FRONTEND_URL
else
    # Stress/Extreme - gradual ramp-up
    RAMP_TIME="30s"
    MAIN_TIME="4m"
    
    # Ramp up phase (25% -> 100% load)
    echo "Ramp-up phase..."
    ~/amof-validation-phd/scripts/hey \
        -z $RAMP_TIME \
        -c $((CONCURRENT / 4)) \
        -q $((QPS / 4)) \
        -H "User-Agent: Workload-$WORKLOAD_TYPE-Ramp" \
        $FRONTEND_URL &
    
    sleep 30
    
    # Main load phase
    echo "Main load phase..."
    ~/amof-validation-phd/scripts/hey \
        -z $MAIN_TIME \
        -c $CONCURRENT \
        -q $QPS \
        -H "User-Agent: Workload-$WORKLOAD_TYPE-Main" \
        $FRONTEND_URL
fi

# End metrics collection marker
echo "WORKLOAD_END:$(date +%s)" >> /tmp/${EXPERIMENT_NAME}_markers.txt
echo "[$(date +%Y-%m-%d\ %H:%M:%S)] Workload generation completed"

# Clean up chaos if running
if [ ! -z "$CHAOS_PID" ]; then
    kill $CHAOS_PID 2>/dev/null || true
    wait $CHAOS_PID 2>/dev/null || true
fi

echo ""
echo "=========================================="
echo "Workload $WORKLOAD_TYPE Run $RUN_NUMBER Completed"
echo "Markers saved to: /tmp/${EXPERIMENT_NAME}_markers.txt"
echo "=========================================="
