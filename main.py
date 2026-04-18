from email_reader import get_gmail_service, read_new_emails
from database import create_tables, save_claim, get_all_claims

def run():
    # Step 1 - make sure database is ready
    create_tables()

    # Step 2 - connect to Gmail
    print("Connecting to Gmail...")
    service = get_gmail_service()

    # Step 3 - read new emails and extract claim info
    claims = read_new_emails(service)

    if not claims:
        print("No new damage emails found.")
        return

    # Step 4 - save each detected claim to the database
    print(f"\nSaving {len(claims)} new claims to database...")
    for claim in claims:
        if claim['pro_number']:
            save_claim(claim)
        else:
            print(f"Skipping email - no PRO number found in: {claim['subject']}")

    # Step 5 - show everything in the database
    print("\n--- ALL CLAIMS IN DATABASE ---")
    all_claims = get_all_claims()
    for c in all_claims:
        print(f"ID: {c[0]} | PRO: {c[1]} | Carrier: {c[2]} | Status: {c[4]} | Date: {c[17]}")

if __name__ == '__main__':
    run()