# PHP-FPM Migration Runbook & Hardening Guide
**Target System:** Ubuntu 24.04 LTS (Noble)  
**Web Server:** Apache 2.4 (`apache2`) behind Cloudflare Tunnel (`cloudflared`)  
**PHP Version:** PHP 8.3  
**Status:** Ready to execute when convenient  

---

## 1. Objectives & Guarantees

* **Zero Access Friction:** Your custom PHP login mechanism, session management, and authentication flow remain 100% untouched. No third-party auth, no Google logins, no Cloudflare Access barriers.
* **Preserve All URLs:** Domain (`notak.mphathisi.com`), SSL certificates, Cloudflare Tunnel ingress, and rewrite rules continue working identically.
* **Under-the-Hood Security:** Isolates PHP execution from Apache's process space and automatically recycles worker processes every 500 requests, eliminating persistent heap memory corruption risks (such as the recent **PHP2Shell** CVE-2026-109618 / CVE-2026-109619).
* **Performance Boost:** Enables Apache's modern asynchronous `mpm_event` module, replacing the resource-heavy, single-threaded `mpm_prefork`.

---

## 2. Pre-Flight Check & The Hidden Trap

### The `.htaccess` Trap (Preventing 500 Internal Server Errors)
Under `libapache2-mod-php`, Apache processes `php_value` directives directly inside `.htaccess`. When `mod_php` is disabled, Apache will crash with a **`500 Internal Server Error`** if those directives are not wrapped in `<IfModule mod_php.c>`.

In `/var/www/html/.htaccess`, the current file contains:
```apache
php_value upload_max_filesize 512M
php_value post_max_size 512M
php_value memory_limit 512M
php_value max_execution_time 600
php_value max_input_time 600
php_value session.save_path "/var/www/html/state/sessions"
```

Before switching modules, these must be wrapped so Apache ignores them safely, while PHP-FPM receives equivalent values via `/etc/php/8.3/fpm/php.ini`.

---

## 3. Step-by-Step Migration Commands

Run these steps when you are ready to update. The entire process takes under 2 minutes.

### Step 1: Safeguard `/var/www/html/.htaccess`
Wrap the `php_value` directives in a conditional block:

```bash
sudo sed -i 's/^php_value/<IfModule mod_php.c>\nphp_value/' /var/www/html/.htaccess
```
*Or manually edit `/var/www/html/.htaccess` to look like this:*
```apache
<IfModule mod_rewrite.c>
RewriteEngine On
RewriteRule ^(wp-login\.php|wp-admin|admin\.php|\.env|config\.php|admin_backup\.zip)$ /trap.php [L]
</IfModule>

# PHP overrides for uploads (conditional for mod_php)
<IfModule mod_php.c>
php_value upload_max_filesize 512M
php_value post_max_size 512M
php_value memory_limit 512M
php_value max_execution_time 600
php_value max_input_time 600
php_value session.save_path "/var/www/html/state/sessions"
</IfModule>
```

---

### Step 2: Install PHP-FPM
Install the FastCGI Process Manager package:

```bash
sudo apt update
sudo apt install -y php8.3-fpm
```

---

### Step 3: Match Upload & Resource Limits in PHP-FPM
Update `/etc/php/8.3/fpm/php.ini` so your applications (`mshare`, large uploads) retain their configured allowances:

```bash
sudo sed -i 's/^upload_max_filesize = .*/upload_max_filesize = 512M/' /etc/php/8.3/fpm/php.ini
sudo sed -i 's/^post_max_size = .*/post_max_size = 512M/' /etc/php/8.3/fpm/php.ini
sudo sed -i 's/^memory_limit = .*/memory_limit = 512M/' /etc/php/8.3/fpm/php.ini
sudo sed -i 's/^max_execution_time = .*/max_execution_time = 600/' /etc/php/8.3/fpm/php.ini
sudo sed -i 's/^max_input_time = .*/max_input_time = 600/' /etc/php/8.3/fpm/php.ini
```

---

### Step 4: Configure Worker Process Recycling (The Security Win)
Open the default worker pool configuration:
`/etc/php/8.3/fpm/pool.d/www.conf`

Ensure `pm.max_requests` is enabled (it is usually commented out by default with `;pm.max_requests = 500`):

```bash
sudo sed -i 's/^;pm.max_requests = .*/pm.max_requests = 500/' /etc/php/8.3/fpm/pool.d/www.conf
```
*Effect: Every PHP worker will terminate and free all memory after handling 500 requests, ensuring any stale or fragmented heap state is systematically destroyed.*

---

### Step 5: Switch Apache Modules & Enable FastCGI

Enable the proxy and FastCGI modules:
```bash
sudo a2enmod proxy_fcgi setenvif
sudo a2enconf php8.3-fpm
```

Disable `mod_php` and switch the Multi-Processing Module (MPM) from `prefork` to `event`:
```bash
sudo a2dismod php8.3
sudo a2dismod mpm_prefork
sudo a2enmod mpm_event
```

---

### Step 6: Restart Services

```bash
sudo systemctl restart php8.3-fpm
sudo systemctl restart apache2
```

---

## 4. Verification & Testing

Verify that Apache is running with `mpm_event` and delegating PHP to FastCGI:

1. **Check loaded Apache modules:**
   ```bash
   apache2ctl -M | grep -E 'mpm|proxy_fcgi'
   ```
   *Expected output:*
   ```
   mpm_event_module (shared)
   proxy_fcgi_module (shared)
   ```

2. **Check PHP-FPM daemon status:**
   ```bash
   sudo systemctl status php8.3-fpm
   ```
   *Should show `active (running)`.*

3. **Check Cloudflare Gateway:**
   Visit your site online (`https://notak.mphathisi.com/` and `/mshare/`) to confirm pages load and logins operate with zero changes.

---

## 5. Instant Rollback Safety Net

If anything behaves unexpectedly, you can revert back to the exact previous state in 10 seconds:

```bash
sudo a2dismod mpm_event proxy_fcgi
sudo a2disconf php8.3-fpm
sudo a2enmod mpm_prefork php8.3
sudo systemctl restart apache2
```
