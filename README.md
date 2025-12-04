# capstone-vkjld

## Directory Structure

```
.
├── README.md                       # This file
├── docs
│   ├── ai_collaboration_log.md     # Record of AI tools used during development
│   ├── chaos_load_test_notes.md    # Results from stress testing the logging pipeline
│   ├── cost-operability
│   │   ├── cost-model.md           # Detailed AWS pricing breakdown (Idle vs. Surge)
│   │   └── kill_switches.md        # Documentation for Emergency Stop protocols
│   ├── dr_runbook.md               # Disaster Recovery procedures
│   ├── idempotency_plan.md         # Strategy for consistent deployments
│   └── slo_alert_configuration.md  # Service Level Objective (SLO) alert definitions
├── scripts
│   ├── emergency_terminate.sh      # MASTER KILL SWITCH (Terminates all nodes instantly)
│   └── setup.sh                    # Initial environment provisioning script
└── setup
    ├── http_server_setup
    │   ├── http_server_setup.md    # Guide for deploying the HTTP trap
    │   ├── index.html              # Deceptive "VKJLD" Welcome Page
    │   ├── login.html              # Fake Login Trap (Credential Harvester)
    │   └── register.html           # Fake Registration Trap
    ├── https_server_setup.md       # SSL/TLS configuration guide
    └── mysql_server_setup.md       # Database trap configuration
```