import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email_reader import get_gmail_service

def send_claim_email(to, subject, body):
    service = get_gmail_service()
    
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
    
    print(f"Claim email sent to: {to}")
    return True

if __name__ == '__main__':
    # Test by sending to yourself first
    # Replace with your own email to confirm it works
    send_claim_email(
        to='jackbuck316@gmail.com',
        subject='TEST - Freight Damage Claim - PRO 123456789 - Estes',
        body='''Dear Estes Claims Department,

Please find this freight damage claim for the following shipment:

PRO Number: 123456789
Carrier: Estes Express
Claim Amount: $450.00
Delivery Date: 2026-04-18

Description of Damage:
Visible damage noted on delivery. 3 boxes crushed on pallet.
Corner damage and puncture on box 2.

Please confirm receipt and provide a claim number.

Thank you,
FreightClaim Recovery
claims.freightclaim@gmail.com
'''
    )