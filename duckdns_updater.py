import time
import requests
import json
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

CONFIG_PATH = os.environ.get('GATEWAY_CONFIG', 'config.json')

def update_duckdns():
    try:
        # Load from config.json first
        with open(CONFIG_PATH, 'r') as f:
            file_config = json.load(f).get('duckdns', {})
        
        # Override with environment variables if provided
        domain = os.environ.get('DUCKDNS_DOMAIN') or file_config.get('domain')
        token = os.environ.get('DUCKDNS_TOKEN') or file_config.get('token')
        enabled = os.environ.get('DUCKDNS_ENABLED', str(file_config.get('enabled', 'false'))).lower() == 'true'

        if not enabled or not domain or not token:
            print("DuckDNS update skipped: Disabled or missing config.")
            return

        domain = config['domain']
        token = config['token']
        url = f"https://www.duckdns.org/update?domains={domain}&token={token}&ip="
        
        response = requests.get(url)
        if response.text == "OK":
            print(f"[{time.ctime()}] DuckDNS updated successfully for {domain}")
        else:
            print(f"[{time.ctime()}] DuckDNS update failed: {response.text}")
            
    except Exception as e:
        print(f"[{time.ctime()}] Error updating DuckDNS: {e}")

if __name__ == "__main__":
    print("DuckDNS Updater started...")
    while True:
        update_duckdns()
        # Update every 5 minutes
        time.sleep(300)
