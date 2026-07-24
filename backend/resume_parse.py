import os
from PyPDF2 import PdfReader
from docx import Document
import re
def extract_text(filepath):
    extension = os.path.splitext(filepath)[1].lower()
    if extension == ".pdf":
        reader = PdfReader(filepath)
        text = ""
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
        return text
    
    elif extension == ".docx":
        doc = Document(filepath)
        text = ""

        for para in doc.paragraphs:
            text += para.text + "\n"
        return text

    else:
        return ""

def extract_email(text: str):
    match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return match.group(0) if match else None

def extract_phone(text: str):
    match = re.search(r"(\+91[-\s]?)?[6-9]\d{9}", text)
    return match.group(0) if match else None

def extract_name(text: str):
   
    for line in text.splitlines():
        line = line.strip()

        if len(line) > 2:
            return line

    return "Unnamed"