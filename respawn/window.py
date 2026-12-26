from __future__ import annotations
import platform
from datetime import datetime
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QProgressBar, QTableWidget, QTableWidgetItem, QMessageBox,
    QTextEdit, QHeaderView
)
from .monitor import get_snapshot, top_processes
from .optimizer import cleanup_user_temp

STYLE = """
QMainWindow, QWidget { background: #0b0d11; color: #f2f3f5; font-family: Segoe UI; }
QFrame#Card { background: #141820; border: 1px solid #292f3a; border-radius: 12px; }
QLabel#Muted { color: #929baa; }
QLabel#Metric { color: #ffffff; font-size: 27px; font-weight: 700; }
QPushButton { background: #e3313d; color: white; border: 0; border-radius: 8px; padding: 11px 16px; font-weight: 700; }
QPushButton:hover { background: #ff4652; }
QPushButton:disabled { background: #5b3035; color: #aaa; }
QProgressBar { background: #252b35; border: 0; border-radius: 5px; height: 9px; text-align: center; }
QProgressBar::chunk { background: #e3313d; border-radius: 5px; }
QTableWidget { background: #11151c; alternate-background-color: #171c25; gridline-color: #292f3a; border: 1px solid #292f3a; border-radius: 8px; }
QHeaderView::section { background: #1b212b; color: #b8c0cc; padding: 8px; border: 0; }
QTextEdit { background: #10141b; border: 1px solid #292f3a; border-radius: 8px; color: #aeb8c6; }
"""

