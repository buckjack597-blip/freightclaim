import base64
import sqlite3
import io
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from email_reader import get_gmail_service, read_new_emails
from database import create_tables

CARRIER_EMAILS = {
    'XPO':                  'ltlccg@xpo.com',
    'Estes':                'claims@estes-express.com',
    'FedEx Freight':        'freight.claims@fedex.com',
    'Old Dominion':         'claims@odfl.com',
    'R+L Carriers':         'claims@rlcarriers.com',
    'UPS Freight':          'freight.claims@ups.com',
    'Saia':                 'claims@saia.com',
    'ABF Freight':          'claims@abf.com',
    'Southeastern Freight': 'claims@sefl.com',
    'Forward Air':          'claims@forwardair.com',
    'Amazon Freight':       'freight-claims@amazon.com',
    'Pitt Ohio':            'claims@pittohio.com',
    'Averitt':              'claims@averittexpress.com',
    'Dayton Freight':       'claims@daytonfreight.com',
    'Holland':              'claims@hollandregional.com',
    'New Penn':             'claims@newpenn.com',
}

def get_email_attachments(service, message_id):
    attachments = []
    try:
        msg = service.users().messages().get(
            userId='me',
            id=message_id,
            format='full'
        ).execute()
        parts = msg['payload'].get('parts', [])
        for part in parts:
            if part.get('filename') and part['filename'] != '':
                att_id = part['body'].get('attachmentId')
                if att_id:
                    att = service.users().messages().attachments().get(
                        userId='me',
                        messageId=message_id,
                        id=att_id
                    ).execute()
                    data = base64.urlsafe_b64decode(att['data'])
                    attachments.append({
                        'name': part['filename'],
                        'data': data,
                        'type': part['mimeType']
                    })
                    print(f"Found attachment: {part['filename']}")
    except Exception as e:
        print(f"Could not get attachments: {e}")
    return attachments

def pro_already_filed(pro_number):
    conn = sqlite3.connect('freightclaim.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT id FROM claims WHERE pro_number = ?',
        (pro_number,)
    )
    result = cursor.fetchone()
    conn.close()
    return result is not None

def save_to_db(claim):
    conn = sqlite3.connect('freightclaim.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO claims (
            pro_number, carrier, status,
            source_email_subject, source_email_sender,
            filed_date, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        claim.get('pro_number'),
        claim.get('carrier'),
        'Filed',
        claim.get('subject'),
        claim.get('sender'),
        datetime.now().strftime('%Y-%m-%d'),
        datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    ))
    conn.commit()
    conn.close()

def run():
    create_tables()
    print("Connecting to Gmail...")
    service = get_gmail_service()

    print("Reading emails...")
    claims = read_new_emails(service)

    if not claims:
        print("No new damage emails found.")
    else:
        print(f"Found {len(claims)} emails to process\n")
        for claim in claims:
            pro = claim.get('pro_number')
            carrier = claim.get('carrier', 'Unknown')

            if not pro:
                print(f"SKIP - no PRO number in: {claim['subject']}")
                continue

            if pro_already_filed(pro):
                print(f"SKIP - already filed: PRO {pro}")
                continue

            print(f"Processing: PRO {pro} | {carrier}")

            # Get photos from email attachments
            attachments = get_email_attachments(service, claim['message_id'])
            if attachments:
                print(f"Found {len(attachments)} photo(s)")

            # Save to database
            save_to_db(claim)
            print(f"Saved to database")

            # Send claim email to carrier
            carrier_email = CARRIER_EMAILS.get(carrier)
            if carrier_email:
                message = MIMEMultipart()
                message['to'] = carrier_email
                message['subject'] = f"Freight Damage Claim - PRO {pro}"
                body = f"""Dear {carrier} Claims Department,

Please process this freight damage claim:

PRO Number: {pro}
Carrier: {carrier}
Date Filed: {datetime.now().strftime('%Y-%m-%d')}
Description: Damage noted on delivery.

Please find damage photos attached if provided.

Please confirm receipt and provide a claim number.

FreightClaim Recovery
claims.freightclaim@gmail.com
"""
                message.attach(MIMEText(body, 'plain'))

                for att in attachments:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(att['data'])
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f"attachment; filename={att['name']}"
                    )
                    message.attach(part)

                raw = base64.urlsafe_b64encode(
                    message.as_bytes()
                ).decode('utf-8')

                service.users().messages().send(
                    userId='me',
                    body={'raw': raw}
                ).execute()

                print(f">>> CLAIM EMAIL SENT TO: {carrier_email}")
                if attachments:
                    print(f">>> WITH {len(attachments)} PHOTO(S) ATTACHED")
            else:
                print(f"No email address for: {carrier}")

            print("")

    print("\n--- ALL CLAIMS ---")
    conn = sqlite3.connect('freightclaim.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT id, pro_number, carrier, status FROM claims ORDER BY id DESC'
    )
    for row in cursor.fetchall():
        print(f"ID: {row[0]} | PRO: {row[1]} | Carrier: {row[2]} | Status: {row[3]}")
    conn.close()

if __name__ == '__main__':
    run()