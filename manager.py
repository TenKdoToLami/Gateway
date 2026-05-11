import os
import subprocess
import time
import signal
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class ServiceManager:
    def __init__(self):
        self.processes = []
        self.is_running = True

    def start_service(self, name, command, cwd):
        """Starts a service in the background."""
        print(f"🚀 Starting {name}...")
        try:
            process = subprocess.Popen(
                command,
                cwd=cwd,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            self.processes.append((name, process))
            return process
        except Exception as e:
            print(f"❌ Failed to start {name}: {e}")
            return None

    def stop_all(self, signum=None, frame=None):
        """Gracefully stops all managed processes."""
        print("\n🛑 Stopping all services...")
        self.is_running = False
        for name, process in self.processes:
            print(f"  - Terminating {name}...")
            process.terminate()
        
        # Wait for them to exit
        for name, process in self.processes:
            process.wait()
        print("✨ All services stopped.")
        sys.exit(0)

    def run(self):
        # 1. Start UpNext (if path provided)
        upnext_dir = os.environ.get('UPNEXT_DIR')
        if upnext_dir and os.path.exists(upnext_dir):
            # Try to run the compiled server binary first, fallback to manage.py
            binary = os.path.join(upnext_dir, 'UpNext-server')
            if not os.path.exists(binary):
                binary = os.path.join(upnext_dir, 'UpNext-server.exe')
            
            if os.path.exists(binary):
                cmd = f'"{binary}"'
            else:
                cmd = 'python manage.py run --headless'
            
            self.start_service("UpNext", cmd, upnext_dir)

        # 2. Start DuckDNS Updater (if enabled)
        if os.environ.get('DUCKDNS_ENABLED', 'false').lower() == 'true':
            self.start_service("DuckDNS-Updater", "python duckdns_updater.py", ".")

        # 3. Start the Gateway Portal (this is the main blocker)
        print("🚀 Starting Gateway Portal...")
        gateway_cmd = "python app.py"
        self.start_service("Gateway", gateway_cmd, ".")

        # Monitor processes
        while self.is_running:
            for name, process in self.processes:
                if process.poll() is not None:
                    print(f"⚠️ Service {name} exited with code {process.returncode}")
                    # You could add auto-restart logic here
            time.sleep(5)

if __name__ == "__main__":
    manager = ServiceManager()
    
    # Handle termination signals
    signal.signal(signal.SIGINT, manager.stop_all)
    signal.signal(signal.SIGTERM, manager.stop_all)
    
    manager.run()
