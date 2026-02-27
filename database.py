from pymongo import MongoClient
from datetime import datetime
import os
import logging

logger = logging.getLogger(__name__)

class Database:
    """MongoDB-based database for storing host, client, location, and notification data"""
    
    def __init__(self):
        # Get MongoDB URI from environment variable or use the provided one
        mongo_uri = os.getenv('MONGODB_URI', 'mongodb+srv://jbiswas0022_db_user:CunzObAdN2Lx4QWj@cluster0.j11nsnj.mongodb.net/?appName=Cluster0')
        
        try:
            self.client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.admin.command('ping')
            logger.info("Connected to MongoDB successfully")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
        
        # Get or create database
        self.db = self.client['location_sharing_db']
        
        # Get collections
        self.hosts_collection = self.db['hosts']
        self.clients_collection = self.db['clients']
        self.locations_collection = self.db['locations']
        self.notifications_collection = self.db['notifications']
        
        # Create indexes for better performance
        self._create_indexes()
    
    def _create_indexes(self):
        """Create database indexes for better query performance"""
        try:
            # Hosts indexes
            self.hosts_collection.create_index('host_id', unique=True)
            self.hosts_collection.create_index('created_at')
            
            # Clients indexes
            self.clients_collection.create_index([('host_id', 1), ('client_id', 1)], unique=True)
            self.clients_collection.create_index('host_id')
            
            # Locations indexes
            self.locations_collection.create_index([('host_id', 1), ('client_id', 1)])
            self.locations_collection.create_index('timestamp')
            self.locations_collection.create_index([('host_id', 1), ('client_id', 1), ('timestamp', -1)])
            
            # Notifications indexes
            self.notifications_collection.create_index([('host_id', 1), ('client_id', 1)])
            self.notifications_collection.create_index('timestamp')
            
            logger.info("Indexes created successfully")
        except Exception as e:
            logger.warning(f"Index creation warning: {e}")
    
    # ==================== HOST METHODS ====================
    
    def save_host(self, host_id, pairing_code, token):
        """Save host information"""
        try:
            self.hosts_collection.update_one(
                {'host_id': host_id},
                {
                    '$set': {
                        'host_id': host_id,
                        'pairing_code': pairing_code,
                        'token': token,
                        'created_at': datetime.now().isoformat(),
                        'updated_at': datetime.now().isoformat(),
                        'clients': []
                    }
                },
                upsert=True
            )
            logger.info(f"Host {host_id} saved successfully")
        except Exception as e:
            logger.error(f"Error saving host: {e}")
            raise
    
    def get_host(self, host_id):
        """Get host information"""
        try:
            host = self.hosts_collection.find_one({'host_id': host_id})
            if host:
                host.pop('_id', None)  # Remove MongoDB's _id field
            return host
        except Exception as e:
            logger.error(f"Error getting host: {e}")
            return None
    
    # ==================== CLIENT METHODS ====================
    
    def add_client(self, host_id, client_id, client_name, token):
        """Add a client to a host"""
        try:
            self.clients_collection.update_one(
                {'host_id': host_id, 'client_id': client_id},
                {
                    '$set': {
                        'host_id': host_id,
                        'client_id': client_id,
                        'name': client_name,
                        'token': token,
                        'paired_at': datetime.now().isoformat(),
                        'last_seen': datetime.now().isoformat(),
                        'updated_at': datetime.now().isoformat()
                    }
                },
                upsert=True
            )
            logger.info(f"Client {client_id} added to host {host_id}")
        except Exception as e:
            logger.error(f"Error adding client: {e}")
            raise
    
    def get_client(self, host_id, client_id):
        """Get client information"""
        try:
            client = self.clients_collection.find_one(
                {'host_id': host_id, 'client_id': client_id}
            )
            if client:
                client.pop('_id', None)
                
                # Add latest location
                latest_location = self.locations_collection.find_one(
                    {'host_id': host_id, 'client_id': client_id},
                    sort=[('timestamp', -1)]
                )
                if latest_location:
                    latest_location.pop('_id', None)
                    client['latest_location'] = latest_location
            
            return client
        except Exception as e:
            logger.error(f"Error getting client: {e}")
            return None
    
    def get_all_clients(self, host_id):
        """Get all clients for a host"""
        try:
            clients = list(self.clients_collection.find({'host_id': host_id}))
            for client in clients:
                client.pop('_id', None)
            return clients
        except Exception as e:
            logger.error(f"Error getting all clients: {e}")
            return []
    
    # ==================== LOCATION METHODS ====================
    
    def save_location(self, host_id, client_id, location_data):
        """Save location update"""
        try:
            location_doc = {
                'host_id': host_id,
                'client_id': client_id,
                'timestamp': datetime.now().isoformat(),
                **location_data
            }
            self.locations_collection.insert_one(location_doc)
            
            # Update client's last_seen time
            self.clients_collection.update_one(
                {'host_id': host_id, 'client_id': client_id},
                {'$set': {'last_seen': datetime.now().isoformat()}}
            )
            logger.info(f"Location saved for client {client_id}")
        except Exception as e:
            logger.error(f"Error saving location: {e}")
            raise
    
    def get_location_history(self, host_id, client_id, limit=100):
        """Get location history for a client"""
        try:
            locations = list(
                self.locations_collection.find(
                    {'host_id': host_id, 'client_id': client_id}
                )
                .sort('timestamp', -1)
                .limit(limit)
            )
            for loc in locations:
                loc.pop('_id', None)
            return locations[::-1]  # Return in ascending order
        except Exception as e:
            logger.error(f"Error getting location history: {e}")
            return []
    
    def get_client_data(self, host_id, client_id):
        """Get latest location and stats for a client"""
        try:
            latest_location = self.locations_collection.find_one(
                {'host_id': host_id, 'client_id': client_id},
                sort=[('timestamp', -1)]
            )
            
            if not latest_location:
                return None
            
            latest_location.pop('_id', None)
            
            return {
                'client_id': client_id,
                'latest_location': latest_location,
                'is_driving': latest_location.get('is_driving', False),
                'speed': latest_location.get('speed', 0)
            }
        except Exception as e:
            logger.error(f"Error getting client data: {e}")
            return None
    
    # ==================== NOTIFICATION METHODS ====================
    
    def save_notification(self, host_id, client_id, notification_data):
        """Save notification"""
        try:
            notif_doc = {
                'host_id': host_id,
                'client_id': client_id,
                'timestamp': datetime.now().isoformat(),
                **notification_data
            }
            self.notifications_collection.insert_one(notif_doc)
            logger.info(f"Notification saved for client {client_id}")
        except Exception as e:
            logger.error(f"Error saving notification: {e}")
            raise
    
    def get_notifications(self, host_id, client_id, limit=50):
        """Get notifications for a client"""
        try:
            notifs = list(
                self.notifications_collection.find(
                    {'host_id': host_id, 'client_id': client_id}
                )
                .sort('timestamp', -1)
                .limit(limit)
            )
            for notif in notifs:
                notif.pop('_id', None)
            return notifs[::-1]  # Return in ascending order
        except Exception as e:
            logger.error(f"Error getting notifications: {e}")
            return []
    
    def get_all_notifications(self, host_id, client_id, limit=100):
        """Get all notifications grouped by app"""
        try:
            notifications = self.get_notifications(host_id, client_id, limit)
            
            # Group by app
            grouped = {}
            for notif in notifications:
                app_name = notif.get('app_name', 'Unknown')
                if app_name not in grouped:
                    grouped[app_name] = []
                grouped[app_name].append(notif)
            
            return grouped
        except Exception as e:
            logger.error(f"Error getting all notifications: {e}")
            return {}
    
    def close(self):
        """Close database connection"""
        try:
            if self.client:
                self.client.close()
                logger.info("Database connection closed")
        except Exception as e:
            logger.error(f"Error closing database: {e}")
