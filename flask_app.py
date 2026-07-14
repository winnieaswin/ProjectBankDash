from flask import Flask, request, jsonify, render_template, send_file
import re
import json
import os

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "dashboard_data.json")
LOG_FILE = os.path.join(BASE_DIR, "deposits.log")

# --- VOS NOUVEAUX MOTS DE PASSE ---
SECRET_TOKEN = "Pi@Riya*123" 
ADMIN_PASSWORD = "Pi@Riya*123"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"total_amount": 0.0}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f)

@app.route('/')
def index():
    return render_template('index.html')

# Vérification du mot de passe en direct pour le site web
@app.route('/api/verify', methods=['POST'])
def verify_admin():
    req_data = request.json
    if req_data.get('password') == ADMIN_PASSWORD:
        return jsonify({"status": "success"})
    return jsonify({"status": "error"}), 403

# Téléchargement protégé par mot de passe
@app.route('/download')
def download_log():
    pwd = request.args.get('pwd')
    if pwd == ADMIN_PASSWORD and os.path.exists(LOG_FILE):
        return send_file(LOG_FILE, as_attachment=True, download_name="deposits.log")
    return "Unauthorized or file not found.", 403

@app.route('/api/data', methods=['GET', 'POST'])
def api_data():
    data = load_data()
    if request.method == 'POST':
        req_data = request.json
        if req_data.get('password') != ADMIN_PASSWORD:
            return jsonify({"status": "error", "message": "Please contact admin"}), 403

        if 'new_amount' in req_data:
            data['total_amount'] = float(req_data['new_amount'])
            save_data(data)
            return jsonify({"status": "success", "total_amount": data['total_amount']})
    return jsonify(data)

@app.route('/webhook', methods=['POST'])
def webhook():
    if request.headers.get('X-Secret-Token') != SECRET_TOKEN:
        return "Unauthorized", 401

    data = request.json
    if data:
        app_name = data.get('app', 'Unknown App')
        title = data.get('title', 'No Title')
        raw_text = data.get('text', '')
        
        account_match = re.search(r'Account No\.\s*(\S+)', raw_text)
        amount_match = re.search(r'Amount\s+([\d.,]+)', raw_text)
        date_match = re.search(r'Date\s+(.*)', raw_text)
        
        account = account_match.group(1) if account_match else "Unknown"
        
        if amount_match:
            amount_val = float(amount_match.group(1).replace(',', ''))
            amount = f"{amount_val:.2f} Baht"
        else:
            amount_val = 0.0
            amount = "Unknown"
            
        date = date_match.group(1) if date_match else "Unknown"
        
        if app_name == 'K PLUS' and title == 'Deposit' and account == 'xxx-x-x2716-x':
            db = load_data()
            db['total_amount'] += amount_val
            save_data(db)
            
        with open(LOG_FILE, "a", encoding="utf-8") as log_file:
            log_file.write(f"{date} | {app_name} | {title} | {account} | {amount}\n")
        
        return "Success", 200
    return "Bad Request", 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
