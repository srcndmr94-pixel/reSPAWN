from __future__ import annotations

import platform
from datetime import datetime
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QProgressBar, QTableWidget, QTableWidgetItem, QMessageBox,
    QTextEdit, QHeaderView, QStackedWidget, QListWidget, QListWidgetItem,
    QComboBox, QGridLayout
)
from .monitor import get_snapshot, top_processes, running_games
from .optimizer import cleanup_user_temp
from .presentmon import PresentMonCapture

STYLE = """
QMainWindow, QWidget { background:#090b10; color:#f1f3f7; font-family:Segoe UI; }
QFrame#Card { background:#131823; border:1px solid #283142; border-radius:12px; }
QLabel#Muted { color:#929bad; }
QLabel#Metric { color:#fff; font-size:30px; font-weight:800; }
QLabel#Hero { color:#ff4655; font-size:34px; font-weight:900; }
QPushButton { background:#e3313d; color:white; border:0; border-radius:8px; padding:10px 14px; font-weight:700; }
QPushButton:hover { background:#ff4655; }
QPushButton:disabled { background:#454b56; color:#aab0ba; }
QListWidget { background:#0d1119; border:0; color:#b9c2d0; padding:8px; }
QListWidget::item { padding:14px 12px; border-radius:7px; }
QListWidget::item:selected { background:#35191f; color:#ff5965; }
QProgressBar { background:#252d3a; border:0; border-radius:5px; height:9px; }
QProgressBar::chunk { background:#e3313d; border-radius:5px; }
QTableWidget { background:#10151f; alternate-background-color:#171e2a; gridline-color:#283142; border:1px solid #283142; border-radius:8px; }
QHeaderView::section { background:#1b2330; color:#b8c1ce; padding:8px; border:0; }
QTextEdit,QComboBox { background:#10151f; border:1px solid #283142; border-radius:7px; padding:8px; color:#f1f3f7; }
"""

