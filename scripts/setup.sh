#!/bin/bash
# setup.sh - MySQL setup for Ubuntu 24.04 on EC2

# -------------------------
# 1. Update system
# -------------------------
sudo apt update -y
sudo apt upgrade -y

# -------------------------
# 2. Install MySQL server
# -------------------------
sudo apt install -y mysql-server

# -------------------------
# 3. Stop MySQL to fix root access
# -------------------------
sudo systemctl stop mysql

# Start MySQL in safe mode to reset root password
sudo mkdir -p /var/run/mysqld
sudo chown mysql:mysql /var/run/mysqld
sudo mysqld_safe --skip-grant-tables --skip-networking &
sleep 5  # wait a few seconds for MySQL to start

# -------------------------
# 4. Reset root password and switch to mysql_native_password, create remote admin user
# -------------------------
sudo mysql <<EOF
FLUSH PRIVILEGES;
ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY 'PASSWORD';
FLUSH PRIVILEGES;
CREATE USER 'admin'@'%' IDENTIFIED WITH mysql_native_password BY 'ADMIN_PASSWORD';
GRANT ALL PRIVILEGES ON *.* TO 'admin'@'%' WITH GRANT OPTION;
FLUSH PRIVILEGES;
EOF

# Kill safe mode and start MySQL normally
sudo pkill mysqld
sudo systemctl start mysql
sudo systemctl enable mysql

# -------------------------
# 5. Configure MySQL to listen on all interfaces
# -------------------------
sudo sed -i "s/^bind-address\s*=.*$/bind-address = 0.0.0.0/" /etc/mysql/mysql.conf.d/mysqld.cnf

# -------------------------
# 6. Restart MySQL to apply config
# -------------------------
sudo systemctl restart mysql

echo "✅ MySQL setup complete!"