class MetricCard(QFrame):
    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        self.title = QLabel(title)
        self.title.setObjectName("Muted")
        self.value = QLabel("--")
        self.value.setObjectName("Metric")
        self.detail = QLabel("Veri bekleniyor")
        self.detail.setObjectName("Muted")
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        for widget in (self.title, self.value, self.bar, self.detail):
            layout.addWidget(widget)

    def update_metric(self, value: float, detail: str) -> None:
        self.value.setText(f"{value:.0f}%")
        self.bar.setValue(max(0, min(100, int(value))))
        self.detail.setText(detail)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("reSPAWN | Performance Suite")
        self.resize(1120, 760)
        self.setMinimumSize(900, 650)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        header = QHBoxLayout()
        brand = QVBoxLayout()
        logo = QLabel("reSPAWN")
        logo.setStyleSheet("font-size: 30px; font-weight: 900; letter-spacing: 2px; color: #f04450;")
        subtitle = QLabel("WINDOWS PERFORMANCE & OPTIMIZATION")
        subtitle.setObjectName("Muted")
        brand.addWidget(logo)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        header.addStretch()
        self.status = QLabel("● SİSTEM İZLENİYOR")
        self.status.setStyleSheet("color: #65d69a; font-weight: 700;")
        header.addWidget(self.status)
        layout.addLayout(header)

        self.system_label = QLabel(f"{platform.system()} {platform.release()}  •  {platform.machine()}")
        self.system_label.setObjectName("Muted")
        layout.addWidget(self.system_label)

        cards = QHBoxLayout()
        self.cpu, self.ram, self.disk = MetricCard("İŞLEMCİ"), MetricCard("BELLEK"), MetricCard("SİSTEM DİSKİ")
        for card in (self.cpu, self.ram, self.disk):
            cards.addWidget(card)
        layout.addLayout(cards)

        gpu_card = QFrame()
        gpu_card.setObjectName("Card")
        gpu_layout = QVBoxLayout(gpu_card)
        gpu_title = QLabel("GRAFİK DONANIMI")
        gpu_title.setObjectName("Muted")
        self.gpu_label = QLabel("Algılanıyor...")
        self.gpu_label.setStyleSheet("font-size: 15px; font-weight: 600;")
        gpu_layout.addWidget(gpu_title)
        gpu_layout.addWidget(self.gpu_label)
        layout.addWidget(gpu_card)

        middle = QHBoxLayout()
        process_card = QFrame()
        process_card.setObjectName("Card")
        process_layout = QVBoxLayout(process_card)
        process_layout.addWidget(QLabel("EN ÇOK BELLEK KULLANAN SÜREÇLER"))
        self.process_table = QTableWidget(0, 3)
        self.process_table.setHorizontalHeaderLabels(["Süreç", "CPU %", "RAM MB"])
        self.process_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.process_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.process_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.process_table.setAlternatingRowColors(True)
        self.process_table.setEditTriggers(QTableWidget.NoEditTriggers)
        process_layout.addWidget(self.process_table)
        middle.addWidget(process_card, 3)

        action_card = QFrame()
        action_card.setObjectName("Card")
        action_layout = QVBoxLayout(action_card)
        action_layout.addWidget(QLabel("AKILLI BAKIM"))
        note = QLabel("Yalnızca kullanıcı geçici klasöründeki 24 saatten eski dosyaları tarar. Sistem dosyalarına ve kayıt defterine dokunmaz.")
        note.setWordWrap(True)
        note.setObjectName("Muted")
        action_layout.addWidget(note)
        self.scan_button = QPushButton("ŞİMDİ GÜNCELLE")
        self.scan_button.clicked.connect(self.refresh)
        action_layout.addWidget(self.scan_button)
        self.clean_button = QPushButton("GÜVENLİ TEMİZLİK")
        self.clean_button.clicked.connect(self.run_cleanup)
        action_layout.addWidget(self.clean_button)
        action_layout.addStretch()
        middle.addWidget(action_card, 2)
        layout.addLayout(middle)

        log_title = QLabel("ETKİNLİK KAYDI")
        log_title.setObjectName("Muted")
        layout.addWidget(log_title)
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(105)
        layout.addWidget(self.log)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.refresh()
        self.add_log("reSPAWN başlatıldı. Otomatik izleme etkin; sistem ayarları izinsiz değiştirilmez.")

    def add_log(self, message: str) -> None:
        self.log.append(f"[{datetime.now():%H:%M:%S}] {message}")

    def refresh(self) -> None:
        try:
            data = get_snapshot()
            self.cpu.update_metric(data.cpu_percent, "Anlık işlemci kullanımı")
            self.ram.update_metric(data.memory_percent, f"{data.memory_used_gb:.1f} / {data.memory_total_gb:.1f} GB")
            self.disk.update_metric(data.disk_percent, f"{data.disk_used_gb:.1f} / {data.disk_total_gb:.1f} GB")
            self.gpu_label.setText(data.gpu_name)
            rows = top_processes()
            self.process_table.setRowCount(len(rows))
            for row_index, (name, cpu, memory) in enumerate(rows):
                for col, value in enumerate((name, f"{cpu:.1f}", f"{memory:.0f}")):
                    item = QTableWidgetItem(str(value))
                    if col:
                        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    self.process_table.setItem(row_index, col, item)
        except Exception as exc:
            self.status.setText("● İZLEME HATASI")
            self.status.setStyleSheet("color: #ff6b73; font-weight: 700;")
            self.add_log(f"İzleme hatası: {exc}")

    def run_cleanup(self) -> None:
        answer = QMessageBox.question(
            self, "Güvenli temizlik",
            "Kullanıcı geçici klasöründeki 24 saatten eski dosyalar silinecek. Devam edilsin mi?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self.clean_button.setEnabled(False)
        try:
            result = cleanup_user_temp(24)
            mb = result.reclaimed_bytes / (1024 ** 2)
            summary = f"{result.removed} dosya silindi, {mb:.1f} MB alan kazanıldı. {result.skipped} öğe atlandı."
            self.add_log(summary)
            QMessageBox.information(self, "Temizlik tamamlandı", summary)
        except Exception as exc:
            self.add_log(f"Temizlik hatası: {exc}")
            QMessageBox.critical(self, "Temizlik başarısız", str(exc))
        finally:
            self.clean_button.setEnabled(True)
