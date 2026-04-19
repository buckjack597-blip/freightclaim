import os
import json
import base64
import re
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/drive.readonly'
]

def get_gmail_service():
    if os.environ.get('GOOGLE_CREDENTIALS'):
        creds_data = json.loads(os.environ.get('GOOGLE_CREDENTIALS'))
        token_data = json.loads(os.environ.get('GOOGLE_TOKEN'))
        with open('credentials.json', 'w') as f:
            json.dump(creds_data, f)
        with open('token.json', 'w') as f:
            json.dump(token_data, f)

    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as f:
            f.write(creds.to_json())

    return build('gmail', 'v1', credentials=creds)


def extract_pro_number(text):
    patterns = [
        r'PRO Number[:\s]+([0-9]{5,15})',
        r'PRO[#:\s]+([0-9]{5,15})',
        r'Pro[#:\s]+([0-9]{5,15})',
        r'Tracking[#:\s]+([0-9]{5,15})',
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return None


def extract_carrier(text, subject):
    combined = (text + ' ' + subject).lower()
    if 'xpo' in combined:
        return 'XPO'
    elif 'estes' in combined:
        return 'Estes'
    elif 'fedex' in combined or 'fed ex' in combined:
        return 'FedEx Freight'
    elif 'old dominion' in combined or 'odfl' in combined:
        return 'Old Dominion'
    elif 'r+l' in combined or 'rlcarriers' in combined:
        return 'R+L Carriers'
    elif 'ups' in combined or 'united parcel' in combined:
        return 'UPS Freight'
    elif 'usps' in combined or 'postal service' in combined:
        return 'USPS'
    elif 'saia' in combined:
        return 'Saia'
    elif 'abf' in combined or 'arcbest' in combined:
        return 'ABF Freight'
    elif 'southeastern' in combined or 'sefl' in combined:
        return 'Southeastern Freight'
    elif 'forward air' in combined:
        return 'Forward Air'
    elif 'amazon' in combined or 'amzl' in combined:
        return 'Amazon Freight'
    elif 'holland' in combined:
        return 'Holland'
    elif 'new penn' in combined:
        return 'New Penn'
    elif 'pitt ohio' in combined or 'pittohio' in combined:
        return 'Pitt Ohio'
    elif 'averitt' in combined:
        return 'Averitt'
    elif 'dayton' in combined:
        return 'Dayton Freight'
    return 'Unknown'


def read_new_emails(service):
    print("Checking inbox for new damage notifications...")

    results = service.users().messages().list(
        userId='me',
        q='to:claims.freightclaim@gmail.com',
        maxResults=20
    ).execute()

    messages = results.get('messages', [])

    if not messages:
        print("No new emails found.")
        return []

    claims = []

    for msg in messages:
        full_msg = service.users().messages().get(
            userId='me',
            id=msg['id'],
            format='full'
        ).execute()

        headers = full_msg['payload']['headers']
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), '')

        # Skip emails from our own system or Google
        if 'claims.freightclaim@gmail.com' in sender:
            continue
        if 'noreply' in sender or 'google.com' in sender:
            continue

        body = ''
        payload = full_msg['payload']

        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data', '')
                    if data:
                        body = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                        break
        elif 'body' in payload:
            data = payload['body'].get('data', '')
            if data:
                body = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')

        pro_number = extract_pro_number(body + ' ' + subject)
        carrier = extract_carrier(body, subject)

        print(f"Email from: {sender}")
        print(f"Subject: {subject}")
        print(f"PRO Number found: {pro_number}")
        print(f"Carrier detected: {carrier}")
        print("---")

        claims.append({
            'pro_number': pro_number,
            'carrier': carrier,
            'subject': subject,
            'sender': sender,
            'body': body,
            'message_id': msg['id']
        })

    return claims


if __name__ == '__main__':
    service = get_gmail_service()
    claims = read_new_emails(service)
    print(f"\nTotal new claims detected: {len(claims)}")