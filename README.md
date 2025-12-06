# Honey the Pooh: Cloud-Native Honeypot System

**Honey the Pooh** is a high-interaction **honeypot** designed to mimic vulnerable corporate infrastructure. It captures, aggregates, and analyzes attack traffic across multiple vectors (**SSH, RDP, HTTP/S, MySQL**) to study threat actor behavior while maintaining strict cost and safety guardrails.

## Overview

The core problem this project addresses is the early detection of internet-wide scanning by adversaries — often the first stage of a multi-stage cyber attack. **Honey the Pooh** automates the collection of this intelligence by deploying scattered **honeypot nodes** that mimic a legitimate corporation ("VKJLD Systems").

### Key Features
* **Multi-Protocol Traps:** Simulates a full corporate stack by exposing **SSH** (Remote Access), **RDP** (Windows Remote Desktop), **MySQL** (Database), and **HTTP/S** (Web) endpoints on a single consolidated host.
* **Deceptive UI:** Uses a "Dark Mode" corporate portal and fake employee login screens to encourage credential stuffing attacks.
* **Canary Tokens:** Provides passive redirect tokens for customers to place in their internal networks; any access triggers an alert via our API Gateway + Lambda pipeline.
* **Operability Guardrails:** Features automated budget alerts ($55.00/mo cap) and a "Kill Switch" mechanism that can instantly terminate the honeypot infrastructure if costs or ethical boundaries are breached.

The platform relies on a serverless data pipeline (VPC Flow Logs → CloudWatch → Lambda → DynamoDB) to ingest attack data in near real-time, allowing us to generate IP watchlists and trend analysis reports for security teams and researchers.

## Project Structure

```
.
├── README.md                           # This file
├── docs
│   ├── ai_collaboration_log.md         # Record of AI tools used during development
│   ├── cost-operability
│   │   ├── cost-model.md               # Detailed AWS pricing breakdown (Idle vs. Surge)
│   │   └── kill_switches.md            # Documentation for Emergency Stop protocols
│   └── reliability-scaling
│       ├── chaos_load_test_notes.md    # Results from stress testing the logging pipeline
│       ├── dr_runbook.md               # Disaster Recovery procedures
│       ├── idempotency_plan.md         # Strategy for consistent deployments
│       └── slo_alert_configuration.md  # Service Level Objective (SLO) alert definitions
├── scripts
│   ├── emergency_terminate.sh          # MASTER KILL SWITCH (Terminates all nodes instantly)
│   └── setup.sh                        # Automated setup script for MySQL
└── setup
    ├── http_server_setup
    │   ├── http_server_setup.md        # Guide for deploying the HTTP trap
    │   ├── index.html                  # Deceptive "VKJLD" Welcome Page
    │   ├── login.html                  # Fake Login Trap (Credential Harvester)
    │   └── register.html               # Fake Registration Trap
    ├── https_server_setup.md           # SSL/TLS configuration guide
    ├── lambda_code                     # Python scripts for serverless log processing
    │   ├── AggregateLogs.py            # Daily aggregation logic (Raw -> Aggregated)
    │   └── LogProcessor.py             # Real-time VPC Flow Log parser
    ├── logging_setup.md                # Full guide for EC2, VPC Flow Logs & DynamoDB
    ├── mysql_server_setup.md           # Database trap configuration
    └── ssh-rdp-setup.md                # Configuration for SSH & RDP traps
```

## Documentation Index

### System Design Artefacts
* **Architecture Diagram:** `(Placeholder)`
* **ADRs (Decision Records):** `(Placeholder)`
* **Trust Model:** `(Placeholder)`
* **API/Schema Docs:** `(Placeholder)`

### Clause → Control → Test & Ethics
* **Ethics Ledger:** `(Placeholder)`
* **Guardrails & Telemetry Matrix:** `(Placeholder)`
* **Red-Bar Tests:** `(Placeholder)`

### Reliability Evidence
* **Chaos & Load Test Notes:** [`docs/reliability-scaling/chaos_load_test_notes.md`](docs/reliability-scaling/chaos_load_test_notes.md)
* **Idempotency Plan:** [`docs/reliability-scaling/idempotency_plan.md`](docs/reliability-scaling/idempotency_plan.md)
* **SLO & Alert Configuration:** [`docs/reliability-scaling/slo_alert_configuration.md`](docs/reliability-scaling/slo_alert_configuration.md)
* **Disaster Recovery (DR) Runbook:** [`docs/reliability-scaling/dr_runbook.md`](docs/reliability-scaling/dr_runbook.md)

### Cost & Operability
* **Cost Model (Idle vs. Surge):** [`docs/cost-operability/cost-model.md`](docs/cost-operability/cost-model.md)
* **Kill Switches & Back-Pressure:** [`docs/cost-operability/kill_switches.md`](docs/cost-operability/kill_switches.md)
* **Incident Response Playbook:** `(Placeholder)`

### AI Collaboration
* **AI Collaboration Log:** [`docs/ai_collaboration_log.md`](docs/ai_collaboration_log.md)

## Setup

### Service Configuration
Follow the specific guides below to configure each service.

| Service | Configuration Guide | Description |
| :--- | :--- | :--- |
| **HTTP (Web)** | [`setup/http_server_setup/http_server_setup.md`](setup/http_server_setup/http_server_setup.md) | Deploys the "Dark Mode" corporate login portal. |
| **HTTPS (SSL)** | [`setup/https_server_setup.md`](setup/https_server_setup.md) | Configures SSL certificates for port 443. |
| **Logging Pipeline** | [`setup/logging_setup.md`](setup/logging_setup.md) | Sets up EC2, VPC Flow Logs, Lambda processors, and DynamoDB. |
| **MySQL (DB)** | [`setup/mysql_server_setup.md`](setup/mysql_server_setup.md) | Sets up the fake employee database and honeypot users. |
| **SSH & RDP** | [`setup/ssh-rdp-setup.md`](setup/ssh-rdp-setup.md) | Configures remote access traps and banners. |