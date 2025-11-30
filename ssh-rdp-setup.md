# Setting Up SSH/RDP server

## Infrastructure

AMI: Ubuntu Server 24.04

Instance Type: t3.micro

Public IP: 35.162.156.171

Security Group Configuration


1. Update the EC2 instance

`sudo apt update && sudo apt upgrade -y`

2. Install XFCE Desktop Environment

`sudo apt install xfce4 xfce4-goodies -y`

3. Install XRDP server

`sudo apt install xrdp -y`

4. Enable and start XRDP

`sudo systemctl enable xrdp`

`sudo systemctl start xrdp`

5. Check status of XRDP

`systemctl status xrdp`

You should get back a message containing "active (running)"


6. Configure XRDP to use XFCE
   
`echo xfce4-session > ~/.xsession`

7. Fix permissions
   
`sudo adduser xrdp ssl-cert`
`sudo systemctl restart xrdp`

8. Connect from your (Windows) computer

Press Win + R and type `mstsc` (this opens Remote Desktop Connection)

9. Enter the IP address of the EC2 instance (35.162.156.171)


    
10. Set up a password for the login

`sudo passwd ubuntu`

When prompted, enter a password of your choice.
    





















