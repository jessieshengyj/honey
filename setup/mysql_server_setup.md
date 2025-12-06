# MySQL setup on EC2

## Instructions for MySQL Setup (Post Set-up of EC2)
1. Open the Command Prompt
2. SSH into EC2 `ssh -i C:\path\to\mysql-key.pem ubuntu@<EC2_PUBLIC_IP>`. If it asks "Are you sure you want to continue connecting?", enter "Yes".
3. Run `nano setup.sh`
4. Paste in the template code found [setup.sh](../scripts/setup.sh).
5. Ctrl+O to save
6. When it shows: `File Name to Write: setup.sh`, press Enter
7. Exit using Ctrl+X
8. Run `chmod +x setup.sh`
9. Run the script `./setup.sh`
10. Open PowerShell
11. Run `mysql -h <EC2-PUBLIC-IP> -u admin -p`. Ensure that MySQL Shell is installed on your computer. Otherwise, you can find it [here](https://dev.mysql.com/downloads/shell/).
12. You have entered MySQL.

## Instructions for running MySQL service

Run 
```
sudo systemctl enable mysql
sudo systemctl start mysql
```

1. Start service<br>
`sudo systemctl start mysql`
2. Stop service<br>
`sudo systemctl stop mysql`
3. Restart service<br>
`sudo systemctl restart mysql`
4. Enable MySQL<br>
`sudo systemctl enable mysql`
5. Disable MySQL<br>
`sudo systemctl disable mysql`
6. Check status
`sudo systemctl status mysql`
