import time
from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QDialog,QLabel,QListWidget,QMessageBox,QPushButton,QVBoxLayout
from .international_news import ATTRIBUTION,TOPICS,InternationalNewsClient
from .storage import get_setting,set_setting


class InternationalNewsDialog(QDialog):
    def __init__(self,runtime,previews,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.previews=previews
        self.client=client or InternationalNewsClient()
        self.future=None
        self.snapshot=None
        self.last_request=None
        self.setWindowTitle("ARGUS · International news coverage")
        self.resize(920,660)
        layout=QVBoxLayout(self)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.topic=QComboBox()
        self.topic.addItems(list(TOPICS))
        self.topic.setCurrentText(get_setting(runtime.config.database,"world_news_topic",next(iter(TOPICS))))
        self.topic.currentTextChanged.connect(self.select_topic)
        layout.addWidget(self.topic)
        self.fetch=QPushButton("Retrieve selected public topic")
        self.fetch.clicked.connect(self.collect)
        layout.addWidget(self.fetch)
        self.rows=QListWidget()
        self.rows.setAccessibleName("News article metadata")
        layout.addWidget(self.rows,1)
        self.open=QPushButton("Review and open original publisher")
        self.open.clicked.connect(self.open_source)
        self.rows.currentRowChanged.connect(lambda i:self.open.setEnabled(self.future is None and i>=0))
        layout.addWidget(self.open)
        attribution=QLabel(ATTRIBUTION)
        attribution.setWordWrap(True)
        layout.addWidget(attribution)
        self.timer=QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.poll)
        self.select_topic(self.topic.currentText())

    def select_topic(self,topic):
        set_setting(self.runtime.config.database,"world_news_topic",topic)
        self.snapshot=self.previews.get(topic)
        self.render()

    def render(self):
        self.rows.clear()
        self.open.setEnabled(False)
        if self.snapshot is None:
            self.status.setText("No retrieved metadata for this topic. Explicit approval required; no article bodies or images fetched.")
            return
        self.status.setText(self.snapshot.summary(compact=True).splitlines()[0]+f" · {len(self.snapshot.headlines)} links · {self.snapshot.omitted} omitted")
        for article in self.snapshot.headlines:
            self.rows.addItem(f"{article.title}\n{article.publisher} · {article.country} · {article.language} · indexed {article.indexed_at}")

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        if self.last_request is not None and time.monotonic()-self.last_request<60:
            self.status.setText("Wait at least 60 seconds between international news lookups.")
            return
        topic=self.topic.currentText()
        if QMessageBox.question(self,"Approve GDELT news lookup",f"Send only the predefined topic '{topic}' to GDELT? No personal records, article bodies or publisher pages are fetched.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        self.last_request=time.monotonic()
        self.snapshot=None
        self.previews.pop(topic,None)
        self.render()
        self.status.setText("Retrieving international coverage metadata…")
        self.topic.setEnabled(False)
        self.fetch.setEnabled(False)
        self.future=self.runtime.tasks.submit(self.client.fetch,topic,approved=True)
        self.timer.start()

    def poll(self):
        if self.future is None or not self.future.done():return
        try:
            self.snapshot=self.future.result()
            self.previews[self.snapshot.topic]=self.snapshot
            self.render()
        except Exception:
            self.status.setText("GDELT unavailable or rate limited; no substitute news displayed.")
        self.future=None
        self.timer.stop()
        self.topic.setEnabled(True)
        self.fetch.setEnabled(True)

    def open_source(self):
        index=self.rows.currentRow()
        if not self.runtime.config.external_allowed() or self.snapshot is None or not 0<=index<len(self.snapshot.headlines):return
        article=self.snapshot.headlines[index]
        if QMessageBox.question(self,"Open independent publisher",f"Open this external publisher URL in your browser? Its content has not been verified by ARGUS.\n\n{article.url}",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            if self.runtime.config.external_allowed():QDesktopServices.openUrl(QUrl(article.url))

    def done(self,result):
        self.timer.stop()
        if self.future is not None:self.future.cancel()
        self.future=None
        super().done(result)
