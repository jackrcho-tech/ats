from docx import Document
from docx.shared import Inches

class worder(object):
    def __init__(self):
        self._doc = Document()
        
    def add_heading(self, head):
        self._doc.add_heading(head, 0)

    def add_paragraph(self, paragraph):
        self._doc.add_paragraph(paragraph)

    def add_picture(self, pic_path):
        self._doc.add_picture(pic_path, width=Inches(5.5))

    def add_page_break(self):
        self._doc.add_page_break()

    def save(self, file_path):
        self._doc.save(file_path)










