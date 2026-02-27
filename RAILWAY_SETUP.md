# Location Sharing Server Setup

## Local Development

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
Edit `.env` file with your MongoDB URI:
```env
MONGODB_URI=mongodb+srv://your_user:your_password@your_cluster.mongodb.net/?appName=YourApp
FLASK_DEBUG=True
PORT=5000
```

### 3. Run Server
```bash
python3 app.py
```

Server will be available at: `http://localhost:5000`

---

## Deploy on Railway

### 1. Sign Up on Railway
Go to [railway.app](https://railway.app) and create an account

### 2. Create New Project
- Click "New Project"
- Select "GitHub Repo" or "Deploy from GitHub"
- Select this repository

### 3. Add MongoDB Variables
In Railway Dashboard:
- Go to your project settings
- Add environment variable:
  ```
  MONGODB_URI=mongodb+srv://jbiswas0022_db_user:CunzObAdN2Lx4QWj@cluster0.j11nsnj.mongodb.net/?appName=Cluster0
  ```

### 4. Configure Deployment
Railway automatically detects:
- `requirements.txt` for dependencies
- `Procfile` for start command

### 5. Deploy
- Railway will automatically deploy when you push to GitHub
- Your server URL will be something like: `https://location-sharing-production.up.railway.app`

### 6. Update Android App
In the Android app settings, update the server URL to your Railway URL:
```
https://your-railway-url.up.railway.app
```

---

## API Endpoints

### Health Check
```
GET /health
```

### Host Registration
```
POST /host/register
Body: { "host_id": "device_id" }
```

### Get Clients
```
GET /host/{host_id}/clients
Header: Authorization: Bearer {token}
```

### Client Pairing
```
POST /client/pair
Body: { "client_id": "id", "client_name": "name", "pairing_code": "123456" }
```

---

## MongoDB Collections

- **hosts**: Host device information
- **clients**: Paired client devices
- **locations**: Location tracking data
- **notifications**: App notifications

---

## Notes
- All timestamps are stored in ISO format
- MongoDB TTL indexes can be added for automatic data cleanup (optional)
- Ensure MongoDB network access includes Railway's IP ranges
