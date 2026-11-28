import sys

from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QLineF
from PySide6.QtGui import QPen, QColor

from lightPallet import applyPalette

app = QApplication(sys.argv)
applyPalette(app)


class DrawScene(QGraphicsScene):

    def __init__(self):
        super().__init__()

        self._start = None
        self._temp = None
        self._green = None

        self.tool = "line"

        self.bluePen = QPen(QColor("black"), 2)

        self.greenPen = QPen(QColor("#16a34a"), 2)
        self.greenPen.setStyle(Qt.PenStyle.DashLine)

    def createPreview(self, pos):

        # Blue moving line
        self._temp = QGraphicsLineItem(QLineF(pos, pos))

        self._temp.setPen(self.bluePen)
        self.addItem(self._temp)

        # Green closing preview
        self._green = QGraphicsLineItem(QLineF(pos, self._start))

        self._green.setPen(self.greenPen)
        self.addItem(self._green)

    def mousePressEvent(self, e):

        if e.button() == Qt.MouseButton.LeftButton:

            if self.tool == "line":

                pos = e.scenePos()

                if self._start is None:

                    # First click
                    self._start = pos

                    self.createPreview(pos)

                else:

                    # Previous blue line permanent
                    currentStart = self._temp.line().p1()

                    self._temp.setLine(QLineF(currentStart, pos))

                    # Next preview starts from clicked point
                    self._temp = QGraphicsLineItem(QLineF(pos, pos))

                    self._temp.setPen(self.bluePen)
                    self.addItem(self._temp)

                    # Green line connects new point to first point
                    self._green.setLine(QLineF(pos, self._start))

                e.accept()
                return

        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):

        if self._temp is not None:

            pos = e.scenePos()

            # Blue line follows cursor
            self._temp.setLine(QLineF(self._temp.line().p1(), pos))

            # Green closing preview follows cursor
            self._green.setLine(QLineF(pos, self._start))

            e.accept()
            return

        super().mouseMoveEvent(e)

    def mouseDoubleClickEvent(self, e):

        if self._temp is not None:

            pos = e.scenePos()

            currentStart = self._temp.line().p1()

            # If double-click's first press was already handled,
            # the temporary line starts at the double-click position.
            if QLineF(currentStart, pos).length() < 0.001:

                self.removeItem(self._temp)

            else:

                # Finish the last blue segment
                self._temp.setLine(QLineF(currentStart, pos))

            # Green closing line becomes permanent blue line
            self._green.setLine(QLineF(pos, self._start))

            self._green.setPen(self.bluePen)

            # Finish drawing
            self._temp = None
            self._green = None
            self._start = None

            e.accept()
            return

        super().mouseDoubleClickEvent(e)


window = QWidget()

toolBar = QWidget()
workSpace = QWidget()

scene = DrawScene()
scene.setSceneRect(0, 0, 2000, 1500)

view = QGraphicsView(scene)
view.setMouseTracking(True)
view.viewport().setMouseTracking(True)

workSpaceL = QVBoxLayout(workSpace)
workSpaceL.addWidget(view)

mainL = QVBoxLayout(window)
mainL.addWidget(toolBar)
mainL.addWidget(workSpace)

# Toolbar
toolBar.setFixedHeight(130)

lineBtn = QPushButton("Polyline Tool")

lineBtn.clicked.connect(lambda: setattr(scene, "tool", "line"))

toolBarL = QHBoxLayout(toolBar)
toolBarL.addWidget(lineBtn)

window.setStyleSheet("border:0.5px solid red")

window.showMaximized()
app.exec()

