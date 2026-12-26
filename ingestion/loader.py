from pypdf import PdfReader

class PdfLoader:

    def __init__(self,file_path:str):

        self.file_path = file_path  


    def load_pdf(self)->list:
        """Loads a PDF and returns a list of dictionaries with page numbers and text."""

        reader = PdfReader(self.file_path)
        whole_page_data = []

        # Loop through every page in the PDF correctly
        for index, page in enumerate(reader.pages):
            text = page.extract_text()
            whole_page_data.append({"page": index + 1, "text": text})

        return whole_page_data
       