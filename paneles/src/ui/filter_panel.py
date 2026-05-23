from PyQt6.QtWidgets import QWidget, QVBoxLayout, QCheckBox


class FilterPanel(QWidget):

    def __init__(self, on_change):
        super().__init__()

        self.on_change = on_change

        self.layout = QVBoxLayout()
        self.setLayout(self.layout)

        self.checks = {}

        self.options = ["Bueno", "GTA", "Hotspots", "String", "suciedad"]

        for opt in self.options:
            cb = QCheckBox(opt)
            cb.setChecked(True)
            cb.stateChanged.connect(self.emit_change)

            self.layout.addWidget(cb)
            self.checks[opt] = cb

    def emit_change(self):
        selected = [k for k, v in self.checks.items() if v.isChecked()]
        self.on_change(selected)