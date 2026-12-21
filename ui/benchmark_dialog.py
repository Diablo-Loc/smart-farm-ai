"""Cửa sổ bảng so sánh thực nghiệm (Benchmark) giữa các thuật toán cùng nhóm."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)


class BenchmarkDialog(QDialog):
  """Hiển thị bảng so sánh: Algorithm | Group | Steps | Cost | Explored | Time (ms)."""

  def __init__(self, rows, title='Algorithm Benchmark Comparison', parent=None):
    super().__init__(parent)
    self.setWindowTitle(title)
    self.resize(680, 380)

    layout = QVBoxLayout(self)
    header = QLabel('Experimental comparison on the current 8×8 farm map:')
    header.setStyleSheet('font-weight: 700; font-size: 13px; color: #0f172a;')
    layout.addWidget(header)

    headers = ['Algorithm', 'Group', 'Steps', 'Path Cost', 'Explored', 'Time (ms)', 'Status']
    table = QTableWidget(len(rows), len(headers), self)
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

    for r_idx, row in enumerate(rows):
      for c_idx, val in enumerate(row):
        item = QTableWidgetItem(str(val))
        if c_idx in (2, 3, 4, 5):
          item.setTextAlignment(Qt.AlignCenter)
        table.setItem(r_idx, c_idx, item)

    layout.addWidget(table)

    btn_close = QPushButton('Close')
    btn_close.clicked.connect(self.accept)
    layout.addWidget(btn_close, alignment=Qt.AlignRight)
