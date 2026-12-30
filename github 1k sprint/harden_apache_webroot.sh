#!/usr/bin/env bash
# harden_apache_webroot.sh — Lock down .git, .env, *.db*, and *.sqlite* at the Apache server layer
# and tighten /home/mphatic/.config/mphatic-gateway/gateway.env permissions to 640 (mphatic:www-data).
# Usage: sudo bash "/home/mphatic/Desktop/gnresearch/github 1k sprint/harden_apache_webroot.sh"
set -euo pipefail

if [ "${EUID}" -ne 0 ]; then
  echo "Please run with sudo: sudo bash \"$0\""
  exit 1
fi

CONF_PATH="/etc/apache2/conf-available/mphatic-hardening.conf"
ENV_FILE="/home/mphatic/.config/mphatic-gateway/gateway.env"

echo "=== 1. Writing Apache webroot hardening config (${CONF_PATH}) ==="
cat > "${CONF_PATH}" <<'EOF'
# Mphatic Gateway — Webroot Security Hardening
# Blocks public HTTP access to .git metadata, .env files, and SQLite databases across /var/www/html
# regardless of nested app directories, while allowing .htaccess overrides cleanly.

<Directory /var/www/html>
    Options -Indexes +FollowSymLinks
    AllowOverride All
    Require all granted
</Directory>

# Block all .git directories and files at any depth
<DirectoryMatch "(^|/)\.git(/|$)">
    Require all denied
</DirectoryMatch>

# Block .env, .htaccess/.htpasswd, and SQLite database files (.db, .db-wal, .db-shm, .sqlite*)
<FilesMatch "(?i)(^\.env(\.|$)|^\.ht|\.(sqlite3?|db)(-(wal|shm|journal))?$)">
    Require all denied
</FilesMatch>
EOF

echo "=== 2. Enabling mphatic-hardening.conf & reloading Apache ==="
a2enconf mphatic-hardening >/dev/null
apache2ctl configtest
systemctl reload apache2

echo "=== 3. Tightening gateway.env permissions (640 mphatic:www-data) ==="
if [ -f "${ENV_FILE}" ]; then
  chown mphatic:www-data "${ENV_FILE}"
  chmod 640 "${ENV_FILE}"
  stat -c "  OK: %a %U:%G %n" "${ENV_FILE}"
else
  echo "  WARN: ${ENV_FILE} not found"
fi

echo "=== 4. Live HTTP verification against 127.0.0.1 ==="
for u in \
  "http://127.0.0.1/.env" \
  "http://127.0.0.1/.git/HEAD" \
  "http://127.0.0.1/mflix/.git/HEAD" \
  "http://127.0.0.1/mflix/mflix.db" \
  "http://127.0.0.1/mspot/data/mspot.db"; do
  code=$(curl -s -o /dev/null -w "%{http_code}" -I "$u")
  echo "  HEAD $u -> HTTP $code (expected 403/404)"
done

auth_bad=$(curl -s -o /dev/null -w "%{http_code}" -X POST -d "gateway_password=__bad__" "http://127.0.0.1/")
echo "  POST invalid password -> HTTP ${auth_bad} (expected 401)"
echo "=== Apache webroot hardening complete! ==="
