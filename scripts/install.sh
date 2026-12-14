#!/bin/bash
set -e
REGION=eu-west-1

# 1. Arreter l'ancienne appli du TP2 (elle utilisait aussi le port 5000)
systemctl stop gestion-web 2>/dev/null || true
systemctl disable gestion-web 2>/dev/null || true

# 2. Dependances Python
cd /opt/helpdesk
python3 -m venv venv
/opt/helpdesk/venv/bin/pip install -r requirements.txt

# 3. Secrets : lus dans SSM Parameter Store, jamais stockes dans le code
DB_URL=$(aws ssm get-parameter --region $REGION --name /helpdesk/DATABASE_URL \
         --with-decryption --query Parameter.Value --output text)
SECRET=$(aws ssm get-parameter --region $REGION --name /helpdesk/SECRET_KEY \
         --with-decryption --query Parameter.Value --output text)
umask 077
cat > /etc/helpdesk.env <<ENVEOF
DATABASE_URL=$DB_URL
SECRET_KEY=$SECRET
ENVEOF
chmod 600 /etc/helpdesk.env
chown -R ec2-user:ec2-user /opt/helpdesk

# 4. Service systemd helpdesk
cat > /etc/systemd/system/helpdesk.service <<'SVCEOF'
[Unit]
Description=Application HelpDesk
After=network.target
[Service]
User=ec2-user
Group=ec2-user
WorkingDirectory=/opt/helpdesk
EnvironmentFile=/etc/helpdesk.env
ExecStart=/opt/helpdesk/venv/bin/gunicorn --workers 2 --bind 127.0.0.1:5000 wsgi:app
Restart=always
[Install]
WantedBy=multi-user.target
SVCEOF
