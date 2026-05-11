#!/bin/bash

# --- CONFIGURATION ---
echo "--- UpNext & Gateway Server Setup ---"
read -p "Enter your DuckDNS Domain : " DUCK_DOMAIN
read -p "Enter your DuckDNS Token: " DUCK_TOKEN
read -p "Enter a secure Gateway Password: " GATEWAY_PASS
DOMAIN_FULL="${DUCK_DOMAIN}.duckdns.org"

# 1. Update and Install System Dependencies
echo "🚀 Updating system and installing dependencies..."
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv npm nginx certbot python3-certbot-nginx git

# 2. Install PM2
echo "🚀 Installing PM2..."
sudo npm install pm2 -g

# 3. Setup Directories
echo "🚀 Setting up directories..."
# Assumes you run this from inside the Gateway folder on the server
CWD=$(pwd)
UPNEXT_DIR=$(dirname "$CWD")/UpNext

# 4. Install Python Requirements
echo "🚀 Installing Python dependencies..."
pip3 install -r requirements.txt --break-system-packages

if [ -d "$UPNEXT_DIR" ]; then
    echo "🚀 Installing UpNext dependencies..."
    cd "$UPNEXT_DIR"
    pip3 install -r requirements-server.txt --break-system-packages
    cd "$CWD"
fi

# 5. Create .env file
echo "🚀 Creating .env configuration..."
cat <<EOF > .env
# Service Locations
UPNEXT_DIR=$UPNEXT_DIR

# Gateway Configuration
GATEWAY_HOST=127.0.0.1
GATEWAY_PORT=8080
GATEWAY_CONFIG=config.json
GATEWAY_PASSWORD=$GATEWAY_PASS
SECRET_KEY=$(python3 -c 'import os; print(os.urandom(24).hex())')

# DuckDNS Configuration
DUCKDNS_DOMAIN=$DUCK_DOMAIN
DUCKDNS_TOKEN=$DUCK_TOKEN
DUCKDNS_ENABLED=true
EOF

# 6. Configure Nginx
echo "🚀 Configuring Nginx Proxy..."
NGINX_CONF="/etc/nginx/sites-available/default"
sudo bash -c "cat <<EOF > $NGINX_CONF
server {
    listen 80;
    server_name $DOMAIN_FULL;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_redirect off;
    }
}
EOF"

sudo nginx -t && sudo systemctl restart nginx

# 7. Setup SSL with Certbot
echo "🚀 Requesting SSL Certificate..."
sudo certbot --nginx -d $DOMAIN_FULL --non-interactive --agree-tos -m "admin@$DOMAIN_FULL"

# 8. Launch with PM2
echo "🚀 Launching Application..."
pm2 start manager.py --name "gateway-portal"
pm2 save

# Attempt to run the PM2 startup command automatically
STARTUP_CMD=$(pm2 startup | grep "sudo env")
if [ ! -z "$STARTUP_CMD" ]; then
    eval "$STARTUP_CMD"
fi

echo "--- SETUP COMPLETE ---"
echo "Your portal is live at: https://$DOMAIN_FULL"
