# Deployment Setup: HTTPS Honeypot on AWS EC2

This document details the step-by-step procedure used to deploy a secure web server (honeypot) on an AWS EC2 instance using Apache and Let's Encrypt.

---

## 1. Infrastructure Setup (AWS)

### **Launching the Instance**

* **AMI:** Ubuntu Server 22.04 LTS
* **Instance Type:** t2.micro (Free tier eligible)
* **Public IP:** 35.90.1.124

### **Security Group Configuration**

To ensure the server is accessible for both management and web traffic, the following inbound rules were configured:

| Type  | Protocol | Port Range | Source    | Purpose                  |
| ----- | -------- | ---------- | --------- | ------------------------ |
| SSH   | TCP      | 22         | My IP     | Secure management access |
| HTTP  | TCP      | 80         | 0.0.0.0/0 | Initial web traffic      |
| HTTPS | TCP      | 443        | 0.0.0.0/0 | Secure web traffic       |

**Note:** Opening Port 80 is critical for Let's Encrypt validation, even if the final site is meant to be HTTPS-only.

---

## 2. DNS Configuration

* **Domain:** `koalaquallacoalla.tech` (a random registered domain)

Two A Records were added to point the domain to the EC2 instance's public IP address.

| Type | Host | Value       | TTL  |
| ---- | ---- | ----------- | ---- |
| A    | @    | 35.90.1.124 | 3600 |
| A    | www  | 35.90.1.124 | 3600 |

**Verification:** Used `nslookup` locally to confirm propagation before proceeding.

---

## 3. Server Configuration

After establishing an SSH connection:

```
ssh -i "key.pem" ubuntu@35.90.1.124
```

### Install Apache Web Server

```
# Update package repositories
sudo apt update -y

# Install Apache
sudo apt install apache2 -y

# Start and enable Apache
sudo systemctl start apache2
sudo systemctl enable apache2
```

### Install Certbot (SSL Tool)

Certbot fetches and deploys free SSL certificates from Let's Encrypt.

```
sudo apt install certbot python3-certbot-apache -y
```

---

## 4. HTTPS & SSL Certificate Configuration

The SSL certificate was generated and installed using:

```
sudo certbot --apache
```

### Configuration Choices

* **Domains:** `koalaquallacoalla.tech` and `www.koalaquallacoalla.tech`
* **Virtual Host:** Selected default SSL config
* **Redirect:** Chose *Option 2 (Redirect)* so HTTP automatically forwards to HTTPS

### Auto-Renewal Verification

Let's Encrypt certificates last 90 days. To verify auto-renewal:

```
sudo certbot renew --dry-run
```

---

## 5. Final Verification

Testing the deployment:

* `http://koalaquallacoalla.tech` → Automatically redirected to HTTPS
* `https://koalaquallacoalla.tech` → Secure, valid certificate
* `https://www.koalaquallacoalla.tech` → Secure, valid certificate

### **Note on Raw IP Access**

Accessing the server via IP (`https://35.90.1.124`) shows a *"Connection Not Private"* warning. This is expected:
SSL certificates are issued for the domain name, **not** the raw IP. A domain must point to the EC2 instance for HTTPS to be valid.

---
