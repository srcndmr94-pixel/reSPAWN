from __future__ import annotations

from datetime import datetime
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFrame,
    QProgressBar,QTableWidget,QTableWidgetItem,QMessageBox,QTextEdit,
    QHeaderView,QStackedWidget,QListWidget,QListWidgetItem,QComboBox,QGridLayout
)
from .monitor import get_snapshot, top_processes, running_games
from .optimizer import cleanup_user_temp
from .presentmon import PresentMonCapture

STYLE = """
QMainWindow,QWidget{background:#0b0c0f;color:#f1f1f3;font-family:Segoe UI}
QFrame#Card{background:#141518;border:1px solid #292b30;border-radius:10px}
QFrame#Sidebar{background:#101114;border:0;border-right:1px solid #24262b}
QLabel#Brand{color:#f04b42;font-size:27px;font-weight:900}
QLabel#Muted{color:#8e929b;font-size:11px}
QLabel#Metric{font-size:27px;font-weight:800;color:#f5f5f5}
QLabel#Section{font-size:15px;font-weight:700;color:#f5f5f5}
QPushButton{background:#24262b;color:#f4f4f4;border:1px solid #383a40;border-radius:7px;padding:10px 13px;font-weight:650}
QPushButton:hover{border-color:#ed5148;background:#302326}
QPushButton#Red{background:#8f2926;border:1px solid #c4483e}
QPushButton#Green{background:#183d2a;border:1px solid #34794d}
QPushButton#Purple{background:#30204d;border:1px solid #6942a3}
QListWidget{background:transparent;border:0;color:#a9abb1;outline:0}
QListWidget::item{padding:13px 5px;margin:3px 0;border-radius:7px;text-align:center}
QListWidget::item:selected{background:#33201f;color:#ff665b}
QProgressBar{background:#25272c;border:0;border-radius:5px;height:8px}
QProgressBar::chunk{background:#e7473f;border-radius:5px}
QTableWidget{background:#14161a;alternate-background-color:#1b1d22;gridline-color:#2d3036;border:1px solid #303238}
QHeaderView::section{background:#202228;color:#bfc1c7;padding:7px;border:0}
QComboBox,QTextEdit{background:#17191e;border:1px solid #353840;border-radius:6px;padding:7px;color:#eee}
"""

