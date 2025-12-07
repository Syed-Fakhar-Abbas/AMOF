#!/bin/bash
echo "Applying HPA configurations..."
microk8s kubectl apply -f ~/amof-validation-phd/baselines/hpa/frontend-hpa.yaml
microk8s kubectl apply -f ~/amof-validation-phd/baselines/hpa/cartservice-hpa.yaml
microk8s kubectl apply -f ~/amof-validation-phd/baselines/hpa/checkoutservice-hpa.yaml
echo "HPA configurations applied!"
echo ""
echo "Waiting 30 seconds for HPA to initialize..."
sleep 30
echo ""
echo "Current HPA status:"
microk8s kubectl get hpa -n gob-apps
