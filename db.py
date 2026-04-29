import sqlite3
import os
from datetime import datetime
import threading

class DatabaseManager:
    def __init__(self, db_path="plates.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        
        # Open persistent connection for reads/writes across threads
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.setup()

    def setup(self):
        """Initialize the database with necessary tables."""
        with self.lock:
            cursor = self.conn.cursor()
            
            # Authorized plates table (VIP)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS authorized (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    matricule TEXT UNIQUE NOT NULL
                )
            ''')
            
            # Scan history table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    matricule TEXT NOT NULL,
                    numbers TEXT,
                    letters TEXT,
                    status TEXT NOT NULL,
                    confidence INTEGER DEFAULT 0
                )
            ''')
            
            # Add some default plates if the table is empty
            cursor.execute("SELECT COUNT(*) FROM authorized")
            if cursor.fetchone()[0] == 0:
                default_vips = ["12345أ6", "98765ب1", "11111د5", "13456"]
                for vip in default_vips:
                    cursor.execute("INSERT OR IGNORE INTO authorized (matricule) VALUES (?)", (vip,))
                    
            self.conn.commit()

    def is_vip(self, plate_id):
        """Check if a plate is in the VIP list."""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT 1 FROM authorized WHERE matricule = ?", (plate_id,))
            return cursor.fetchone() is not None

    def log_scan(self, plate_id, numbers, letters, status, confidence):
        """Save a scan to history."""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO history (matricule, numbers, letters, status, confidence) VALUES (?, ?, ?, ?, ?)",
                (plate_id, numbers, letters, status, confidence)
            )
            self.conn.commit()

    def fetch_history(self, limit=20):
        """Retrieve the latest scans."""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM history ORDER BY timestamp DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def fetch_stats(self):
        """Calculate global statistics."""
        with self.lock:
            cursor = self.conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM authorized")
            allowed_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM history")
            total_scans = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM history WHERE status = 'Authorized'")
            authorized_scans = cursor.fetchone()[0]
            
            cursor.execute("SELECT AVG(confidence) FROM history")
            avg_confidence = cursor.fetchone()[0] or 0
            
            return {
                "allowed_count": allowed_count,
                "total_scans": total_scans,
                "authorized_scans": authorized_scans,
                "avg_confidence": round(avg_confidence, 1)
            }

    def fetch_vips(self):
        """Retrieve the list of authorized plates."""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("SELECT matricule FROM authorized")
            return [row['matricule'] for row in cursor.fetchall()]

    def add_vip(self, plate_id):
        """Add a plate to the VIP list."""
        with self.lock:
            try:
                cursor = self.conn.cursor()
                cursor.execute("INSERT INTO authorized (matricule) VALUES (?)", (plate_id,))
                self.conn.commit()
                return True
            except sqlite3.IntegrityError:
                return False

    def remove_vip(self, plate_id):
        """Remove a plate from the VIP list."""
        with self.lock:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM authorized WHERE matricule = ?", (plate_id,))
            self.conn.commit()
            return True

    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