class Tile(QFrame):
    def __init__(self,title,unit=""):
        super().__init__(); self.setObjectName("Card"); self.unit=unit
        lay=QVBoxLayout(self); lay.setContentsMargins(13,11,13,11); lay.setSpacing(5)
        self.heading=QLabel(title); self.heading.setObjectName("Muted")
        self.value=QLabel("--"); self.value.setObjectName("Metric")
        self.detail=QLabel("Veri bekleniyor"); self.detail.setObjectName("Muted")
        self.bar=QProgressBar(); self.bar.setRange(0,100); self.bar.setTextVisible(False)
        lay.addWidget(self.heading); lay.addWidget(self.value); lay.addWidget(self.bar); lay.addWidget(self.detail)
    def set_value(self,value,detail="",unit=None):
        if value is None:
            self.value.setText("N/A"); self.bar.setValue(0); self.detail.setText(detail or "Sensör verisi yok")
        else:
            self.value.setText(f"{value:.1f}{self.unit if unit is None else unit}")
            self.bar.setValue(max(0,min(100,int(value)))); self.detail.setText(detail)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("reSPAWN | Performance Suite")
        self.resize(1500,940); self.setMinimumSize(1180,760); self.setStyleSheet(STYLE)
        self.capture=PresentMonCapture(); self._build()
        self.timer=QTimer(self); self.timer.timeout.connect(self.refresh); self.timer.start(1000)
        self.refresh(); self.log("reSPAWN başlatıldı. FPS için PresentMon gerekir.")
    def _build(self):
        root=QWidget(); self.setCentralWidget(root); outer=QHBoxLayout(root); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side=QFrame(); side.setObjectName("Sidebar"); side.setFixedWidth(78); sl=QVBoxLayout(side); sl.setContentsMargins(8,16,8,12)
        mark=QLabel("R"); mark.setAlignment(Qt.AlignCenter); mark.setStyleSheet("font-size:34px;font-weight:900;color:white"); sl.addWidget(mark)
        self.nav=QListWidget(); self.nav.setFixedWidth(62)
        for item in ["⌂\nHome","⚒\nOptimize","◇\nClean","◴\nBenchmark","⚙\nSettings"]: self.nav.addItem(QListWidgetItem(item))
        self.nav.setCurrentRow(0); sl.addWidget(self.nav,1); outer.addWidget(side)
        self.pages=QStackedWidget(); outer.addWidget(self.pages,1)
        self.pages.addWidget(self.home()); self.pages.addWidget(self.optimize_page()); self.pages.addWidget(self.clean_page()); self.pages.addWidget(self.benchmark_page()); self.pages.addWidget(self.settings_page())
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
    def page(self,title,subtitle=""):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(22,18,22,18); l.setSpacing(12)
        h=QLabel(title); h.setStyleSheet("font-size:22px;font-weight:750"); l.addWidget(h)
        if subtitle:
            s=QLabel(subtitle); s.setObjectName("Muted"); l.addWidget(s)
        return w,l
    def home(self):
        w,l=self.page("Welcome back!","reSPAWN  •  WINDOWS PERFORMANCE & OPTIMIZATION")
        top=QHBoxLayout()
        self.bench_tile=Tile("LAST BENCHMARK RESULT"," CRP"); self.score_tile=Tile("OPTIMIZATION STATUS"); self.cleanup_tile=Tile("LAST CLEANUP")
        for t in (self.bench_tile,self.score_tile,self.cleanup_tile): top.addWidget(t)
        self.bench_tile.value.setText("—"); self.bench_tile.detail.setText("Henüz benchmark yapılmadı")
        self.score_tile.value.setText("READY"); self.score_tile.detail.setText("Sistem analizi bekleniyor")
        self.cleanup_tile.value.setText("—"); self.cleanup_tile.detail.setText("Henüz temizlik yapılmadı")
        self.bench_button=QPushButton("◴  BENCHMARK"); self.bench_button.setObjectName("Red"); self.bench_button.clicked.connect(lambda:self.nav.setCurrentRow(3))
        self.optimize_button=QPushButton("⚡  OPTIMIZE"); self.optimize_button.setObjectName("Green"); self.optimize_button.clicked.connect(lambda:self.nav.setCurrentRow(1))
        self.scan_button=QPushButton("⌕  SCAN"); self.scan_button.setObjectName("Purple"); self.scan_button.clicked.connect(self.scan_system)
        for tile,button in zip((self.bench_tile,self.score_tile,self.cleanup_tile),(self.bench_button,self.optimize_button,self.scan_button)):
            tile.layout().addWidget(button)
        l.addLayout(top)
        mid=QHBoxLayout()
        notifications=QFrame(); notifications.setObjectName("Card"); nl=QVBoxLayout(notifications)
        nl.addWidget(QLabel("NOTIFICATION CENTRE",objectName="Section"))
        self.notifications=QTextEdit(); self.notifications.setReadOnly(True); self.notifications.setMinimumHeight(270)
        self.notifications.setPlainText("System monitoring active.\n\nFPS telemetry: PresentMon setup required.\n\nHardware alerts will appear here when detected.")
        nl.addWidget(self.notifications); mid.addWidget(notifications,5)
        temps=QFrame(); temps.setObjectName("Card"); tl=QVBoxLayout(temps); tl.addWidget(QLabel("LIVE HARDWARE",objectName="Section"))
        self.cpu_temp=Tile("CPU TEMPERATURE"," °C"); self.gpu_temp=Tile("GPU TEMPERATURE"," °C")
        tl.addWidget(self.cpu_temp); tl.addWidget(self.gpu_temp); mid.addWidget(temps,3)
        potential=QFrame(); potential.setObjectName("Card"); pl=QVBoxLayout(potential)
        pl.addWidget(QLabel("POTENTIAL FOR HIGHER FPS",objectName="Section"))
        pl.addWidget(QLabel("Performance suggestions based on detected hardware. No registry or BIOS changes are made automatically.",objectName="Muted"))
        self.suggestions=QTextEdit(); self.suggestions.setReadOnly(True); self.suggestions.setPlainText("• Scan your system to review hardware status.\n• Close unnecessary background apps before gaming.\n• Keep GPU drivers up to date.")
        pl.addWidget(self.suggestions); mid.addWidget(potential,4)
        l.addLayout(mid,1)
        hardware=QHBoxLayout()
        self.cpu_tile=Tile("CPU"); self.gpu_tile=Tile("GPU"); self.ram_tile=Tile("RAM"); self.disk_tile=Tile("SYSTEM DRIVE")
        for t in (self.cpu_tile,self.gpu_tile,self.ram_tile,self.disk_tile): hardware.addWidget(t)
        l.addLayout(hardware); return w
    def optimize_page(self):
        w,l=self.page("Optimize","Safe, reversible recommendations. No hidden tweaks or automatic registry edits.")
        self.game_combo=QComboBox(); l.addWidget(self.game_combo)
        scan=QPushButton("SCAN RUNNING GAMES"); scan.clicked.connect(self.detect_games); l.addWidget(scan)
        self.optimize_info=QTextEdit(); self.optimize_info.setReadOnly(True); self.optimize_info.setPlainText("Select a running game to inspect its resource usage. Optimization actions will only be enabled after a measured recommendation is available.")
        l.addWidget(self.optimize_info); return w
    def clean_page(self):
        w,l=self.page("Clean","Review temporary files before removing them.")
        desc=QLabel("Only files older than 24 hours in the current user's temporary directory are eligible. Locked files are skipped.")
        desc.setWordWrap(True); desc.setObjectName("Muted"); l.addWidget(desc)
        btn=QPushButton("SCAN & CLEAN TEMP FILES"); btn.setObjectName("Purple"); btn.clicked.connect(self.run_cleanup); l.addWidget(btn)
        self.clean_info=QLabel("No cleanup has been run in this session."); l.addWidget(self.clean_info); l.addStretch(); return w
    def benchmark_page(self):
        w,l=self.page("Benchmark","A reproducible benchmark must measure actual workload results.")
        l.addWidget(QLabel("CPU / GPU benchmark execution will be added as a separate tested module. No synthetic score is displayed."))
        l.addStretch(); return w
    def settings_page(self):
        w,l=self.page("Settings","Telemetry and application configuration.")
        l.addWidget(QLabel("FPS provider: PresentMon (external executable required)"))
        l.addWidget(QLabel("Place PresentMon.exe in tools/PresentMon.exe."))
        l.addWidget(QLabel("Unavailable sensors and latency values are shown as N/A, never estimated."))
        l.addStretch(); return w
    def log(self,msg):
        if hasattr(self,"notifications"): self.notifications.append(f"[{datetime.now():%H:%M:%S}] {msg}")
    def scan_system(self):
        self.refresh(); self.log("System scan completed.")
    def detect_games(self):
        self.game_combo.clear()
        for name,pid,mem in running_games(): self.game_combo.addItem(f"{name}  | PID {pid} | {mem:.0f} MB",name)
        if not self.game_combo.count(): self.game_combo.addItem("No running processes detected",None)
    def refresh(self):
        try:
            d=get_snapshot()
            self.cpu_tile.set_value(d.cpu_percent,"CPU utilization","%")
            self.gpu_tile.set_value(d.gpu_percent,d.gpu_name,"%")
            self.ram_tile.set_value(d.memory_percent,f"{d.memory_used_gb:.1f} / {d.memory_total_gb:.1f} GB","%")
            self.disk_tile.set_value(d.disk_percent,f"{d.disk_used_gb:.1f} / {d.disk_total_gb:.1f} GB","%")
            self.gpu_temp.set_value(d.gpu_temp_c,"GPU sensor"," °C")
            # CPU temperature is not guessed; it remains N/A unless a supported sensor is added.
            self.cpu_temp.set_value(None,"CPU temperature sensor not configured")
            if d.gpu_temp_c is not None: self.notifications.setToolTip(f"GPU temperature: {d.gpu_temp_c:.0f} °C")
            metrics=self.capture.poll()
            if metrics.get("fps") is not None:
                self.bench_tile.value.setText(f"{metrics['fps']:.0f} FPS")
                self.bench_tile.detail.setText("Live PresentMon reading")
        except Exception as exc:
            self.log(f"Monitoring error: {exc}")
    def run_cleanup(self):
        answer=QMessageBox.question(self,"Confirm cleanup","Delete files older than 24 hours from your user temp folder?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes: return
        try:
            result=cleanup_user_temp(24)
            msg=f"{result.removed} files removed; {result.reclaimed_bytes/(1024**2):.1f} MB reclaimed; {result.skipped} skipped."
            self.clean_info.setText(msg); self.cleanup_tile.value.setText("JUST NOW"); self.cleanup_tile.detail.setText(msg)
            self.log(msg); QMessageBox.information(self,"Cleanup complete",msg)
        except Exception as exc: QMessageBox.critical(self,"Cleanup error",str(exc))
    def closeEvent(self,event):
        self.capture.stop(); super().closeEvent(event)
