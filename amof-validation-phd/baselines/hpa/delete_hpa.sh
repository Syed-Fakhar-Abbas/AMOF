#!/bin/bash
echo "Deleting HPA configurations..."
microk8s kubectl delete hpa --all -n gob-apps
echo "HPA configurations removed!"
