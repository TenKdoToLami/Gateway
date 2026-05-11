# System Gateway

A premium, secure portal for your locally hosted services.

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configuration**:
    Edit `config.json` to add your services and set up DuckDNS.
    - `id`: Unique identifier for the service path (e.g., `upnext`).
    - `local_url`: Where the service is running on the server (e.g., `http://localhost:5000`).
    - `icon`: Material Design icon name.

3.  **Authentication**:
    - Default Password: `admin123`
    - To change it, you can generate a new hash using Werkzeug and update `config.json`.

4.  **Run Everything**:
    The Gateway includes a `manager.py` that can launch and monitor all your services at once.
    ```bash
    python manager.py
    ```
    This will read `UPNEXT_DIR` from your `.env`, start the UpNext server, start the DuckDNS updater, and finally start the Gateway portal.

## Deployment Tips

### 1. Persistent Execution
To keep the Gateway and DuckDNS updater running after you close your terminal, use a process manager like **PM2** or **systemd**.

**PM2 Example**:
```bash
pm2 start app.py --name gateway
pm2 start duckdns_updater.py --name dns-updater
```

### 2. Firewall Security
Ensure that your Hetzner firewall is configured to:
- **Allow**: Port `8080` (Gateway) and `22` (SSH).
- **Deny**: All other ports (like `5000` or `5001`). This ensures UpNext is only accessible through the Gateway's password protection.
