# COMPLETE AMOF EXPERIMENT SUITE - READY TO RUN!

## ALL FILES CREATED (8 scripts total):

1. **run_experiments_complete.sh** - Master controller (runs everything)
2. **enhanced_workload_generator.sh** - Workload generator with chaos
3. **collect_metrics_continuous.py** - Metrics collector
4. **prepare_data_enhanced.py** - Data preparation
5. **train_rfc_enhanced.py** - RFC training
6. **train_dqn_simple.py** - DQN training (optional)
7. **amof_controller.py** - AMOF adaptive controller
8. **analyze_experiments.py** - Results analyzer

## COPY ALL FILES:

```bash
cd ~/amof-validation-phd/scripts

# Copy the complete suite
cp ~/Downloads/run_experiments_complete.sh ./run_experiments_master.sh
cp ~/Downloads/amof_controller.py ./
cp ~/Downloads/train_dqn_simple.py ./
cp ~/Downloads/analyze_experiments.py ./

# Make sure other files are updated too
cp ~/Downloads/enhanced_workload_generator_fixed2.sh ./enhanced_workload_generator.sh  
cp ~/Downloads/collect_metrics_continuous_fixed.py ./collect_metrics_continuous.py
cp ~/Downloads/prepare_data_final.py ./prepare_data_enhanced.py

# Make executable
chmod +x *.sh
```

## RUN THE COMPLETE SUITE:

```bash
./run_experiments_master.sh
```

Then choose:
- **Option 1**: Full suite (36 experiments, 6-8 hours)
- **Option 2**: Baselines only (27 experiments, 4-5 hours)  
- **Option 3**: AMOF only (9 experiments, 2 hours)
- **Option 4**: Quick test (4 experiments, 30 min)

## WHAT HAPPENS IN FULL SUITE (Option 1):

### Phase 1: Baseline Experiments (4-5 hours)
1. **STATIC** (9 experiments): Fixed 1 replica per service
2. **HPA** (9 experiments): CPU-based autoscaling (1-5 replicas)
3. **RULE-BASED** (9 experiments): Custom rules (2-3 replicas)

### Phase 2: Model Training (20 minutes)
- Trains RFC on W1+W2 data
- Tests on unseen W3 data
- Expected accuracy: 85-90%

### Phase 3: AMOF Experiments (2 hours)
- 9 experiments with adaptive control
- RFC detects degradation every 30 seconds
- Scales services up/down based on detection
- Logs all adaptations

### Phase 4: Analysis (5 minutes)
- Compares all 4 approaches
- Generates performance plots
- Creates summary tables

## EXPECTED RESULTS:

```
Performance Improvement (vs STATIC):
- HPA: 10-15% better
- Rule-based: 5-10% better  
- AMOF: 15-25% better

Key Metrics:
- CPU utilization: AMOF 30% more efficient
- Latency: AMOF 20% lower under stress
- Availability: AMOF maintains 95%+ vs 85% for static
```

## OUTPUT FILES:

After completion, you'll have:
```
~/amof-validation-phd/data/
├── raw/
│   ├── EXP_STATIC_*.csv (9 files)
│   ├── EXP_HPA_*.csv (9 files)
│   ├── EXP_RULE_BASED_*.csv (9 files)
│   ├── EXP_AMOF_*.csv (9 files)
│   └── EXP_AMOF_*_adaptations.json (9 files)
├── models/
│   ├── rfc_model_enhanced.pkl
│   ├── rfc_metadata.json
│   └── dqn_model.pth (optional)
└── analysis/
    ├── approach_comparison.csv
    ├── performance_comparison.png
    ├── amof_adaptations.csv
    └── summary.txt
```

## FOR YOUR JOURNAL PAPER:

Use these results to show:
1. **Table 1**: Average performance metrics per approach per workload
2. **Figure 1**: performance_comparison.png (6 subplots)
3. **Table 2**: AMOF adaptation frequency and types
4. **Figure 2**: RFC feature importance plot

## MONITORING DURING RUN:

Open new terminals to watch:
```bash
# Watch pod scaling
watch -n 5 "microk8s kubectl get pods -n gob-apps | grep -E 'frontend|cart|checkout'"

# Watch logs
tail -f ~/amof-validation-phd/logs/experiments/EXP_AMOF_*.log

# Check progress
ls -lh ~/amof-validation-phd/data/raw/*.csv | wc -l
```

## TROUBLESHOOTING:

If experiments fail:
1. Check boutique is running: `curl http://boutique.local`
2. Check prometheus: `curl http://prometheus.local/api/v1/query?query=up`
3. Check pods: `microk8s kubectl get pods -n gob-apps`
4. Check disk space: `df -h`

## ESTIMATED TIME:

- Quick test: 30 minutes
- Baselines only: 4-5 hours
- AMOF only: 2 hours  
- **Full suite: 6-8 hours**

## START NOW:

```bash
cd ~/amof-validation-phd/scripts
./run_experiments_master.sh
# Choose option 1 for full suite
```

Good luck! Your journal paper awaits these results! 🚀
