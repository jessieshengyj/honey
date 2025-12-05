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
│   └── setup.sh                        # Initial environment provisioning script
└── setup
    ├── http_server_setup
    │   ├── http_server_setup.md        # Guide for deploying the HTTP trap
    │   ├── index.html                  # Deceptive "VKJLD" Welcome Page
    │   ├── login.html                  # Fake Login Trap (Credential Harvester)
    │   └── register.html               # Fake Registration Trap
    ├── https_server_setup.md           # SSL/TLS configuration guide
    └── mysql_server_setup.md           # Database trap configuration
```