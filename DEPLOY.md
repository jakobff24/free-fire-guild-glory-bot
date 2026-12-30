# FADExHERE — VPS & cPanel Deployment Guide

Default Port: **30045**

---

## Option 1: VPS (24/7 Lifetime Run — Survives Terminal Close & Reboot)

### Quick Start (Background via `nohup`)
```bash
pip3 install -r requirements.txt
chmod +x start_vps.sh
./start_vps.sh
```
Check logs:
```bash
tail -f fadexhere.log
```
Open in browser: `http://YOUR_SERVER_IP:30045` (make sure port `30045` is open in your firewall: `ufw allow 30045/tcp`).

### Recommended: Systemd Service (Auto-restart + Boot Startup)
1. Upload project files to `/opt/fadexhere` (or update `WorkingDirectory` and `ExecStart` in `fadexhere.service`).
2. Install dependencies:
   ```bash
   pip3 install -r /opt/fadexhere/requirements.txt
   ```
3. Enable and start the service:
   ```bash
   sudo cp /opt/fadexhere/fadexhere.service /etc/systemd/system/fadexhere.service
   sudo systemctl daemon-reload
   sudo systemctl enable fadexhere
   sudo systemctl start fadexhere
   sudo systemctl status fadexhere
   ```

---

## Option 2: cPanel (Setup Python App)

1. Upload all project files to your cPanel application directory (e.g. `~/fadexhere`).
2. Open **cPanel → Setup Python App → Create Application**:
   - **Python version**: 3.10+ (or 3.11 / 3.12)
   - **Application root**: `fadexhere`
   - **Application URL**: your domain or subdomain
   - **Application startup file**: `passenger_wsgi.py`
   - **Application Entry point**: `application`
3. Click **Create**, then install `requirements.txt` using the cPanel UI (`Run Pip Install`) or the virtual environment terminal:
   ```bash
   pip install -r requirements.txt
   ```
4. Click **Restart** in cPanel Python App and open your domain URL in the browser.
