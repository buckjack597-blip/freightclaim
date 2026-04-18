import pdfrw
from datetime import datetime

# Each carrier has a different PDF form with different field names
# This maps our data to the correct field name in each carrier's PDF
CARRIER_FIELD_MAPS = {
    'XPO': {
        'pro_number':     'PRO_Number',
        'claim_amount':   'Claim_Amount',
        'delivery_date':  'Delivery_Date',
        'shipper_name':   'Shipper_Name',
        'consignee_name': 'Consignee_Name',
        'description':    'Damage_Description',
        'contact_name':   'Contact_Name',
        'contact_phone':  'Contact_Phone',
        'contact_email':  'Contact_Email',
    },
    'Estes': {
    'pro_number':       'freight bill number',
    'claim_amount':     'claim amount',
    'delivery_date':    'freight bill date',
    'shipper_name':     'shipper name',
    'consignee_name':   'consignee name',
    'description':      'item info 1',
    'contact_name':     'claimant',
    'contact_phone':    'reference number',
    'contact_email':    'email',
    'bol_number':       'BOL number',
    'shipper_address':  'shipper address',
    'consignee_address':'consignee address',
    'bol_date':         'BOL date',
    'filed_date':       'date filed',
},
    'FedEx Freight': {
        'pro_number':     'tracking_number',
        'claim_amount':   'claim_amount',
        'delivery_date':  'delivery_date',
        'shipper_name':   'shipper_name',
        'consignee_name': 'consignee_name',
        'description':    'damage_description',
        'contact_name':   'contact_name',
        'contact_phone':  'contact_phone',
        'contact_email':  'contact_email',
    },
    'Old Dominion': {
        'pro_number':     'PRO',
        'claim_amount':   'Amount',
        'delivery_date':  'Date',
        'shipper_name':   'Shipper',
        'consignee_name': 'Consignee',
        'description':    'Description',
        'contact_name':   'Name',
        'contact_phone':  'Phone',
        'contact_email':  'Email',
    },
    'R+L Carriers': {
        'pro_number':     'pro_no',
        'claim_amount':   'amount',
        'delivery_date':  'del_date',
        'shipper_name':   'shipper',
        'consignee_name': 'consignee',
        'description':    'description',
        'contact_name':   'name',
        'contact_phone':  'phone',
        'contact_email':  'email',
    }
}

# Where to email completed claims for each carrier
CARRIER_CLAIM_EMAILS = {
    'XPO':           'claims@xpo.com',
    'Estes':         'claims@estes-express.com',
    'FedEx Freight': 'freight.claims@fedex.com',
    'Old Dominion':  'claims@odfl.com',
    'R+L Carriers':  'claims@rlcarriers.com',
}

ANNOTATION_KEY = '/V'
SUBTYPE_KEY    = '/Subtype'
WIDGET         = '/Widget'

def fill_pdf(template_path, output_path, carrier, claim_data):
    # This opens a blank carrier PDF and fills in all the fields
    # template_path = the blank PDF form
    # output_path   = where to save the filled PDF
    # carrier       = which carrier so we use the right field names
    # claim_data    = dictionary of all the claim info

    print(f"Filling PDF for {carrier} claim...")
    print(f"Template: {template_path}")

    template = pdfrw.PdfReader(template_path)
    field_map = CARRIER_FIELD_MAPS.get(carrier, {})

    # Loop through every page of the PDF
    for page in template.pages:
        annotations = page.get('/Annots')
        if not annotations:
            continue

        # Loop through every field on the page
        for annotation in annotations:
            if annotation.get(SUBTYPE_KEY) == WIDGET:
                field_name = annotation.get('/T')
                if not field_name:
                    continue

                # Clean up the field name
                field_name = str(field_name).strip('()')

                # Find which of our data matches this field
                for our_key, carrier_field in field_map.items():
                    if carrier_field == field_name:
                        value = claim_data.get(our_key, '')
                        if value:
                            annotation.update(
                                pdfrw.PdfDict(
                                    V=str(value),
                                    AP=''
                                )
                            )
                            print(f"  Filled field '{field_name}' with '{value}'")

    # Save the filled PDF
    pdfrw.PdfWriter().write(output_path, template)
    print(f"Saved filled PDF to: {output_path}")
    return output_path


def inspect_pdf_fields(pdf_path):
    # This is a helper tool - run it on a carrier PDF
    # to see ALL the field names inside it
    # You need this to build the field maps above accurately
    print(f"Fields found in {pdf_path}:")
    print("---")

    template = pdfrw.PdfReader(pdf_path)
    fields_found = []

    for page in template.pages:
        annotations = page.get('/Annots')
        if not annotations:
            continue
        for annotation in annotations:
            if annotation.get(SUBTYPE_KEY) == WIDGET:
                field_name = annotation.get('/T')
                if field_name:
                    clean_name = str(field_name).strip('()')
                    fields_found.append(clean_name)
                    print(f"  Field: {clean_name}")

    if not fields_found:
        print("No fillable fields found - PDF may not be a form")

    return fields_found


def generate_claim_packet(claim_data, carrier, template_folder='pdf_templates'):
    # This is the main function you call
    # It finds the right template and fills it out
    carrier_safe = carrier.replace(' ', '_').replace('+', 'plus')
    template_path = f"{template_folder}/{carrier_safe}_claim_form.pdf"
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    pro = claim_data.get('pro_number', 'UNKNOWN')
    output_path = f"filled_claims/{carrier_safe}_{pro}_{timestamp}.pdf"

    # Make sure output folder exists
    import os
    os.makedirs('filled_claims', exist_ok=True)
    os.makedirs(template_folder, exist_ok=True)

    if not os.path.exists(template_path):
        print(f"Template not found: {template_path}")
        print(f"Download the {carrier} claim form PDF and save it there.")
        return None

    return fill_pdf(template_path, output_path, carrier, claim_data)


if __name__ == '__main__':
    # Test data - same fake claim we used before
    test_claim = {
        'pro_number':     '123456789',
        'claim_amount':   '450.00',
        'delivery_date':  '2026-04-18',
        'shipper_name':   'ABC Manufacturer',
        'consignee_name': 'Your Customer 3PL',
        'description':    'Visible damage to 3 boxes on pallet. Corner crush and puncture on box 2.',
        'contact_name':   'Jack Smith',
        'contact_phone':  '555-123-4567',
        'contact_email':  'claims.freightclaim@gmail.com',
    }

    print("FreightClaim PDF Filler")
    print("======================")
    print(f"Carrier claim emails:")
    for carrier, email in CARRIER_CLAIM_EMAILS.items():
        print(f"  {carrier}: {email}")

    print("\nTo fill a real PDF:")
    print("1. Download the XPO claim form from xpo.com")
    print("2. Save it to pdf_templates/XPO_claim_form.pdf")
    print("3. Run: python pdf_filler.py")
    print("\nTo inspect field names in any PDF:")
    print("  from pdf_filler import inspect_pdf_fields")
    print("  inspect_pdf_fields('your_form.pdf')")