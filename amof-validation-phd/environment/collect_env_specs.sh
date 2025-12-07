#!/bin/bash
# Environment Specification Collection Script
# Date: $(date)

OUTPUT_FILE="environment_specs_$(date +%Y%m%d_%H%M%S).txt"

echo "=====================================" > $OUTPUT_FILE
echo "HARDWARE SPECIFICATIONS" >> $OUTPUT_FILE
echo "=====================================" >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- CPU Information ---" >> $OUTPUT_FILE
lscpu >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- CPU Governor Status ---" >> $OUTPUT_FILE
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | head -1 >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Memory Information ---" >> $OUTPUT_FILE
free -h >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Disk Information ---" >> $OUTPUT_FILE
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT,FSTYPE >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Network Interfaces ---" >> $OUTPUT_FILE
ip addr show >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "=====================================" >> $OUTPUT_FILE
echo "SOFTWARE SPECIFICATIONS" >> $OUTPUT_FILE
echo "=====================================" >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Operating System ---" >> $OUTPUT_FILE
cat /etc/os-release >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Kernel Version ---" >> $OUTPUT_FILE
uname -r >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Python Version ---" >> $OUTPUT_FILE
python3 --version >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Python Packages ---" >> $OUTPUT_FILE
pip list >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- MicroK8s Version ---" >> $OUTPUT_FILE
microk8s version >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- MicroK8s Status ---" >> $OUTPUT_FILE
microk8s status >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- kubectl Version ---" >> $OUTPUT_FILE
microk8s kubectl version --short >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "--- Docker/Containerd Version ---" >> $OUTPUT_FILE
microk8s ctr version >> $OUTPUT_FILE
echo "" >> $OUTPUT_FILE

echo "Environment specifications saved to: $OUTPUT_FILE"
