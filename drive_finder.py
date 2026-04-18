from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
import os

SCOPES = [
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/drive.readonly'
]

def get_drive_service():
    # Connects to Google Drive using the same credentials
    # as Gmail - one login covers both
    creds = None

    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    return build('drive', 'v3', credentials=creds)


def find_bol_by_pro(service, pro_number):
    # This searches Google Drive for any file
    # that has the PRO number in its name
    # e.g. "BOL_123456789.pdf" or "123456789_bol.pdf"
    print(f"Searching Google Drive for PRO: {pro_number}")

    results = service.files().list(
        q=f"name contains '{pro_number}'",
        spaces='drive',
        fields='files(id, name, webViewLink, mimeType)',
        pageSize=10
    ).execute()

    files = results.get('files', [])

    if not files:
        print(f"No files found for PRO {pro_number}")
        return None

    # Return the first match - usually there's only one BOL per PRO
    best_match = files[0]
    print(f"Found: {best_match['name']}")
    print(f"Link: {best_match['webViewLink']}")
    return best_match


def find_all_docs_for_claim(pro_number):
    # This finds BOL, invoice, and any other docs
    # for a given PRO number all at once
    service = get_drive_service()

    print(f"\nLooking up all documents for PRO: {pro_number}")
    print("---")

    results = service.files().list(
        q=f"name contains '{pro_number}'",
        spaces='drive',
        fields='files(id, name, webViewLink, mimeType)',
        pageSize=20
    ).execute()

    files = results.get('files', [])

    if not files:
        print("No documents found in Google Drive for this PRO number.")
        print("Make sure the BOL file name contains the PRO number.")
        return {}

    docs = {}
    for f in files:
        name_lower = f['name'].lower()
        print(f"Found file: {f['name']}")

        # Sort files into categories based on their name
        if 'bol' in name_lower or 'bill of lading' in name_lower:
            docs['bol'] = f['webViewLink']
        elif 'invoice' in name_lower or 'inv' in name_lower:
            docs['invoice'] = f['webViewLink']
        elif 'pod' in name_lower or 'proof of delivery' in name_lower:
            docs['pod'] = f['webViewLink']
        else:
            docs['other'] = f['webViewLink']

    return docs


if __name__ == '__main__':
    # Test it with the fake PRO number we used earlier
    docs = find_all_docs_for_claim('123456789')
    print("\nDocuments found:")
    for doc_type, link in docs.items():
        print(f"{doc_type}: {link}")