"""Read an explicitly selected image, preview and remove metadata by re-encoding."""
from pathlib import Path
from PySide6.QtCore import QBuffer,QByteArray,QIODevice,QSize,Qt,QTimer
from PySide6.QtGui import QImage,QImageReader,QPixmap
from PySide6.QtWidgets import (QCheckBox,QDialog,QFileDialog,QLabel,QLineEdit,
                               QMessageBox,QPlainTextEdit,QPushButton,QVBoxLayout)
from .file_management import _regular_path
from .local_vision import LocalVision,MAX_IMAGE


def prepare_image(path):
    path=_regular_path(Path(path))
    with path.open("rb") as stream:
        raw=stream.read(12*1024*1024+1)
    if len(raw)>12*1024*1024:
        raise ValueError("Selected image exceeds 12 MiB.")
    buffer=QBuffer()
    buffer.setData(QByteArray(raw))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader=QImageReader(buffer)
    reader.setDecideFormatFromContent(True)
    reader.setAutoTransform(True)
    size=reader.size()
    if bytes(reader.format()).lower() not in (b"png",b"jpeg",b"jpg") or not size.isValid() or size.width()*size.height()>24_000_000:
        raise ValueError("Choose a valid PNG or JPEG under 24 megapixels.")
    target=size.scaled(QSize(1600,1600),Qt.AspectRatioMode.KeepAspectRatio)
    if target.width()<size.width() or target.height()<size.height():
        reader.setScaledSize(target)
    image=reader.read()
    if image.isNull():
        raise ValueError("Image could not be decoded.")
    return normalise_image(image)


def normalise_image(image):
    if image.isNull() or image.width()*image.height()>24_000_000:
        raise ValueError("Invalid image dimensions.")
    if max(image.width(),image.height())>1600:
        image=image.scaled(1600,1600,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
    # Paint to a fresh pixel buffer without EXIF/text/colour metadata.
    from PySide6.QtGui import QPainter
    clean=QImage(image.size(),QImage.Format.Format_RGB32)
    clean.fill(Qt.GlobalColor.white)
    painter=QPainter(clean)
    painter.drawImage(0,0,image)
    painter.end()
    output=QBuffer()
    output.open(QIODevice.OpenModeFlag.WriteOnly)
    if not clean.save(output,"PNG"):
        raise ValueError("Image conversion failed.")
    png=bytes(output.data())
    if len(png)>MAX_IMAGE:
        raise ValueError("Prepared image exceeds the inference size limit.")
    return clean,png


class LocalVisionDialog(QDialog):
    def __init__(self,runtime,parent=None,provider=None,camera_enabled=False,camera_allowed=lambda:False):
        super().__init__(parent)
        self.runtime=runtime
        self.provider=provider or LocalVision()
        self.future=self.png=None
        self.camera_dialog=None
        self.camera_button=None
        self.camera_allowed=camera_allowed
        self.setWindowTitle("ARGUS · Local image intelligence")
        self.resize(690,660)
        layout=QVBoxLayout(self)
        self.status=QLabel("Select an image to describe or transcribe visible text with an installed local Ollama vision model. AI transcription can contain errors. Nothing is uploaded by ARGUS.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.choose=QPushButton("Select PNG or JPEG")
        self.choose.clicked.connect(self.select_file)
        layout.addWidget(self.choose)
        if camera_enabled:
            self.camera_button=QPushButton("Capture one approved camera still")
            self.camera_button.clicked.connect(self.select_camera)
            layout.addWidget(self.camera_button)
        self.preview=QLabel("No image selected")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(160)
        layout.addWidget(self.preview)
        self.model=QLineEdit()
        self.model.setPlaceholderText("Installed local vision model ID")
        layout.addWidget(self.model)
        self.question=QLineEdit()
        self.question.setText("Transcribe visible text and describe the image. Flag uncertain details.")
        self.question.setMaxLength(2000)
        layout.addWidget(self.question)
        self.consent=QCheckBox("I have disabled Ollama cloud features")
        layout.addWidget(self.consent)
        self.run=QPushButton("Review and run local image analysis")
        self.run.clicked.connect(self.start)
        layout.addWidget(self.run)
        self.output=QPlainTextEdit()
        self.output.setReadOnly(True)
        layout.addWidget(self.output,1)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def select_file(self):
        path,_=QFileDialog.getOpenFileName(self,"Select local image","","Images (*.png *.jpeg *.jpg)")
        if not path:return
        self.png=None
        self.preview.clear()
        self.output.clear()
        try:
            image,self.png=prepare_image(path)
            self.preview.setPixmap(QPixmap.fromImage(image).scaled(380,200,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
            self.status.setText(f"Prepared {image.width()} × {image.height()} pixels, metadata stripped. Review the preview.")
        except Exception:
            self.status.setText("Image could not be safely prepared. Select a smaller valid PNG or JPEG.")

    def select_camera(self):
        if self.future is not None or self.camera_dialog is not None:return
        try:allowed=self.camera_allowed()
        except Exception:allowed=False
        if not allowed:
            self.status.setText("Camera permission disabled. Enable camera stills in Settings first; image files remain available.")
            return
        from .camera_ui import CameraStillDialog
        dialog=CameraStillDialog(self,allowed=self.camera_allowed)
        self.camera_dialog=dialog
        try:
            if dialog.exec()!=QDialog.DialogCode.Accepted or dialog.image is None:return
            self.png=None
            self.preview.clear()
            self.output.clear()
            try:
                image,self.png=normalise_image(dialog.image)
                self.preview.setPixmap(QPixmap.fromImage(image).scaled(380,200,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
                self.status.setText("Camera off. One still prepared in memory; review before separate local analysis approval.")
            except Exception:
                self.status.setText("Camera off. Captured image could not be prepared.")
        finally:
            dialog.image=None
            self.camera_dialog=None
            dialog.deleteLater()

    def start(self):
        if self.future is not None:return
        model=self.model.text().strip()
        question=self.question.text().strip()
        if not model or not question or not self.png or not self.consent.isChecked():
            self.status.setText("Select an image, enter an installed local vision model and confirm local-only processing.")
            return
        if QMessageBox.question(self,"Approve image analysis","Send the prepared image pixels and question to the local loopback Ollama service? No file path or metadata is sent.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.output.clear()
        self.status.setText("Analysing locally…")
        self.choose.setEnabled(False)
        if self.camera_button is not None:self.camera_button.setEnabled(False)
        self.run.setEnabled(False)
        self.future=self.runtime.tasks.submit(self.provider.analyse,model,self.png,question,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.output.setPlainText(self.future.result())
            self.status.setText("Local model output ready. Verify text and observations against the original.")
        except Exception:
            self.status.setText("Vision model unavailable or image analysis failed. Check the installed model and local Ollama.")
        self.future=None
        self.timer.stop()
        self.choose.setEnabled(True)
        if self.camera_button is not None:self.camera_button.setEnabled(True)
        self.run.setEnabled(True)

    def done(self,result):
        if self.camera_dialog is not None:self.camera_dialog.reject()
        self.png=None
        self.preview.clear()
        self.output.clear()
        self.timer.stop()
        super().done(result)
