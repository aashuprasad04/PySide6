from PySide6.QtGui import QPalette, QColor

def applyPalette(app):
    app.setStyle("Fusion")

    palette = QPalette()

    palette.setColor(QPalette.ColorRole.Window, QColor("#f5f5f5"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#212121"))

    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f5f5f5"))

    palette.setColor(QPalette.ColorRole.Text, QColor("#212121"))

    palette.setColor(QPalette.ColorRole.Button, QColor("#e7eae5"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#212121"))

    palette.setColor(QPalette.ColorRole.Highlight, QColor("#cfe2ff"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#212121"))

    app.setPalette(palette)