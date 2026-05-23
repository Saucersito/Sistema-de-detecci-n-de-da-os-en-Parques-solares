APP_STYLE = """
QWidget {
    font-family: "Segoe UI";
    font-size: 12px;
    color: #f2f2f2;
}

QPushButton {
    background-color: #2d2d2d;
    color: #ffffff;
    border: 1px solid #444444;
    border-radius: 5px;
    padding: 5px 12px;
    min-height: 22px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #383838;
    border-color: #555555;
}

QPushButton:pressed {
    background-color: #242424;
    border-color: #19c8f2;
}

QPushButton:checked {
    background-color: #263842;
    border-color: #19c8f2;
    color: #ffffff;
}

QScrollArea {
    border: none;
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 4px 2px 4px 2px;
}

QScrollBar::handle:vertical {
    background: #5a5a5a;
    border-radius: 4px;
    min-height: 28px;
}

QScrollBar::handle:vertical:hover {
    background: #777777;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical {
    background: transparent;
    border: none;
    height: 0px;
}

QScrollBar:horizontal {
    background: transparent;
    height: 8px;
    margin: 2px 4px 2px 4px;
}

QScrollBar::handle:horizontal {
    background: #5a5a5a;
    border-radius: 4px;
    min-width: 28px;
}

QScrollBar::handle:horizontal:hover {
    background: #777777;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal {
    background: transparent;
    border: none;
    width: 0px;
}

QMenu {
    background-color: #1f1f1f;
    border: 1px solid #343434;
    border-radius: 8px;
    padding: 8px;
}

QCheckBox {
    spacing: 8px;
    color: #f2f2f2;
    padding: 4px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #666666;
    border-radius: 4px;
    background-color: #242424;
}

QCheckBox::indicator:checked {
    background-color: #19c8f2;
    border-color: #19c8f2;
}
"""
