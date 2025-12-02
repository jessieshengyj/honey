# Deployment Setup: HTTP Honeypot on AWS EC2

This document details the step-by-step procedure used to deploy a web-based honeypot on an AWS EC2 instance using Apache. Unlike the HTTPS deployment, this instance utilizes a raw IP address to specifically target IP-based scanners and automated bots.

---

## 1. Infrastructure Setup (AWS)

### **Launching the Instance**

* **AMI:** Ubuntu Server 24.04 LTS
* **Instance Type:** t3.micro
* **Public IP:** `44.243.103.238`

### **Security Group Configuration**

To ensure the server captures traffic while maintaining admin access, the following inbound rules were configured:

| Type  | Protocol | Port Range | Source    | Purpose                  |
| ----- | -------- | ---------- | --------- | ------------------------ |
| SSH   | TCP      | 22         | My IP     | Secure management access |
| HTTP  | TCP      | 80         | 0.0.0.0/0 | Open trap for scanners   |

**Note:** We are exclusively operating on Port 80 (HTTP). Since we are targeting raw IP scanners rather than domain-based traffic, SSL/HTTPS is not configured for this node.

---

## 2. Server Configuration

After establishing an SSH connection:

```bash
ssh -i "honeypot-key-oregon.pem" ubuntu@44.243.103.238
```

### Install Apache Web Server

```bash
# Update package repositories
sudo apt update -y

# Install Apache
sudo apt install apache2 -y

# Start and enable Apache
sudo systemctl start apache2
sudo systemctl enable apache2
````

## 3. Honeypot "Trap" Configuration

Instead of serving the default Apache page, we deployed a multi-page "Fake Corporate Portal" (VKJLD Systems) to capture credentials and user enumeration attempts.

### Deployment Commands

We utilized a script to generate the Welcome, Login, and Registration pages directly on the server:

**Source Code:**
The full source for the pages can be found here:
* [index.html](./index.html) - Welcome Page
* [login.html](./login.html) - Login Page (Captures Passwords)
* [register.html](./register.html) - Register Page (Captures Fake Identities)

**Installation Script:**
*(Note: Replace `... [HTML Content ...]` with the actual code from the files linked above)*

```bash
# 1. Deploy Welcome Page
sudo bash -c "cat > /var/www/html/index.html <<EOF
... [HTML Content for Welcome Page] ...
EOF"

# 2. Deploy Login Page (Captures Passwords)
sudo bash -c "cat > /var/www/html/login.html <<EOF
... [HTML Content for Login Page] ...
EOF"

# 3. Deploy Register Page (Captures Fake Identities)
sudo bash -c "cat > /var/www/html/register.html <<EOF
... [HTML Content for Register Page] ...
EOF"
```

## 4. Log Capture Strategy

Because this is a raw IP honeypot, we do not use Let's Encrypt (which requires a domain name). Instead, we focus on **access logs** which capture the specific input data from attackers.

### **Monitoring Command**
To view live attacks and credential harvesting:
```bash
tail -f /var/log/apache2/access.log
```

### Evidence Format
Successful captures appear in the logs as GET requests containing the input data:
* **Credentials:** `GET /login.html?user=admin&pass=12345`
* **Registration:** `GET /register.html?fullname=Bot&email=bot@test.com`

## 5. Final Verification

Testing the deployment:

* `http://44.243.103.238` → Loads the "VKJLD Systems" Welcome Page.
* `http://44.243.103.238/login.html` → Loads the fake login form.
* `http://44.243.103.238/register.html` → Loads the fake registration form.

### **Note on HTTPS/SSL**
Accessing `https://44.243.103.238` will result in a connection error or warning. This is intentional for this specific node. Since we are targeting IP-range scanners rather than domain-based traffic, we are operating on the raw IP address. SSL certificates cannot be issued for raw public IPs via standard free providers (like Let's Encrypt).