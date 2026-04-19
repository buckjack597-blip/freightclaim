import sqlite3
from datetime import datetime

def get_connection():
    return sqlite3.connect('freightclaim.db')

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS claims (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT,
            pro_number TEXT,
            carrier TEXT,
            delivery_date TEXT,
            claim_amount REAL,
            status TEXT DEFAULT 'Detected',
            pod_file TEXT,
            bol_file TEXT,
            invoice_file TEXT,
            photos_folder TEXT,
            filed_date TEXT,
            next_followup_date TEXT,
            check_received_date TEXT,
            recovered_amount REAL,
            notes TEXT,
            source_email_subject TEXT,
            source_email_sender TEXT,
            created_at TEXT
        )
    ''')
    conn.commit()
    conn.close()
    print("Database ready.")

def save_claim(claim_data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO claims (
            pro_number, carrier, status,
            source_email_subject, source_email_sender, created_at
        ) VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        claim_data.get('pro_number'),
        claim_data.get('carrier'),
        'Detected',
        claim_data.get('subject'),
        claim_data.get('sender'),
        datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    ))
    conn.commit()
    claim_id = cursor.lastrowid
    conn.close()
    print(f"Claim saved to database with ID: {claim_id}")
    return claim_id

def get_all_claims():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM claims ORDER BY created_at DESC')
    claims = cursor.fetchall()
    conn.close()
    return claims

def update_claim_status(claim_id, status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'UPDATE claims SET status = ? WHERE id = ?',
        (status, claim_id)
    )
    conn.commit()
    conn.close()
    print(f"Claim {claim_id} status updated to: {status}")

def claim_exists(pro_number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT id FROM claims WHERE pro_number = ?',
        (pro_number,)
    )
    result = cursor.fetchone()
    conn.close()
    return result is not None

if __name__ == '__main__':
    create_tables()
    print("All claims in database:")
    claims = get_all_claims()
    if not claims:
        print("No claims yet.")
    for claim in claims:
        print(claim)