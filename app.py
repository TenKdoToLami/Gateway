import os
import json
import requests
from flask import Flask, render_template, request, redirect, url_for, session, Response, abort
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', os.urandom(24).hex())
app.config['SESSION_COOKIE_NAME'] = os.environ.get('SESSION_COOKIE_NAME', 'gateway_session')

# Load config from env or default
CONFIG_PATH = os.environ.get('GATEWAY_CONFIG', 'config.json')
GATEWAY_PORT = int(os.environ.get('GATEWAY_PORT', 8080))
GATEWAY_HOST = os.environ.get('GATEWAY_HOST', '0.0.0.0')

def load_config():
    with open(CONFIG_PATH, 'r') as f:
        return json.load(f)

def save_config(config):
    with open(CONFIG_PATH, 'w') as f:
        json.dump(config, f, indent=4)

config = load_config()
# Security Decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
@login_required
def index():
    config = load_config()
    return render_template('index.html', services=config.get('services', []))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form.get('password')
        
        # Check against .env password first
        env_pass = os.environ.get('GATEWAY_PASSWORD')
        if env_pass and password == env_pass:
            session['logged_in'] = True
            return redirect(url_for('index'))
            
        # Fallback to config hash
        config = load_config()
        if config.get('password_hash') and check_password_hash(config['password_hash'], password):
            session['logged_in'] = True
            return redirect(url_for('index'))
            
        return render_template('login.html', error="Invalid password")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))

# Reverse Proxy Handler
@app.route('/<service_id>/', defaults={'path': ''}, strict_slashes=False)
@app.route('/<service_id>/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'], strict_slashes=False)
@login_required
def proxy(service_id, path):
    # Reserved routes that should not be proxied
    if service_id in ['static', 'login', 'logout', 'api']:
        return abort(404)

    config = load_config()
    service = next((s for s in config['services'] if s['id'] == service_id), None)
    
    if not service:
        print(f"DEBUG: Service '{service_id}' not found in config")
        return abort(404)
    
    local_url = service['local_url'].rstrip('/')
    target_url = f"{local_url}/{path}"
    
    print(f"DEBUG: Proxying {service_id} -> {target_url}")
    
    # Forward headers and data
    headers = {key: value for (key, value) in request.headers if key != 'Host'}
    
    try:
        resp = requests.request(
            method=request.method,
            url=target_url,
            headers=headers,
            data=request.get_data(),
            cookies=request.cookies,
            allow_redirects=False,
            params=request.args
        )
        
        excluded_headers = ['content-encoding', 'content-length', 'transfer-encoding', 'connection']
        headers = [(name, value) for (name, value) in resp.raw.headers.items()
                   if name.lower() not in excluded_headers]
        
        response = Response(resp.content, resp.status_code, headers)

        # Rewrite Location header for redirects to stay within the proxy path
        if 'Location' in response.headers:
            location = response.headers['Location']
            if location.startswith('/'):
                response.headers['Location'] = f"/{service_id}{location}"
            elif location.startswith(local_url):
                response.headers['Location'] = location.replace(local_url, f"/{service_id}")

        return response
    except Exception as e:
        return f"Proxy Error: {str(e)}", 502

if __name__ == '__main__':
    # On first run, ensure secret key is persisted
    if config.get('secret_key') == "generate-a-proper-secret-key-on-first-run":
        config['secret_key'] = os.urandom(24).hex()
        save_config(config)
        
    app.run(host=GATEWAY_HOST, port=GATEWAY_PORT, debug=False)
