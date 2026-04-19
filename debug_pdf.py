import pdfrw

template = pdfrw.PdfReader('pdf_templates/Estes_claim_form.pdf')

for page in template.pages:
    annotations = page.get('/Annots')
    if not annotations:
        continue
    for annotation in annotations:
        if annotation.get('/Subtype') == '/Widget':
            field = annotation.get('/T')
            val = annotation.get('/V')
            if field:
                clean = str(field).strip('()')
                print(f'Field: {clean} | Value: {val}')