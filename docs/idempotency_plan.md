# idempotency_plan.md

# Idempotency Plan

**System:** Distributed HTTPS Honeypot on AWS EC2
**Goal:** Ensure that repeated deployments, restarts, and log-export operations do not create duplicated logs, overwrite valid configurations, or break the honeypot’s behavior.

---

## 1. What Must Be Idempotent

The honeypot relies on predictable, repeatable behavior to ensure reliability of attacker IP collection. The following components must be idempotent:

### 1.1 Instance Bootstrapping

When an EC2 honeypot instance restarts, the user-data script should:

* Install Apache **only if not installed**
* Enable services **only if not already enabled**
* Register TLS renewal timers just once
* Start log exporter without duplicating processes

### 1.2 Log Export Pipeline

Log exporter must avoid:

* Uploading the same log file twice
* Deleting logs before confirming upload
* Creating duplicate instance directories in S3

### 1.3 TLS Renewal

Running Certbot repeatedly should not:

* Replace existing certificates unnecessarily
* Wipe configuration files for Apache virtual hosts

Certbot and Apache modules are inherently idempotent when invoked with the correct flags.

---

## 2. Idempotent Patterns Used

### Pattern A: File Existence Checks

Before performing installation or configuration, scripts use:

```
if [ ! -f /etc/apache2/sites-enabled/honeypot.conf ]; then
    # configure vhost
fi
```

This prevents duplicate vhost definitions or multiple Certbot rewrites.

### Pattern B: Systemd Unit Guarding

Log-export service uses:

```
ExecStartPre=/usr/bin/test -f /var/run/honeypot_exporter.lock || /usr/bin/touch /var/run/honeypot_exporter.lock
```

Ensures only one exporter runs at a time.

### Pattern C: S3 Sync Integrity

Log uploads use `aws s3 sync` rather than raw `cp`:

* Automatically skips unchanged files
* Eliminates risk of re-uploading identical logs

### Pattern D: Stateless Web Layer

The honeypot does not maintain user state or a database. Idempotency is significantly easier because each request results in a pure log append.

---

## 3. Idempotency Test Scenarios

| Scenario                         | Expected Idempotent Outcome                                                                  |
| -------------------------------- | -------------------------------------------------------------------------------------------- |
| Re-running user-data script      | No duplicated Apache installation; no new vhost files created; log exporter restarts cleanly |
| Certbot invoked twice            | Certificate remains unchanged unless expired; config stable                                  |
| EC2 reboot                       | Logs preserved; exporter resumes without duplicating uploads                                 |
| Running `aws s3 sync` repeatedly | Identical files skipped; no override of valid older logs                                     |

---

## 4. Evidence Sources

* Apache virtual host file timestamps (showing no duplicate creations)
* S3 bucket listings with no repeated filenames
* Journalctl logs showing single exporter process
* Certbot logs confirming no repeated issuance

---

## 5. Summary

Through installation guards, systemd protections, and sync-based log export, the honeypot achieves idempotent behavior across restarts and redeployments. This ensures log integrity and predictable recovery during chaos events, restarts, or scaling experiments.
