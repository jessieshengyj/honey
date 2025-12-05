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

* **Domain:** `koalaquallacoalla.tech` (a random registered domain). If you are following this doc to setup your own instance, you need to have access to a different domain name. 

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

## 6. Making it more "appealing" as a honeypot

Instead of serving the default Apache page, we deployed a "Fake Corporate Page" (VKJLD Systems) as the honeypot.
We utilized a script to generate the page directly on the server:

**Source Code:**


**Installation Script:**
```bash
sudo nano /var/www/html/index.html
```
And replace the content with this fake corporate page.
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VKJLD Services</title>
    <style>
        body {
            margin: 0;
            font-family: Arial, Helvetica, sans-serif;
            background: #f6f7f9;
            color: #333;
        }
        header {
            background: white;
            border-bottom: 1px solid #ddd;
            padding: 15px 30px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        header h1 {
            margin: 0;
            font-size: 22px;
            font-weight: 600;
        }
        nav a {
            margin-left: 20px;
            text-decoration: none;
            color: #555;
            font-size: 15px;
        }
        .hero {
            padding: 80px 30px;
            text-align: center;
            background: linear-gradient(to bottom right, #dce9ff, #f6f7f9);
        }
        .hero h2 {
            font-size: 36px;
            margin-bottom: 10px;
        }
        .hero p {
            font-size: 18px;
            color: #555;
        }
        .content {
            padding: 40px 25px;
            max-width: 900px;
            margin: auto;
            line-height: 1.6;
        }
        footer {
            background: #f1f1f1;
            padding: 20px 25px;
            text-align: center;
            font-size: 14px;
            color: #777;
            border-top: 1px solid #dedede;
        }
    </style>
</head>
<body>
    <header>
        <h1>VKJLD Services</h1>
        <nav>
            <a href="#">Home</a>
            <a href="#">Services</a>
            <a href="#">Contact</a>
        </nav>
    </header>

    <section class="hero">
        <h2>Reliable Solutions for Modern Businesses</h2>
        <p>Your trusted partner for IT integration, systems planning, and infrastructure support.</p>
    </section>

    <div class="content">
        <h3>About Us</h3>
        <p>
            VKJLD Services provides technology consulting and small business infrastructure support.
            From network configuration to cloud setup and monitoring, our team ensures that your digital
            operations run smoothly.
        </p>

        <h3>What We Offer</h3>
        <ul>
            <li>System configuration and maintenance</li>
            <li>Cloud hosting and migration support</li>
            <li>Small business IT consulting</li>
            <li>24/7 infrastructure monitoring</li>
        </ul>

        <p>
            For inquiries, feel free to reach out to our team at <strong>support@vkjld-services.com</strong>.
            We typically respond within one business day.
        </p>
    </div>

    <footer>
        © 2025 VKJLD Services — All rights reserved.
    </footer>
</body>
</html>

```
### **Note on Raw IP Access**

Accessing the server via IP (`https://35.90.1.124`) shows a *"Connection Not Private"* warning. This is expected:
SSL certificates are issued for the domain name, **not** the raw IP. A domain must point to the EC2 instance for HTTPS to be valid.

---
