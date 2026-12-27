import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtGui import QImage,QColor
from PySide6.QtWidgets import QApplication
from argus_assistant.local_vision_ui import prepare_image

def test_image_normalisation_and_metadata(tmp_path):
    app=QApplication.instance() or QApplication([])
    source=QImage(1800,1000,QImage.Format.Format_RGB32)
    source.fill(QColor("#123456"))
    source.setText("Private","example metadata")
    path=tmp_path/"source.png"
    assert source.save(str(path))
    converted,payload=prepare_image(path)
    assert converted.width()==1600
    assert converted.height()<1000
    assert not converted.textKeys()
    assert b"example metadata" not in payload
    assert payload.startswith(b"\x89PNG")
