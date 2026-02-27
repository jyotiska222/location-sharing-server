# Location Sharing Server

A Flask-based backend server for real-time location tracking and notification monitoring.

## Setup

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python app.py
```

The server will start on `http://localhost:5000`

## Architecture

### Host Device
- Registers and receives a 6-digit pairing code
- Can see all connected clients
- Can view real-time location, speed, and driving status
- Can see notification history from connected clients

### Client Device  
- Pairs with host using the 6-digit pairing code
- Sends real-time location and speed data
- Sends all app notifications
- Updates location continuously while paired

## API Endpoints

### Host Endpoints
- `POST /host/register` - Register a new host device
- `GET /host/<host_id>/clients` - Get all connected clients
- `GET /host/<host_id>/client/<client_id>/data` - Get real-time data for a client
- `GET /host/<host_id>/client/<client_id>/location-history` - Get location history

### Client Endpoints
- `POST /client/pair` - Pair with host using pairing code
- `POST /client/<client_id>/location` - Send location update
- `POST /client/<client_id>/notification` - Send notification
- `GET /client/<client_id>/notifications` - Get all notifications

### Utility
- `GET /health` - Health check

## Database

All data is stored in JSON files in the `data/` directory:
- `hosts.json` - Host device information
- `clients.json` - Client device information  
- `locations.json` - Location history for each client
- `notifications.json` - Notification history

## Data FLow

1. Host registers and gets a pairing code
2. Client pairs using the pairing code
3. Client continuously sends:
   - Location (latitude, longitude, speed, accuracy)
   - Notifications (app name, title, text)
4. Host retrieves real-time data and history from client

## Speed Detection

- Speed > 1.4 m/s (5 km/h) indicates driving
- Speed is included in every location update
