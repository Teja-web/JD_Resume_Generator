import os
from docx import Document
from PyPDF2 import PdfReader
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
        

       
        full_text = []

        for para in doc.paragraphs:
            if para.text.strip(): 
                full_text.append(para.text)

        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
                if row_text: 
                    full_text.append(" ".join(row_text))

        text=full_text
        return "\n".join(text)
    else:
        return ""
