"""
Database management for user authentication and face encodings.
"""
import sqlite3
import json
from pathlib import Path
from typing import Optional, Dict, List
import hashlib
from datetime import datetime


class UserDatabase:
    """Manages user data and face encodings in SQLite database."""
    
    def __init__(self, db_path: str = "data/users.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialize database tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                totp_secret TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Face encodings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS face_encodings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                encoding_data TEXT NOT NULL,
                image_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)
        
        # Authentication logs
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS auth_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                success BOOLEAN,
                method TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def create_user(self, username: str, email: str, password: str, totp_secret: str) -> bool:
        """Create a new user."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            cursor.execute("""
                INSERT INTO users (username, email, password_hash, totp_secret)
                VALUES (?, ?, ?, ?)
            """, (username, email, password_hash, totp_secret))
            
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def get_user(self, username: str) -> Optional[Dict]:
        """Get user by username."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, username, email, password_hash, totp_secret
            FROM users WHERE username = ?
        """, (username,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                "id": result[0],
                "username": result[1],
                "email": result[2],
                "password_hash": result[3],
                "totp_secret": result[4]
            }
        return None
    
    def verify_password(self, username: str, password: str) -> bool:
        """Verify user password."""
        user = self.get_user(username)
        if not user:
            return False
        
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        return user["password_hash"] == password_hash
    
    def add_face_encoding(self, user_id: int, encoding: List[float], image_hash: str) -> bool:
        """Add face encoding for a user."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            encoding_json = json.dumps(encoding)
            
            cursor.execute("""
                INSERT INTO face_encodings (user_id, encoding_data, image_hash)
                VALUES (?, ?, ?)
            """, (user_id, encoding_json, image_hash))
            
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error adding face encoding: {e}")
            return False
    
    def get_face_encodings(self, user_id: int) -> List[List[float]]:
        """Get all face encodings for a user."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT encoding_data FROM face_encodings
            WHERE user_id = ?
        """, (user_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        encodings = []
        for result in results:
            try:
                encoding = json.loads(result[0])
                encodings.append(encoding)
            except:
                continue
        
        return encodings
    
    def log_auth_attempt(self, username: str, success: bool, method: str):
        """Log authentication attempt."""
        user = self.get_user(username) if username else None
        user_id = user["id"] if user else None
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO auth_logs (user_id, username, success, method)
            VALUES (?, ?, ?, ?)
        """, (user_id, username, success, method))
        
        conn.commit()
        conn.close()
    
    def get_all_users(self) -> List[str]:
        """Get list of all usernames."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT username FROM users")
        results = cursor.fetchall()
        conn.close()
        
        return [r[0] for r in results]
