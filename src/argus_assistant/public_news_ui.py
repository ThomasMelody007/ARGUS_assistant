from PySide6.QtCore import QTimer,QUrl,Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget,QVBoxLayout,QLabel,QComboBox,QPushButton,QListWidget,QMessageBox
from .public_news import TOPICS,ATTRIBUTION,NewsClient
from .storage import get_setting,set_setting

class NewsPage(QWidget):
    def __init__(self,runtime,previews):
        super().__init__()
        self.runtime=runtime
        self.previews=previews
        self.future=None
        self.snapshot=None
        layout=QVBoxLayout(self)
        self.status=QLabel("Official UK government announcements. No news retrieved; select a topic and approve a lookup.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.topic=QComboBox()
        self.topic.addItems(list(TOPICS))
        self.topic.setCurrentText(get_setting(runtime.config.database,"news_topic",next(iter(TOPICS))))
        self.topic.currentTextChanged.connect(self.choose_topic)
        layout.addWidget(self.topic)
        self.fetch=QPushButton("Collect selected topic")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.rows=QListWidget()
        self.rows.currentRowChanged.connect(lambda i:self.open.setEnabled(self.future is None and 0<=i<self.rows.count()))
        layout.addWidget(self.rows,1)
        self.open=QPushButton("Open selected GOV.UK source")
        self.open.setEnabled(False)
        self.open.clicked.connect(self.open_source)
        layout.addWidget(self.open)
        attribution=QLabel(ATTRIBUTION)
        attribution.setWordWrap(True)
        attribution.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(attribution)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)

    def choose_topic(self,topic):
        set_setting(self.runtime.config.database,"news_topic",topic)
        self.snapshot=self.previews.get(topic)
        self.render()

    def render(self):
        self.rows.clear()
        self.open.setEnabled(False)
        if self.snapshot is None:
            self.status.setText("No cached results for this topic.")
            return
        for row in self.snapshot.headlines:self.rows.addItem(f"{row.timestamp} · {row.title}")
        self.status.setText(self.snapshot.summary(compact=True).split("\n")[0])

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        topic=self.topic.currentText()
        if QMessageBox.question(self,"Approve public news lookup",f"Request the latest official GOV.UK announcements for {topic}? Only the predefined topic is sent; no personal records.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        self.snapshot=None
        self.previews.pop(topic,None)
        self.render()
        self.fetch.setEnabled(False)
        self.topic.setEnabled(False)
        self.status.setText("Collecting official headline metadata…")
        self.future=self.runtime.tasks.submit(NewsClient().fetch,topic,True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            snapshot=self.future.result()
            self.snapshot=snapshot
            self.previews[snapshot.topic]=snapshot
            self.render()
        except Exception:
            self.status.setText("GOV.UK headline preview unavailable; no substitute data.")
        self.future=None
        self.timer.stop()
        self.fetch.setEnabled(True)
        self.topic.setEnabled(True)

    def open_source(self):
        index=self.rows.currentRow()
        if not self.runtime.config.external_allowed() or self.snapshot is None or not 0<=index<len(self.snapshot.headlines):return
        url=self.snapshot.headlines[index].url
        if QMessageBox.question(self,"Open official source",f"Open {url} in the default browser?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl(url))
