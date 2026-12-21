"""Hộp thoại nhỏ chỉnh sửa thông số cây trồng khi double-click lên ô cây."""

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSpinBox,
)


class PlantEditDialog(QDialog):
  """Cho phép sửa trực tiếp loại cây, nhu cầu nước/phân, sâu bệnh và mức ưu tiên."""

  def __init__(self, plant, parent=None):
    super().__init__(parent)
    self.setWindowTitle(f"Edit Crop {plant['id']} ({plant.get('zone', 'Zone A')})")
    self.setMinimumWidth(300)

    form = QFormLayout(self)

    self.combo_crop = QComboBox()
    self.combo_crop.addItems(['Tomato', 'Lettuce', 'Melon'])
    idx = self.combo_crop.findText(plant.get('crop_type', 'Tomato'))
    if idx >= 0:
      self.combo_crop.setCurrentIndex(idx)
    form.addRow('Crop Type:', self.combo_crop)

    self.spin_water = QSpinBox()
    self.spin_water.setRange(0, 10)
    self.spin_water.setValue(plant.get('water', 0))
    form.addRow('Water Needed:', self.spin_water)

    self.spin_fert = QSpinBox()
    self.spin_fert.setRange(0, 10)
    self.spin_fert.setValue(plant.get('fert', 0))
    form.addRow('Fertilizer Needed:', self.spin_fert)

    self.spin_priority = QSpinBox()
    self.spin_priority.setRange(1, 3)
    self.spin_priority.setValue(plant.get('priority', 1))
    form.addRow('Priority (1-3):', self.spin_priority)

    self.chk_pest = QCheckBox('Has Pest (requires treatment)')
    self.chk_pest.setChecked(bool(plant.get('has_pest', False)))
    form.addRow('', self.chk_pest)

    self.chk_check = QCheckBox('Needs Soil Moisture Check')
    self.chk_check.setChecked(bool(plant.get('need_check', False)))
    form.addRow('', self.chk_check)

    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(self.accept)
    buttons.rejected.connect(self.reject)
    form.addRow(buttons)

  def apply_to(self, plant):
    plant['crop_type'] = self.combo_crop.currentText()
    plant['water'] = self.spin_water.value()
    plant['fert'] = self.spin_fert.value()
    plant['priority'] = self.spin_priority.value()
    plant['has_pest'] = self.chk_pest.isChecked()
    plant['need_check'] = self.chk_check.isChecked()
