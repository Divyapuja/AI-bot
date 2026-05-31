run-exporter:
	go run ./cmd/exporter/main.go

run-agent:
	PROMETHEUS_URL=http://localhost:9090 python3 sentinel/agent.py

port-forward:
	kubectl port-forward svc/prometheus-operated 9090:9090 -n monitoring

demo: port-forward
	@echo "Prometheus: http://localhost:9090"
	@echo "Metrics:    http://localhost:8080/metrics"