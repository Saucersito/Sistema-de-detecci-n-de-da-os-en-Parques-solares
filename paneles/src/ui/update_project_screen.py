from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt

from .components.project_form import ProjectForm
from .loading_screen import LoadingScreen


class UpdateProjectScreen(QWidget):

    def __init__(self, main_app, project_name, previous_screen=None):
        super().__init__()

        self.main_app = main_app
        self.project_name = project_name
        self.previous_screen = previous_screen
        self.image_path = None

        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.form = ProjectForm(
            f"Actualizar: {project_name}",
            show_input=False
        )

        self.form.btn_start.setText("Actualizar análisis")

        self.form.btn_back.clicked.connect(self.go_back)
        self.form.btn_select.clicked.connect(self.select_file)
        self.form.btn_start.clicked.connect(self.start)

        layout.addWidget(self.form)
        self.setLayout(layout)

    def go_back(self):
        if self.previous_screen:
            self.main_app.layout.setCurrentWidget(self.previous_screen)

    def select_file(self):
        from PyQt6.QtWidgets import QFileDialog

        file, _ = QFileDialog.getOpenFileName(self)
        if file:
            self.image_path = file
            self.form.set_preview_image(file)

    def start(self):
        if not self.image_path:
            return

        loading = LoadingScreen(
            self.main_app,
            self.project_name,
            self.image_path
        )

        self.main_app.layout.addWidget(loading)
        self.main_app.layout.setCurrentWidget(loading)
