import sqlite3
import os
from datetime import datetime

DB_PATH = "plates.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def setup():
    """Initialize the database with necessary tables."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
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
            
    conn.commit()
    conn.close()

def is_vip(plate_id):
    """Check if a plate is in the VIP list."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM authorized WHERE matricule = ?", (plate_id,))
    authorized = cursor.fetchone() is not None
    conn.close()
    return authorized

def log_scan(plate_id, numbers, letters, status, confidence):
    """Save a scan to history."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO history (matricule, numbers, letters, status, confidence) VALUES (?, ?, ?, ?, ?)",
        (plate_id, numbers, letters, status, confidence)
    )
    conn.commit()
    conn.close()

def fetch_history(limit=20):
    """Retrieve the latest scans."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM history ORDER BY timestamp DESC LIMIT ?", (limit,))
    history = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return history

def fetch_stats():
    """Calculate global statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM authorized")
    allowed_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM history")
    total_scans = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM history WHERE status = 'Authorized'")
    authorized_scans = cursor.fetchone()[0]
    
    cursor.execute("SELECT AVG(confidence) FROM history")
    avg_confidence = cursor.fetchone()[0] or 0
    
    conn.close()
    return {
        "allowed_count": allowed_count,
        "total_scans": total_scans,
        "authorized_scans": authorized_scans,
        "avg_confidence": round(avg_confidence, 1)
    }

def fetch_vips():
    """Retrieve the list of authorized plates."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT matricule FROM authorized")
    vips = [row['matricule'] for row in cursor.fetchall()]
    conn.close()
    return vips

def add_vip(plate_id):
    """Add a plate to the VIP list."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO authorized (matricule) VALUES (?)", (plate_id,))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def remove_vip(plate_id):
    """Remove a plate from the VIP list."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM authorized WHERE matricule = ?", (plate_id,))
    conn.commit()
    conn.close()
    return True
