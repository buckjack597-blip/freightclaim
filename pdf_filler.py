import os
from datetime import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import pdfrw
import io

CARRIER_CLAIM_EMAILS = {
    'XPO':           'ltlccg@xpo.com',
    'Estes':         'claims@estes-express.com',
    'FedEx Freight': 'freight.claims@fedex.com',
    'Old Dominion':  'claims@odfl.com',
    'R+L Carriers':  'claims@rlcarriers.com',
}

# These are the X,Y coordinates on the Estes form
# where each piece of text gets drawn
# X = distance from left, Y = distance from bottom
ESTES_COORDINATES = {
    'contact_name':     (230, 683),
    'filed_date':       (780, 683),
    'shipper_address':  (230, 651),
    'contact_email':    (780, 651),
    'claim_amount':     (460, 619),
    'shipper_name':     (310, 575),
    'consignee_name':   (760, 557),
    'bol_number':       (310, 540),
    'pro_number':       (760, 522),
    'bol_date':         (310, 505),
    'delivery_date':    (760, 505),
    'description':      (310, 453),
    'contact_phone':    (780, 668),
}

def fill_pdf_overlay(template_path, output_path, coordinates, claim_data):
    print(f"Filling PDF using overlay method...")

    # Step 1 - create a new PDF with just the text overlaid
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=letter)
    c.setFont('Helvetica', 9)

    for data_key, (x, y) in coordinates.items():
        value = claim_data.get(data_key, '')
        if value:
            c.drawString(x, y, str(value))
            print(f"  Drew '{data_key}' = '{value}' at ({x}, {y})")

    c.save()
    packet.seek(0)

    # Step 2 - merge the text overlay onto the original PDF
    overlay = pdfrw.PdfReader(packet)
    template = pdfrw.PdfReader(template_path)

    writer = pdfrw.PdfWriter()
    for i, page in enumerate(template.pages):
        if i == 0 and overlay.pages:
            merger = pdfrw.PageMerge(page)
            merger.add(overlay.pages[0]).render()
        writer.addpage(page)

    writer.write(output_path)
    print(f"Saved to: {output_path}")
    return output_path


def generate_claim_packet(claim_data, carrier, template_folder='pdf_templates'):
    carrier_safe = carrier.replace(' ', '_').replace('+', 'plus')
    template_path = f"{template_folder}/{carrier_safe}_claim_form.pdf"

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    pro = claim_data.get('pro_number', 'UNKNOWN')
    output_path = f"filled_claims/{carrier_safe}_{pro}_{timestamp}.pdf"

    os.makedirs('filled_claims', exist_ok=True)
    os.makedirs(template_folder, exist_ok=True)

    if not os.path.exists(template_path):
        print(f"Template not found: {template_path}")
        return None

    if carrier == 'Estes':
        return fill_pdf_overlay(
            template_path,
            output_path,
            ESTES_COORDINATES,
            claim_data
        )

    print(f"No template configured for {carrier} yet")
    return None


def inspect_pdf_fields(pdf_path):
    import pypdf
    reader = pypdf.PdfReader(pdf_path)
    fields = reader.get_fields()
    if not fields:
        print("No fillable fields found")
        return []
    field_names = []
    for name, field in fields.items():
        print(f"  Field: {name}")
        field_names.append(name)
    return field_names


if __name__ == '__main__':
    test = {
        'pro_number':       '123456789',
        'claim_amount':     '450.00',
        'delivery_date':    '2026-04-18',
        'shipper_name':     'ABC Manufacturer',
        'consignee_name':   'Test 3PL Company',
        'description':      'Visible damage to 3 boxes. Corner crush on pallet.',
        'contact_name':     'Jack Smith',
        'contact_phone':    '555-123-4567',
        'contact_email':    'claims.freightclaim@gmail.com',
        'bol_number':       'BOL-987654',
        'shipper_address':  '123 Main St Dallas TX 75001',
        'consignee_address':'456 Warehouse Blvd Dallas TX 75002',
        'bol_date':         '2026-04-15',
        'filed_date':       '2026-04-18'
    }

    result = generate_claim_packet(test, 'Estes')
    print("Output:", result)