class MetricCard(QFrame):
    def __init__(self, title: str, unit: str = "%"):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        self.title = QLabel(title); self.title.setObjectName("Muted")
        self.value = QLabel("--"); self.value.setObjectName("Metric")
        self.detail = QLabel("Veri bekleniyor"); self.detail.setObjectName("Muted")
        self.bar = QProgressBar(); self.bar.setRange(0, 100); self.bar.setTextVisible(False)
        self.unit = unit
        for widget in (self.title, self.value, self.bar, self.detail):
            layout.addWidget(widget)

    def set_value(self, value: float | None, detail: str = "", unit: str | None = None):
        if value is None:
            self.value.setText("N/A"); self.bar.setValue(0); self.detail.setText(detail or "Veri mevcut değil")
        else:
            self.value.setText(f"{value:.1f}{unit if unit is not None else self.unit}")
            self.bar.setValue(max(0, min(100, int(value))))
            self.detail.setText(detail)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("reSPAWN | Gaming Performance Suite")
        self.resize(1440, 900); self.setMinimumSize(1120, 720); self.setStyleSheet(STYLE)
        self.capture = PresentMonCapture()
        self._build_ui()
        self.timer = QTimer(self); self.timer.timeout.connect(self.refresh); self.timer.start(1000)
        self.refresh()
        self.add_log("reSPAWN 0.2 başlatıldı. FPS için PresentMon ETW ölçümü kullanılır.")

    def _card(self, title: str, unit: str = "%") -> MetricCard:
        return MetricCard(title, unit)

    def _build_ui(self):
        central = QWidget(); self.setCentralWidget(central)
        outer = QHBoxLayout(central); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        sidebar = QFrame(); sidebar.setFixedWidth(225); sidebar.setStyleSheet("background:#0d1119;border-right:1px solid #252d3a;")
        side = QVBoxLayout(sidebar); side.setContentsMargins(16,24,16,16)
        logo = QLabel("reSPAWN"); logo.setObjectName("Hero"); side.addWidget(logo)
        tag = QLabel("GAMING PERFORMANCE SUITE"); tag.setObjectName("Muted"); side.addWidget(tag)
        self.nav = QListWidget()
        for label in ("Genel Bakış","Oyun Performansı","Donanım İzleme","Optimizasyon","Ayarlar"):
            self.nav.addItem(QListWidgetItem(label))
        self.nav.setCurrentRow(0); side.addWidget(self.nav,1)
        foot = QLabel("WINDOWS 10 / 11\nBLACK • RED EDITION"); foot.setObjectName("Muted"); side.addWidget(foot)
        outer.addWidget(sidebar)
        self.pages = QStackedWidget(); outer.addWidget(self.pages,1)
        self.pages.addWidget(self._dashboard_page())
        self.pages.addWidget(self._game_page())
        self.pages.addWidget(self._hardware_page())
        self.pages.addWidget(self._optimizer_page())
        self.pages.addWidget(self._settings_page())
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)

    def _page(self, title: str, subtitle: str):
        page=QWidget(); layout=QVBoxLayout(page); layout.setContentsMargins(28,24,28,24); layout.setSpacing(16)
        heading=QLabel(title); heading.setStyleSheet("font-size:25px;font-weight:800;")
        sub=QLabel(subtitle); sub.setObjectName("Muted")
        layout.addWidget(heading); layout.addWidget(sub)
        return page,layout

    def _dashboard_page(self):
        page,layout=self._page("Genel Bakış","Canlı sistem durumu ve aktif oyun performansı.")
        self.status=QLabel("● SİSTEM İZLENİYOR"); self.status.setStyleSheet("color:#65d69a;font-weight:700;"); layout.addWidget(self.status)
        row=QHBoxLayout()
        self.fps=self._card("ANLIK FPS"," FPS"); self.avgfps=self._card("ORTALAMA FPS"," FPS"); self.lowfps=self._card("%1 LOW"," FPS")
        for card in (self.fps,self.avgfps,self.lowfps): row.addWidget(card)
        layout.addLayout(row)
        row2=QHBoxLayout()
        self.cpu=self._card("CPU KULLANIMI"); self.ram=self._card("RAM KULLANIMI"); self.gpu=self._card("GPU KULLANIMI"); self.gputemp=self._card("GPU SICAKLIĞI"," °C")
        for card in (self.cpu,self.ram,self.gpu,self.gputemp): row2.addWidget(card)
        layout.addLayout(row2)
        self.game_status=QLabel("Oyun ölçümü başlamadı. Oyun Performansı bölümünden oyun seç.")
        self.game_status.setObjectName("Muted"); layout.addWidget(self.game_status)
        self.overview_log=QTextEdit(); self.overview_log.setReadOnly(True); self.overview_log.setMaximumHeight(180); layout.addWidget(self.overview_log)
        layout.addStretch(); return page

    def _game_page(self):
        page,layout=self._page("Oyun Performansı","PresentMon ile gerçek kare sunumlarından FPS ve frametime ölçümü.")
        controls=QHBoxLayout()
        self.game_combo=QComboBox(); self.game_combo.setMinimumWidth(360)
        self.detect_button=QPushButton("OYUNLARI TARA"); self.detect_button.clicked.connect(self.detect_games)
        self.start_button=QPushButton("ÖLÇÜMÜ BAŞLAT"); self.start_button.clicked.connect(self.start_capture)
        self.stop_button=QPushButton("DURDUR"); self.stop_button.clicked.connect(self.stop_capture)
        for widget in (self.game_combo,self.detect_button,self.start_button,self.stop_button): controls.addWidget(widget)
        layout.addLayout(controls)
        self.game_fps=self._card("ANLIK FPS"," FPS"); self.game_avg=self._card("ORTALAMA FPS"," FPS")
        self.game_low=self._card("%1 LOW FPS"," FPS"); self.game_frame=self._card("SON FRAMETIME"," ms")
        cards=QHBoxLayout()
        for card in (self.game_fps,self.game_avg,self.game_low,self.game_frame): cards.addWidget(card)
        layout.addLayout(cards)
        self.capture_info=QLabel("Ölçüm bekliyor. PresentMon.exe bulunamazsa kurulum yönergesi gösterilir.")
        self.capture_info.setObjectName("Muted"); self.capture_info.setWordWrap(True); layout.addWidget(self.capture_info)
        layout.addStretch(); return page

    def _hardware_page(self):
        page,layout=self._page("Donanım İzleme","CPU, GPU, bellek ve sistem kaynakları. Sensör bulunmayan değerler N/A gösterilir.")
        grid=QGridLayout()
        self.hw_cpu=self._card("CPU"); self.hw_gpu=self._card("GPU"); self.hw_temp=self._card("GPU SICAKLIK"," °C"); self.hw_vram=self._card("VRAM"," MB")
        for index,card in enumerate((self.hw_cpu,self.hw_gpu,self.hw_temp,self.hw_vram)): grid.addWidget(card,0,index)
        layout.addLayout(grid)
        self.proc_table=QTableWidget(0,3); self.proc_table.setHorizontalHeaderLabels(["Süreç","CPU %","RAM MB"])
        self.proc_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch)
        self.proc_table.setEditTriggers(QTableWidget.NoEditTriggers); self.proc_table.setAlternatingRowColors(True)
        layout.addWidget(self.proc_table); layout.addStretch(); return page

    def _optimizer_page(self):
        page,layout=self._page("Optimizasyon","İlk aşamada güvenli bakım. Oyun optimizasyonları ölçüm ve geri alma testlerinden sonra eklenecek.")
        card=QFrame(); card.setObjectName("Card"); card_layout=QVBoxLayout(card)
        title=QLabel("GÜVENLİ GEÇİCİ DOSYA TEMİZLİĞİ"); title.setStyleSheet("font-weight:800;")
        desc=QLabel("Yalnızca kullanıcı geçici klasöründeki 24 saatten eski normal dosyaları siler. Sistem klasörleri, kayıt defteri, servisler ve sürücüler değiştirilmez.")
        desc.setObjectName("Muted"); desc.setWordWrap(True)
        self.clean_button=QPushButton("TARAMA VE TEMİZLİK"); self.clean_button.clicked.connect(self.run_cleanup)
        card_layout.addWidget(title); card_layout.addWidget(desc); card_layout.addWidget(self.clean_button); layout.addWidget(card); layout.addStretch()
        return page

    def _settings_page(self):
        page,layout=self._page("Ayarlar","Ölçüm altyapısı ve güvenli çalışma seçenekleri.")
        card=QFrame(); card.setObjectName("Card"); card_layout=QVBoxLayout(card)
        card_layout.addWidget(QLabel("PRESENTMON"))
        self.presentmon_path=QLabel("Aranıyor: tools/PresentMon.exe veya PATH")
        self.presentmon_path.setObjectName("Muted"); card_layout.addWidget(self.presentmon_path)
        card_layout.addWidget(QLabel("FPS ölçümü PresentMon ETW verisine dayanır. Desteklenmeyen gecikme ölçümleri N/A kalır; tahmin edilmez."))
        layout.addWidget(card); layout.addStretch(); return page

    def add_log(self,message:str):
        if hasattr(self,"overview_log"):
            self.overview_log.append(f"[{datetime.now():%H:%M:%S}] {message}")

    def detect_games(self):
        self.game_combo.clear()
        games=running_games()
        for name,pid,_ in games: self.game_combo.addItem(f"{name}  (PID {pid})",name)
        if not games: self.game_combo.addItem("Çalışan oyun/süreç bulunamadı",None)
        self.add_log(f"{len(games)} çalışan süreç listelendi.")

    def start_capture(self):
        name=self.game_combo.currentData()
        if not name:
            QMessageBox.information(self,"Oyun seç","Önce OYUNLARI TARA ile çalışan oyunu seç."); return
        if self.capture.start(name):
            self.capture_info.setText(f"{name} için PresentMon ölçümü başladı.")
            self.game_status.setText(f"Ölçülen oyun: {name}")
            self.add_log(f"{name} FPS ölçümü başlatıldı.")
        else:
            message=self.capture.error or "PresentMon başlatılamadı."
            self.capture_info.setText(message+" Resmî PresentMon x64 sürümünü indirip tools/PresentMon.exe konumuna koy.")
            QMessageBox.warning(self,"PresentMon gerekli",self.capture_info.text())

    def stop_capture(self):
        self.capture.stop(); self.capture_info.setText("FPS ölçümü durduruldu."); self.add_log("FPS ölçümü durduruldu.")

    def refresh(self):
        try:
            data=get_snapshot()
            self.cpu.set_value(data.cpu_percent,"İşlemci kullanımı")
            self.ram.set_value(data.memory_percent,f"{data.memory_used_gb:.1f} / {data.memory_total_gb:.1f} GB")
            self.gpu.set_value(data.gpu_percent,data.gpu_name)
            self.gputemp.set_value(data.gpu_temp_c,"GPU sıcaklığı"," °C")
            self.hw_cpu.set_value(data.cpu_percent,"CPU kullanımı")
            self.hw_gpu.set_value(data.gpu_percent,data.gpu_name)
            self.hw_temp.set_value(data.gpu_temp_c,"GPU sıcaklığı"," °C")
            self.hw_vram.set_value(data.vram_used_mb,f"/ {data.vram_total_mb:.0f} MB" if data.vram_total_mb is not None else "VRAM telemetrisi yok"," MB")
            rows=top_processes(); self.proc_table.setRowCount(len(rows))
            for row_index,(name,cpu,mem) in enumerate(rows):
                for col,value in enumerate((name,f"{cpu:.1f}",f"{mem:.0f}")):
                    self.proc_table.setItem(row_index,col,QTableWidgetItem(str(value)))
            metrics=self.capture.poll()
            for card,key,unit in ((self.fps,"fps"," FPS"),(self.avgfps,"avg_fps"," FPS"),(self.lowfps,"low_1"," FPS"),
                                  (self.game_fps,"fps"," FPS"),(self.game_avg,"avg_fps"," FPS"),(self.game_low,"low_1"," FPS"),
                                  (self.game_frame,"frametime"," ms")):
                card.set_value(metrics[key],f"{metrics['samples']} kare örneği" if metrics["samples"] else "Ölçüm verisi bekleniyor",unit)
            if self.capture.error: self.capture_info.setText(self.capture.error)
        except Exception as exc:
            self.status.setText("● İZLEME HATASI"); self.add_log(f"İzleme hatası: {exc}")

    def run_cleanup(self):
        answer=QMessageBox.question(self,"Güvenli temizlik","Kullanıcı geçici klasöründeki 24 saatten eski dosyalar silinecek. Devam edilsin?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes: return
        try:
            result=cleanup_user_temp(24)
            summary=f"{result.removed} dosya silindi, {result.reclaimed_bytes/(1024**2):.1f} MB alan kazanıldı; {result.skipped} öğe atlandı."
            self.add_log(summary); QMessageBox.information(self,"Temizlik tamamlandı",summary)
        except Exception as exc:
            QMessageBox.critical(self,"Temizlik hatası",str(exc))

    def closeEvent(self,event):
        self.capture.stop(); super().closeEvent(event)
