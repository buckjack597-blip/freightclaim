import sqlite3
from datetime import datetime

def log_payment(pro_number, amount_paid):
    # Call this when a carrier sends a check
    # It logs the payment and calculates your 20% fee
    conn = sqlite3.connect('freightclaim.db')
    cursor = conn.cursor()

    our_fee = round(amount_paid * 0.20, 2)

    cursor.execute('''
        UPDATE claims SET
            status = 'Paid',
            recovered_amount = ?,
            check_received_date = ?
        WHERE pro_number = ?
    ''', (
        amount_paid,
        datetime.now().strftime('%Y-%m-%d'),
        pro_number
    ))

    conn.commit()
    conn.close()

    print(f"Payment logged for PRO {pro_number}")
    print(f"Amount recovered: ${amount_paid}")
    print(f"Your 20% fee: ${our_fee}")
    return our_fee


def monthly_summary():
    # Run this at end of month to see what to invoice
    conn = sqlite3.connect('freightclaim.db')
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            COUNT(*) as total_claims,
            COUNT(CASE WHEN status = 'Paid' THEN 1 END) as paid_claims,
            COUNT(CASE WHEN status = 'Filed' THEN 1 END) as filed_claims,
            COUNT(CASE WHEN status = 'Nudging' THEN 1 END) as nudging_claims,
            COUNT(CASE WHEN status = 'Detected' THEN 1 END) as new_claims,
            COALESCE(SUM(recovered_amount), 0) as total_recovered,
            COALESCE(SUM(recovered_amount) * 0.20, 0) as total_fee
        FROM claims
    ''')

    row = cursor.fetchone()
    conn.close()

    print("\n=============================")
    print("   FREIGHTCLAIM MONTHLY SUMMARY")
    print("=============================")
    print(f"Total claims detected:  {row[0]}")
    print(f"Claims filed:           {row[2]}")
    print(f"Claims following up:    {row[3]}")
    print(f"Claims paid:            {row[1]}")
    print(f"New claims:             {row[4]}")
    print(f"-----------------------------")
    print(f"Total recovered:        ${row[5]:,.2f}")
    print(f"Your 20% fee:           ${row[6]:,.2f}")
    print("=============================\n")

    return {
        'total_recovered': row[5],
        'your_fee': row[6],
        'paid_claims': row[1],
        'total_claims': row[0]
    }


def all_claims_report():
    # Shows every single claim and its status
    conn = sqlite3.connect('freightclaim.db')
    cursor = conn.cursor()

    cursor.execute('''
        SELECT
            pro_number,
            carrier,
            status,
            claim_amount,
            recovered_amount,
            filed_date,
            check_received_date
        FROM claims
        ORDER BY created_at DESC
    ''')

    claims = cursor.fetchall()
    conn.close()

    print("\n--- ALL CLAIMS REPORT ---")
    print(f"{'PRO':<15} {'Carrier':<15} {'Status':<12} {'Claimed':<10} {'Recovered':<10}")
    print("-" * 65)

    for c in claims:
        claimed = f"${c[3]}" if c[3] else "TBD"
        recovered = f"${c[4]}" if c[4] else "-"
        print(f"{str(c[0]):<15} {str(c[1]):<15} {str(c[2]):<12} {claimed:<10} {recovered:<10}")


if __name__ == '__main__':
    # Test with a fake payment
    print("Testing payment logger...")
    log_payment('987654321', 450.00)

    # Show full summary
    monthly_summary()

    # Show all claims
    all_claims_report()