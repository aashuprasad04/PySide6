import sys

from PySide6.QtWidgets import QWidget, QApplication, QVBoxLayout

from lightPallet import applyPalette
from pages.toolBar.toolBarW import ToolbarW
from pages.workSpace.workSpaceW import WorkSpaceW

app = QApplication(sys.argv)
applyPalette(app)

window = QWidget()

toolBar = ToolbarW()
workSpace = WorkSpaceW()


# Signal Connection
toolBar.gridToggled.connect(workSpace.setGridVisible)
toolBar.orientationChanged.connect(workSpace.setLandscape)

toolBar.printPreviewRequested.connect(workSpace.printPreview)
toolBar.printRequested.connect(workSpace.printDocument)

toolBar.lotRequested.connect(workSpace.startLot)

toolBar.setFixedHeight(150)

mainL = QVBoxLayout(window)
mainL.addWidget(toolBar)
mainL.addWidget(workSpace)

window.setStyleSheet("border:1px solid red")

window.showMaximized()
app.exec()
