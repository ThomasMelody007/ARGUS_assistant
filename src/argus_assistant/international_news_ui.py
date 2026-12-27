import time
from PySide6.QtCore import Qt,QTimer,QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox,QDialog,QLabel,QListWidget,QMessageBox,QPushButton,QVBoxLayout
from .international_news import ATTRIBUTION,TOPICS,InternationalNewsClient
from .council_news import ATTRIBUTION as COUNCIL_ATTRIBUTION, TOPIC as COUNCIL_TOPIC
from .storage import get_setting,set_setting


class InternationalNewsDialog(QDialog):
    def __init__(self,runtime,previews,parent=None,client=None):
        super().__init__(parent)
        self.runtime=runtime
        self.previews=previews
        self.client=client or InternationalNewsClient()
        self.future=None
        self.snapshot=None
        self.last_request={}
        self.setWindowTitle("ARGUS · International news coverage")
        self.resize(920,660)
        layout=QVBoxLayout(self)
        self.status=QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.topic=QComboBox()
        self.topic.addItems([*TOPICS,COUNCIL_TOPIC])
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
        self.attribution=QLabel(ATTRIBUTION)
        self.attribution.setWordWrap(True)
        layout.addWidget(self.attribution)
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
        self.attribution.setText(COUNCIL_ATTRIBUTION if self.topic.currentText()==COUNCIL_TOPIC else ATTRIBUTION)
        if self.snapshot is None:
            self.status.setText("No retrieved metadata for this topic. Explicit approval required; no article bodies or images fetched.")
            return
        self.status.setText(self.snapshot.summary(compact=True).splitlines()[0]+f" · {len(self.snapshot.headlines)} links · {self.snapshot.omitted} omitted")
        for article in self.snapshot.headlines:
            self.rows.addItem(f"{article.title}\n{article.publisher} · {article.country} · {article.language} · {getattr(self.snapshot, 'timestamp_label', 'indexed')} {article.indexed_at}")

    def collect(self):
        if self.future is not None:return
        if not self.runtime.config.external_allowed():
            self.status.setText("External connections disabled in Settings.")
            return
        topic=self.topic.currentText()
        provider_key="Council" if topic==COUNCIL_TOPIC else "GDELT"
        last=self.last_request.get(provider_key)
        if last is not None and time.monotonic()-last<60:
            self.status.setText("Wait at least 60 seconds between requests to this provider.")
            return
        council=topic==COUNCIL_TOPIC
        provider="EU Council" if council else "GDELT"
        prompt="Retrieve the official Council press-release RSS metadata? No personal data is sent." if council else f"Send only the predefined topic '{topic}' to GDELT? No personal records, article bodies or publisher pages are fetched."
        if QMessageBox.question(self,f"Approve {provider} news lookup",prompt,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        if not self.runtime.config.external_allowed():return
        self.last_request[provider_key]=time.monotonic()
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
            self.status.setText(("EU Council releases" if self.topic.currentText()==COUNCIL_TOPIC else "GDELT")+" unavailable or rate limited; no substitute news displayed.")
        self.future=None
        self.timer.stop()
        self.topic.setEnabled(True)
        self.fetch.setEnabled(True)

    def open_source(self):
        index=self.rows.currentRow()
        if not self.runtime.config.external_allowed() or self.snapshot is None or not 0<=index<len(self.snapshot.headlines):return
        article=self.snapshot.headlines[index]
        if QMessageBox.question(self,"Open original source",f"Open this external source URL in your browser? Its content has not been verified by ARGUS.\n\n{article.url}",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            if self.runtime.config.external_allowed():QDesktopServices.openUrl(QUrl(article.url))

    def done(self,result):
        self.timer.stop()
        if self.future is not None:self.future.cancel()
        self.future=None
        super().done(result)
