from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt

from .components.project_form import ProjectForm
from .loading_screen import LoadingScreen


class NewProjectScreen(QWidget):

    def __init__(self, main_app):
        super().__init__()

        self.main_app = main_app
        self.image_path = None

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.form = ProjectForm("Nuevo análisis", show_input=True)

        self.form.btn_start.setText("Iniciar análisis")

        self.form.btn_back.clicked.connect(self.go_back)
        self.form.btn_select.clicked.connect(self.select_file)
        self.form.btn_start.clicked.connect(self.start)

        layout.addWidget(self.form)
        self.setLayout(layout)

    def go_back(self):
        self.main_app.layout.setCurrentIndex(0)

    def select_file(self):
        from PyQt6.QtWidgets import QFileDialog

        file, _ = QFileDialog.getOpenFileName(self)
        if file:
            self.image_path = file
            self.form.set_preview_image(file)

    def start(self):
        if not self.form.input_name.text() or not self.image_path:
            return

        loading = LoadingScreen(
            self.main_app,
            self.form.input_name.text(),
            self.image_path
        )

        self.main_app.layout.addWidget(loading)
        self.main_app.layout.setCurrentWidget(loading)
