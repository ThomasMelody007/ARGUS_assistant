from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar, QPushButton, QFileDialog
from .hardware import detect_hardware, recommend_size, GIB
from .system_monitor import Sampler, health_report
from pathlib import Path

class SystemPage(QWidget):
    def __init__(self, runtime):
        super().__init__()
        self.runtime = runtime
        self.sampler = Sampler()
        self.future = None
        self.report_data = None
        self.sample = None
        layout = QVBoxLayout(self)
        self.cpu = QProgressBar()
        self.ram = QProgressBar()
        self.disk = QProgressBar()
        for title, bar in [("CPU usage", self.cpu), ("Memory usage", self.ram), ("System storage", self.disk)]:
            layout.addWidget(QLabel(title))
            bar.setRange(0, 100)
            layout.addWidget(bar)
        self.detail = QLabel("Waiting for live readings")
        layout.addWidget(self.detail)
        self.hardware = QLabel("Hardware detection has not been requested.")
        self.hardware.setWordWrap(True)
        self.hardware.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.hardware)
        self.refresh = QPushButton("Detect hardware and recommend model")
        self.refresh.clicked.connect(self.detect)
        layout.addWidget(self.refresh)
        self.export=QPushButton("Export system snapshot")
        self.export.setEnabled(False)
        self.export.clicked.connect(self.export_report)
        layout.addWidget(self.export)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_sample)
        self.timer.start(1000)
        self.refresh_sample()

    def export_report(self):
        if self.report_data is None or self.sample is None:
            return
        path,_=QFileDialog.getSaveFileName(self,"Save system snapshot","ARGUS-system.txt","Text (*.txt)")
        if path:
            try:
                with Path(path).open("x",encoding="utf-8") as stream:
                    stream.write(health_report(self.sample,self.report_data))
                self.detail.setText("System snapshot saved as plaintext.")
            except OSError:
                self.detail.setText("Select a new filename. Existing files are not overwritten.")

    def detect(self):
        if self.future is not None:
            return
        self.refresh.setEnabled(False)
        self.hardware.setText("Detecting hardware…")
        self.future = self.runtime.tasks.submit(detect_hardware)

    def refresh_sample(self):
        try:
            sample = self.sampler.sample()
            self.sample = sample
            for bar, value in [(self.cpu,sample.cpu_percent),(self.ram,sample.memory_percent),(self.disk,sample.disk_percent)]:
                bar.setValue(round(value))
            network = ("Network rate unavailable" if sample.sent_per_second is None else
                       f"Network upload {sample.sent_per_second/1024:.1f} KiB/s · download {sample.received_per_second/1024:.1f} KiB/s")
            self.detail.setText(f"RAM {sample.memory_used/GIB:.1f}/{sample.memory_total/GIB:.1f} GiB · disk free {sample.disk_free/GIB:.1f} GiB\n{network}")
        except (OSError, RuntimeError):
            self.detail.setText("System statistics unavailable.")
        if self.future is not None and self.future.done():
            try:
                hw = self.future.result()
                self.report_data = hw
                self.export.setEnabled(True)
                gpu_info = "\n".join(f"{g.name} · {g.vram_mib/1024:.1f} GiB dedicated VRAM · free {str(g.free_mib)+' MiB' if g.free_mib is not None else 'unavailable'} · {g.source} · usage {g.usage_percent if g.usage_percent is not None else 'unavailable'} · temperature {g.temperature_c if g.temperature_c is not None else 'unavailable'}" for g in hw.gpus)
                self.hardware.setText(f"{hw.cpu} · {hw.logical_cores} logical cores\nRAM {hw.ram_bytes/GIB:.1f} GiB\n{gpu_info or 'No hardware GPU inventory available.'}\nModel guidance: {recommend_size(hw)}\nGPU runtime compatibility is not verified; shared memory is not counted as dedicated VRAM.")
            except Exception:
                self.hardware.setText("Could not detect hardware.")
            self.future = None
            self.refresh.setEnabled(True)
