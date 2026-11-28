from PySide6.QtCore import Signal
from PySide6.QtWidgets import *


class ToolbarW(QWidget):

    # Signals
    gridToggled = Signal(bool)
    orientationChanged = Signal(bool)

    printPreviewRequested = Signal()
    printRequested = Signal()

    lotRequested = Signal()

    def __init__(self):
        super().__init__()

        # Main Tabs
        tab = QTabWidget()

        tabL = QVBoxLayout(self)
        tabL.addWidget(tab)

        # Tab Widgets
        toolW = QWidget()
        viewW = QWidget()

        tab.addTab(toolW, "Tool")
        tab.addTab(viewW, "View")

        # ---------------- VIEW TAB ----------------

        # Grid Button
        self.gridBtn = QPushButton("Grid")
        self.gridBtn.setCheckable(True)
        self.gridBtn.setChecked(False)

        self.gridBtn.toggled.connect(self.gridToggled)

        # Orientation Dropdown
        self.Orientation = QComboBox()
        self.Orientation.addItems(["Portrait", "Landscape"])

        self.Orientation.currentIndexChanged.connect(
            lambda index: self.orientationChanged.emit(index == 1)
        )

        # Print Preview Button
        self.previewBtn = QPushButton("Print Preview")

        self.previewBtn.clicked.connect(self.printPreviewRequested.emit)

        # Print Button
        self.printBtn = QPushButton("Print")

        self.printBtn.clicked.connect(self.printRequested.emit)

        # View Layout
        viewG = QGridLayout(viewW)

        viewG.addWidget(self.gridBtn, 5, 0)
        viewG.addWidget(self.Orientation, 5, 1)
        viewG.addWidget(self.previewBtn, 5, 2)
        viewG.addWidget(self.printBtn, 5, 3)

        viewG.setColumnStretch(4, 1)



        # Tool Tab
        lineBtn = QPushButton("Line")
        selectBtn = QPushButton("Select")
        
        lotButton = QPushButton("Lot")
        
        
        
        
        
        toolG = QGridLayout(toolW)
        toolG.addWidget(selectBtn, 5,0)
        toolG.addWidget(lineBtn, 5,1)
        toolG.addWidget(lotButton, 5,2)
        
        toolG.setColumnStretch(3,1)
        lotButton.clicked.connect(self.lotRequested.emit)
        
        
        