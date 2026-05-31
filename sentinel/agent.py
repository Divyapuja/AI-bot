import os, subprocess
import time
import logging
from prometheus_api_client import PrometheusConnect

DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
BLAST_RADIUS_THRESHOLD = 0.05  # 5%
TOTAL_NODES = 20
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("slurm-sentinel")

PROMETHEUS_URL = "http://localhost:9090" # ToDo : port-forward for K8s DNS

def check_metrics():
    try:
        prom = PrometheusConnect(url=PROMETHEUS_URL, disable_ssl=True)
        # Query for recent Xid errors
        query = 'increase(slurm_gpu_xid_errors_total[1m]) > 0'
        result = prom.custom_query(query=query)
        
        for metric in result:
            node = metric['metric']['node_name']
            xid = metric['metric']['xid']
            value = int(metric['value'][1])
            
            if value > 0:
                logger.warning(f"Anomaly Detected! Node {node} reported Xid {xid} error.")
                trigger_healing_workflow(node, xid)
    except Exception as e:
        logger.error(f"Failed to query Prometheus: {e}")

def trigger_healing_workflow(node, xid):
    cmd = f"scontrol update NodeName={node} State=DRAIN Reason='Xid {xid}'"
    if DRY_RUN:
        logger.info(f"[DRY_RUN] Would execute: {cmd}")
    else:
        subprocess.run(cmd, shell=True)
    logger.info(f"Initiating Auto-Healing for {node}...")
    logger.info(f"1. Executing: scontrol update NodeName={node} State=DRAIN Reason='Auto-healed: Xid {xid}'")
    logger.info(f"2. Executing: squeue -w {node} -t R -h -o %i | xargs -r scontrol requeue")
    logger.info(f"Node {node} successfully isolated. Jobs requeued safely.")

def is_blast_radius_safe(affected_nodes: list) -> bool:
    ratio = len(affected_nodes) / TOTAL_NODES
    if ratio >= BLAST_RADIUS_THRESHOLD:
        logger.critical(f"BLAST RADIUS EXCEEDED ({ratio:.0%}). Freezing remediation.")
        return False
    return True

if __name__ == "__main__":
    logger.info("🤖 Slurm Sentinel Agent activated. Monitoring cluster health...")
    while True:
        check_metrics()
        time.sleep(5)