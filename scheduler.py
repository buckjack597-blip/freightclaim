import time
import sqlite3
from datetime import datetime, timedelta
from email_reader import get_gmail_service, read_new_emails
from database import create_tables, save_claim, get_all_claims, update_claim_status
from drive_finder import get_drive_service, find_all_docs_for_claim
from googleapiclient.discovery import build
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import base64

# How often to check Gmail for new damage emails (in seconds)
# 600 = every 10 minutes
CHECK_INTERVAL = 600

# Carrier claim email addresses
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

def send_email(service, to, subject, body):
    # Sends an email from your claims Gmail account
    message = MIMEMultipart()
    message['to'] = to
    message['subject'] = subject
    message.attach(MIMEText(body, 'plain'))

    raw = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode('utf-8')

    service.users().messages().send(
        userId='me',
        body={'raw': raw}
    ).execute()

    print(f"Email sent to: {to}")
    print(f"Subject: {subject}")


def send_initial_claim(gmail_service, claim):
    # Sends the first claim email to the carrier
    carrier = claim[2]
    pro = claim[1]
    carrier_email = CARRIER_EMAILS.get(carrier)

    if not carrier_email:
        print(f"No email address found for carrier: {carrier}")
        return False

    subject = f"Freight Damage Claim - PRO {pro}"

    body = f"""Dear {carrier} Claims Department,

Please find attached a freight damage claim for the following shipment:

PRO Number: {pro}
Carrier: {carrier}
Claim Amount: ${claim[4] or 'TBD'}
Delivery Date: {claim[3] or 'See attached POD'}

Description of Damage:
Visible damage was noted upon delivery. Please see attached photos, 
Bill of Lading, and Proof of Delivery for documentation.

Please confirm receipt of this claim and provide a claim number 
at your earliest convenience.

Thank you,
FreightClaim Recovery
claims.freightclaim@gmail.com
"""

    send_email(gmail_service, carrier_email, subject, body)
    return True


def send_followup(gmail_service, claim, day_number):
    # Sends a follow-up nudge to the carrier at day 14, 30, or 45
    carrier = claim[2]
    pro = claim[1]
    carrier_email = CARRIER_EMAILS.get(carrier)

    if not carrier_email:
        return False

    subject = f"FOLLOW UP - Freight Damage Claim - PRO {pro} - Day {day_number}"

    body = f"""Dear {carrier} Claims Department,

This is a follow-up regarding our outstanding damage claim:

PRO Number: {pro}
Carrier: {carrier}
Days Since Filing: {day_number}
Claim Amount: ${claim[4] or 'TBD'}

We have not yet received a response or claim number for this submission.
Please provide a status update at your earliest convenience.

If you need any additional documentation, please let us know immediately.

Thank you,
FreightClaim Recovery
claims.freightclaim@gmail.com
"""

    send_email(gmail_service, carrier_email, subject, body)
    return True


def check_followups(gmail_service):
    # Runs through all filed claims and sends nudges
    # if they haven't been paid after 14, 30, or 45 days
    print("Checking for claims needing follow-up...")
    conn = sqlite3.connect('freightclaim.db')
    cursor = conn.cursor()

    # Get all claims that are Filed or Nudging but not Paid or Denied
    cursor.execute('''
        SELECT * FROM claims 
        WHERE status IN ('Filed', 'Nudging')
        AND filed_date IS NOT NULL
    ''')

    claims = cursor.fetchall()
    conn.close()

    today = datetime.now().date()

    for claim in claims:
        filed_date_str = claim[10]
        if not filed_date_str:
            continue

        try:
            filed_date = datetime.strptime(
                filed_date_str[:10], '%Y-%m-%d'
            ).date()
        except:
            continue

        days_since_filing = (today - filed_date).days

        # Send nudge at day 14, 30, and 45
        if days_since_filing in [14, 30, 45]:
            print(f"Sending day {days_since_filing} follow-up for PRO: {claim[1]}")
            send_followup(gmail_service, claim, days_since_filing)
            update_claim_status(claim[0], 'Nudging')


def process_new_emails(gmail_service):
    import sqlite3
    from datetime import datetime
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    import base64

    claims = read_new_emails(gmail_service)

    if not claims:
        print("No new damage emails.")
        return

    for claim in claims:
        pro = claim.get('pro_number')
        carrier = claim.get('carrier', 'Unknown')

        if not pro:
            print(f"SKIP - no PRO number in: {claim['subject']}")
            continue

        # Check if already filed
        conn = sqlite3.connect('freightclaim.db')
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM claims WHERE pro_number = ?', (pro,))
        exists = cursor.fetchone()
        conn.close()

        if exists:
            print(f"SKIP - already filed: PRO {pro}")
            continue

        # Save to database
        conn = sqlite3.connect('freightclaim.db')
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO claims (
                pro_number, carrier, status,
                source_email_subject, source_email_sender,
                filed_date, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            pro,
            carrier,
            'Filed',
            claim.get('subject'),
            claim.get('sender'),
            datetime.now().strftime('%Y-%m-%d'),
            datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ))
        conn.commit()
        conn.close()
        print(f"Saved: PRO {pro} | {carrier}")

        # Look up BOL in Google Drive
        docs = find_all_docs_for_claim(pro)
        if docs:
            print(f"Found docs: {docs}")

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

Please confirm receipt and provide a claim number.

FreightClaim Recovery
claims.freightclaim@gmail.com
"""
            message.attach(MIMEText(body, 'plain'))
            raw = base64.urlsafe_b64encode(
                message.as_bytes()
            ).decode('utf-8')

            gmail_service.users().messages().send(
                userId='me',
                body={'raw': raw}
            ).execute()

            print(f">>> CLAIM EMAIL SENT TO: {carrier_email}")
        else:
            print(f"No email address for carrier: {carrier}")


def run_forever():
    # This is the main loop - it runs 24/7
    # checking email and sending follow-ups on a schedule
    print("FreightClaim scheduler starting...")
    print(f"Checking for new emails every {CHECK_INTERVAL // 60} minutes")
    print("Press Ctrl+C to stop\n")

    create_tables()
    gmail_service = get_gmail_service()

    while True:
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"\n[{now}] Running checks...")

        try:
            # Check for new damage emails
            process_new_emails(gmail_service)

            # Check for claims needing follow-up nudges
            check_followups(gmail_service)

        except Exception as e:
            print(f"Error during run: {e}")
            print("Will try again next cycle.")

        print(f"Sleeping {CHECK_INTERVAL // 60} minutes until next check...")
        time.sleep(CHECK_INTERVAL)


if __name__ == '__main__':
    run_forever()