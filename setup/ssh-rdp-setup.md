# Setting Up SSH/RDP server

## Setting Up the EC2 instance

### The following configurations are used for the EC2 instance in this guide:

#### AMI: Ubuntu Server 24.04

#### Instance Type: t3.micro

#### Security Group Configuration

| Type  | Protocol | Port Range | Source    |
| ----- | -------- | ---------- | --------- |
| SSH   | TCP      | 22         | 0.0.0.0/0 | 
| RDP   | TCP      | 3389       | 0.0.0.0/0 |

## Steps to Connect via SSH/RDP

SSH into the EC2 instance. From your local machine (replace <YOUR.EC2.PUBLIC.IP> with the public IP of your EC2 instance):

```
ssh -i my-key.pem ubuntu@<YOUR.PUBLIC.IP>
```

**You've now connected to the EC2 instance via SSH. If you can do so, a malicious actor can try to do so as well.**

**If you would like to connect via RDP, continue with the steps below; otherwise you can stop here.**

In the terminal you were using, it should now say something like `ubuntu@ip-xxx-xxx-xxx-xxx`. Continue using this terminal for the next few steps.

Update the EC2 instance:

```
sudo apt update && sudo apt upgrade -y
```

Set up a password for the login. You will later use this password to login via RDP.

```
sudo passwd ubuntu
```

When prompted, enter a password of your choice.

Install XFCE Desktop Environment. Skip this step if you've already done it before on this EC2 instance.

```
sudo apt install xfce4 xfce4-goodies -y
```

Install XRDP server. Skip this step if you've already done it before on this EC2 instance.

```
sudo apt install xrdp -y
```

Enable and start XRDP:

```
sudo systemctl enable xrdp
```

```
sudo systemctl start xrdp
```

Check status of XRDP:

```
systemctl status xrdp
```

You should get back a long message containing "active (running)."


Configure XRDP to use XFCE:

```
echo xfce4-session > ~/.xsession
```

Fix permissions:

```   
sudo adduser xrdp ssl-cert
```

```
sudo systemctl restart xrdp
```

Connect from your (Windows) computer: Press Win + R and type `mstsc` (this opens Remote Desktop Connection)

In Remote Desktop Connection, enter the public IP address of the EC2 instance (35.162.156.171). If you get a message "Do you want to connect anyway?", select Yes.

When prompted for the username and password, use "ubuntu" as the username (unless you've changed it), and the password you created in step 2 as the password.

**You should now be connected to the EC2 instance via RDP. We've configured the RDP port to be exposed, so that malicious actors can try to log in to the honeypot.**


    





















