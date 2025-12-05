# dr_runbook.md

# Disaster Recovery Runbook

**System:** Distributed HTTPS Honeypot Network on AWS EC2
**Purpose:** Provide clear, repeatable steps to restore honeypot functionality and log collection after an outage, misconfiguration, or node failure.

---

## 1. DR Scope

This runbook covers recovery from:

* EC2 instance failure or termination
* Log export failure (S3 or SCP pipeline interruption)
* Broken TLS certificates
* Security group or network misconfig impacting honeypot visibility

**Non-Goals:** Honeypot DR does not involve preserving stateful application data. The only persistent artifacts are logs.

---

## 2. Recovery Objectives

| Category                           | Target                                                 |
| ---------------------------------- | ------------------------------------------------------ |
| **RTO (Recovery Time Objective)**  | 30 minutes to restore a functioning honeypot           |
| **RPO (Recovery Point Objective)** | ≤ 5 minutes of unsent logs (local logs buffer on disk) |

---

## 3. Runbook Triggers

Perform DR procedures when:

* Synthetic health check detects >5 consecutive HTTPS failures
* S3 bucket shows no new log uploads for ≥ 10 minutes
* PagerDuty alert indicates unreachable instance or stale logs

---

## 4. DR Procedure

### Step 1: Verify Instance Status

1. Check EC2 console → Instance state
2. If **stopped/terminated**:

   * Relaunch via saved AMI named `honeypot-base-ami`
   * Attach IAM role `honeypot-log-writer`
   * Confirm user-data script contains log-shipper boot commands

### Step 2: Validate Network Access

1. Confirm security groups allow:

   * HTTPS inbound from all IPv4 (0.0.0.0/0)
   * SSH inbound from admin IP block
2. Check routing table for attached subnet
3. Use SSM Session Manager if SSH unreachable

### Step 3: Restore TLS Functionality

1. Inspect `/var/log/letsencrypt/letsencrypt.log`
2. If renewal failed due to blocked Port 80:

   * Temporarily re-enable port 80 in SG
   * Run: `sudo certbot renew --force-renewal`
3. Reload Apache: `sudo systemctl reload apache2`

### Step 4: Recover Log Pipeline

1. Check local log directory: `/var/log/apache2/`
2. Restart log shipper: `sudo systemctl restart honeypot-log-exporter`
3. Verify S3 receives logs (`aws s3 ls s3://honeypot-logs/<instance-id>/`)
4. If sync backlog > 500 entries:

   * Manually push via: `aws s3 sync /var/log/apache2/ s3://honeypot-logs/<instance-id>/`

### Step 5: Revalidate Functionality

* Run synthetic probe from another EC2: `curl -I https://<honeypot-domain>`
* Confirm new entries in `access.log`
* Check S3 for newly uploaded logs

---

## 5. Communication Template

"A honeypot node became unreachable at **[TIME]**. DR procedure initiated. Expected restoration within **30 minutes**. IP-capture logs remain buffered locally; no data integrity risk."

---

## 6. Postmortem Steps (Within 24 Hours)

* Document root cause and affected time range
* Upload findings to `docs/incidents/<date>-dr-report.md`
* Update AMIs or user-data if misconfig caused outage
* Add synthetic checks if the issue was not detected automatically

---

## 7. Evidence

* EC2 status screenshots
* S3 log arrival timestamps
* Certbot renewal logs
* Access log excerpts before and after recovery

This DR runbook ensures that honeypot IP-capture operations can be restored quickly without compromising log integrity.
