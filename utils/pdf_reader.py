from PyPDF2 import PdfReader

def extract_pdf_text(filepath):

    reader = PdfReader(filepath)

    text = ""

    for page in reader.pages:
        text += page.extract_text() + "\n"

    return text
