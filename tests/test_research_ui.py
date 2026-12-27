import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication,QMessageBox,QFileDialog,QInputDialog
from argus_assistant.config import Config
from argus_assistant.runtime import Runtime
from argus_assistant.research import Passage
from argus_assistant.research_ui import ResearchPage


def test_document_summary_reviewed_handoff(tmp_path,monkeypatch):
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path))
    prompts=[]
    page=ResearchPage(runtime,prompts.append)
    try:
        page.passages=[Passage('example.txt','line 1','Original research text')]
        page.query.setText('research')
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.No)
        page.summarise()
        assert prompts==[]
        monkeypatch.setattr(QMessageBox,'question',lambda *args:QMessageBox.StandardButton.Yes)
        page.summarise()
        assert len(prompts)==1
        assert 'example.txt · line 1' in prompts[0]
        assert 'Original research text' in prompts[0]
    finally:
        page.close()
        runtime.close()

def test_actual_pdf_docx_xlsx_desktop_evidence(tmp_path,monkeypatch):
    from docx import Document
    from openpyxl import Workbook
    from pypdf import PdfWriter
    from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
    app=QApplication.instance() or QApplication([])
    runtime=Runtime.start(Config(tmp_path/"app"))
    doc=Document()
    doc.add_paragraph("Word evidence")
    doc.save(tmp_path/"source.docx")
    sheet=Workbook()
    sheet.active.append(["Excel evidence",42])
    sheet.save(tmp_path/"source.xlsx")
    writer=PdfWriter()
    pdf=writer.add_blank_page(width=612,height=792)
    font=DictionaryObject({NameObject("/Type"):NameObject("/Font"),NameObject("/Subtype"):NameObject("/Type1"),NameObject("/BaseFont"):NameObject("/Helvetica")})
    pdf[NameObject("/Resources")]=DictionaryObject({NameObject("/Font"):DictionaryObject({NameObject("/F1"):font})})
    stream=DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 72 700 Td (PDF evidence) Tj ET")
    pdf[NameObject("/Contents")]=stream
    writer.write(tmp_path/"source.pdf")
    page=ResearchPage(runtime,lambda prompt:None)
    try:
        files=[str(tmp_path/f"source.{suffix}") for suffix in ("pdf","docx","xlsx")]
        monkeypatch.setattr(QFileDialog,"getOpenFileNames",lambda *args:(files,""))
        page.select()
        page.future.result(timeout=10)
        page.poll()
        assert "0 file(s) unavailable" in page.status.text()
        page.query.setText("evidence")
        page.report()
        result=page.results.toPlainText()
        for expected in ("PDF evidence","Word evidence","Excel evidence","[page 1]","[paragraph 1]","[Sheet, row 1]"):
            assert expected in result
        monkeypatch.setattr(QInputDialog,"getInt",lambda *args:(365,True))
        page.review_dates()
        result=page.results.toPlainText()
        assert "threshold 365 days" in result
        assert "SHA-256 of extracted input" in result
        assert "not publication date" in result
        assert all(f"source.{suffix}" in result for suffix in ("pdf","docx","xlsx"))
    finally:
        page.timer.stop()
        page.close()
        runtime.close()
