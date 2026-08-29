import time
import sys
import logging
from kubernetes import client, config, watch

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

GROUP = "scaleahead.io"
VERSION = "v1alpha1"
PLURAL = "smartscalers"

def load_k8s_config():
    try:
        config.load_incluster_config()
        logging.info("Loaded in-cluster Kubernetes configuration.")
    except Exception:
        try:
            config.load_kube_config()
            logging.info("Loaded local kubeconfig context.")
        except Exception as e:
            logging.error(f"Failed to load Kubernetes configuration: {e}")
            sys.exit(1)

def reconcile_smartscaler(custom_api, apps_api, item):
    meta = item.get("metadata", {})
    name = meta.get("name")
    namespace = meta.get("namespace", "default")
    spec = item.get("spec", {})

    target_ref = spec.get("scaleTargetRef", {})
    target_kind = target_ref.get("kind")
    target_name = target_ref.get("name")
    min_replicas = spec.get("minReplicas", 2)
    max_replicas = spec.get("maxReplicas", 20)
    strategy = spec.get("strategy", "MLPredictive")

    logging.info(f"Reconciling SmartScaler '{name}' in namespace '{namespace}' for target {target_kind}/{target_name} [Strategy: {strategy}]")

    if target_kind == "Deployment":
        try:
            deployment = apps_api.read_namespaced_deployment(name=target_name, namespace=namespace)
            current_replicas = deployment.spec.replicas

            # In production, query Prometheus API or engine metrics to compute optimal scale
            # For demonstration, compute desired replicas based on policy
            desired_replicas = max(min_replicas, min(max_replicas, current_replicas))

            if desired_replicas != current_replicas:
                logging.info(f"Scaling Deployment '{target_name}' from {current_replicas} to {desired_replicas} replicas.")
                deployment.spec.replicas = desired_replicas
                apps_api.patch_namespaced_deployment(name=target_name, namespace=namespace, body=deployment)
            else:
                logging.info(f"Deployment '{target_name}' replica count is already optimal ({current_replicas}).")

        except client.exceptions.ApiException as e:
            logging.error(f"API Exception while reconciling Deployment {target_name}: {e}")

def main():
    load_k8s_config()
    custom_api = client.CustomObjectsApi()
    apps_api = client.AppsV1Api()

    logging.info(f"ScaleAhead Kubernetes Controller starting up... Watching {GROUP}/{VERSION} {PLURAL}")
    w = watch.Watch()

    while True:
        try:
            for event in w.stream(custom_api.list_cluster_custom_object, GROUP, VERSION, PLURAL):
                event_type = event["type"]
                item = event["object"]
                name = item["metadata"]["name"]

                logging.info(f"Event received: {event_type} on SmartScaler '{name}'")
                if event_type in ["ADDED", "MODIFIED"]:
                    reconcile_smartscaler(custom_api, apps_api, item)

        except Exception as e:
            logging.warning(f"Watch connection interrupted: {e}. Retrying in 5 seconds...")
            time.sleep(5)

if __name__ == "__main__":
    main()
