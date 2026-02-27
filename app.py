from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import random
import string
from datetime import datetime
from database import Database
from functools import wraps
import logging
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Initialize database
db = None
try:
    db = Database()
    logger.info("Database initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize database: {e}")
    logger.error("Application will continue but database operations may fail")

# In-memory active sessions (host devices and their connected clients)
ACTIVE_SESSIONS = {}

def generate_pairing_code():
    """Generate a 6-digit pairing code"""
    return ''.join(random.choices(string.digits, k=6))

def require_auth(f):
    """Decorator to check auth token"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token or token.split(' ')[1] not in [session['token'] for session in ACTIVE_SESSIONS.values()]:
            return jsonify({'error': 'Unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated

# ==================== HOST ENDPOINTS ====================

@app.route('/host/register', methods=['POST'])
def host_register():
    """Register a new host device and get a pairing code"""
    if not db:
        return jsonify({'error': 'Database not initialized'}), 500
    
    logger.info(f"Received host registration request")
    logger.debug(f"Headers: {dict(request.headers)}")
    logger.debug(f"Raw data: {request.data}")
    
    try:
        data = request.json
        logger.info(f"Parsed JSON data: {data}")
        host_id = data.get('host_id')  # Device ID
        
        if not host_id:
            logger.error("host_id not provided")
            return jsonify({'error': 'host_id required'}), 400
        
        pairing_code = generate_pairing_code()
        token = ''.join(random.choices(string.ascii_letters + string.digits, k=32))
        
        ACTIVE_SESSIONS[host_id] = {
            'pairing_code': pairing_code,
            'token': token,
            'clients': [],
            'created_at': datetime.now().isoformat()
        }
        
        logger.info(f"Saving host {host_id} with code {pairing_code}")
        db.save_host(host_id, pairing_code, token)
        
        response = {
            'pairing_code': pairing_code,
            'token': token,
            'message': 'Host registered successfully'
        }
        logger.info(f"Host registered successfully: {response}")
        return jsonify(response), 200
    except Exception as e:
        logger.error(f"Error registering host: {str(e)}", exc_info=True)
        return jsonify({'error': str(e)}), 500

@app.route('/host/<host_id>/clients', methods=['GET'])
def get_host_clients(host_id):
    """Get all connected clients for a host"""
    token = request.headers.get('Authorization', '').split(' ')[-1]
    
    if host_id not in ACTIVE_SESSIONS or ACTIVE_SESSIONS[host_id]['token'] != token:
        return jsonify({'error': 'Unauthorized'}), 401
    
    clients = ACTIVE_SESSIONS[host_id]['clients']
    clients_data = []
    
    for client_id in clients:
        client_info = db.get_client(host_id, client_id)
        if client_info:
            clients_data.append(client_info)
    
    return jsonify({'clients': clients_data}), 200

@app.route('/host/<host_id>/client/<client_id>/data', methods=['GET'])
def get_client_data(host_id, client_id):
    """Get real-time location and notification data for a specific client"""
    token = request.headers.get('Authorization', '').split(' ')[-1]
    
    if host_id not in ACTIVE_SESSIONS or ACTIVE_SESSIONS[host_id]['token'] != token:
        return jsonify({'error': 'Unauthorized'}), 401
    
    client_data = db.get_client_data(host_id, client_id)
    
    if not client_data:
        return jsonify({'error': 'Client not found'}), 404
    
    return jsonify(client_data), 200

@app.route('/host/<host_id>/client/<client_id>/location-history', methods=['GET'])
def get_location_history(host_id, client_id):
    """Get location history for a client"""
    token = request.headers.get('Authorization', '').split(' ')[-1]
    
    if host_id not in ACTIVE_SESSIONS or ACTIVE_SESSIONS[host_id]['token'] != token:
        return jsonify({'error': 'Unauthorized'}), 401
    
    limit = request.args.get('limit', 100, type=int)
    history = db.get_location_history(host_id, client_id, limit)
    
    return jsonify({'locations': history}), 200

# ==================== CLIENT ENDPOINTS ====================

@app.route('/client/pair', methods=['POST'])
def client_pair():
    """Client pairs with host using pairing code"""
    data = request.json
    client_id = data.get('client_id')  # Device ID
    pairing_code = data.get('pairing_code')
    client_name = data.get('client_name', 'Unknown')
    
    if not client_id or not pairing_code:
        return jsonify({'error': 'client_id and pairing_code required'}), 400
    
    # Find host with this pairing code
    host_id = None
    for hid, session in ACTIVE_SESSIONS.items():
        if session['pairing_code'] == pairing_code:
            host_id = hid
            break
    
    if not host_id:
        return jsonify({'error': 'Invalid pairing code'}), 400
    
    # Add client to host's client list
    if client_id not in ACTIVE_SESSIONS[host_id]['clients']:
        ACTIVE_SESSIONS[host_id]['clients'].append(client_id)
    
    token = ''.join(random.choices(string.ascii_letters + string.digits, k=32))
    
    # Save client in database
    db.add_client(host_id, client_id, client_name, token)
    
    return jsonify({
        'host_id': host_id,
        'token': token,
        'message': 'Successfully paired with host'
    }), 200

@app.route('/client/<client_id>/location', methods=['POST'])
def update_location(client_id):
    """Client sends location update"""
    data = request.json
    host_id = data.get('host_id')
    latitude = data.get('latitude')
    longitude = data.get('longitude')
    speed = data.get('speed', 0)
    accuracy = data.get('accuracy', 0)
    
    if not host_id or latitude is None or longitude is None:
        return jsonify({'error': 'host_id, latitude, longitude required'}), 400
    
    # Determine if driving (speed > 5 km/h approximately 1.4 m/s)
    is_driving = speed > 1.4
    
    db.save_location(host_id, client_id, {
        'latitude': latitude,
        'longitude': longitude,
        'speed': speed,
        'accuracy': accuracy,
        'is_driving': is_driving,
        'timestamp': datetime.now().isoformat()
    })
    
    return jsonify({'message': 'Location updated'}), 200

@app.route('/client/<client_id>/notification', methods=['POST'])
def receive_notification(client_id):
    """Client sends notification"""
    data = request.json
    host_id = data.get('host_id')
    app_name = data.get('app_name')
    title = data.get('title')
    text = data.get('text')
    
    if not host_id:
        return jsonify({'error': 'host_id required'}), 400
    
    db.save_notification(host_id, client_id, {
        'app_name': app_name,
        'title': title,
        'text': text,
        'timestamp': datetime.now().isoformat()
    })
    
    return jsonify({'message': 'Notification received'}), 200

@app.route('/client/<client_id>/notifications', methods=['GET'])
def get_notifications(client_id):
    """Get all notifications for a client"""
    host_id = request.args.get('host_id')
    limit = request.args.get('limit', 50, type=int)
    
    if not host_id:
        return jsonify({'error': 'host_id required'}), 400
    
    notifications = db.get_notifications(host_id, client_id, limit)
    
    return jsonify({'notifications': notifications}), 200

# ==================== HEALTH CHECK ====================

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'active_sessions': len(ACTIVE_SESSIONS),
        'timestamp': datetime.now().isoformat()
    }), 200

if __name__ == '__main__':
    # Get port from environment variable (Railway sets this) or default to 5000
    port = int(os.getenv('PORT', 5000))
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    
    logger.info(f"Starting server on 0.0.0.0:{port}")
    app.run(debug=debug_mode, host='0.0.0.0', port=port)
