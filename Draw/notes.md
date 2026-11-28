
```py
import sys

# QLineEdit, QGrahicsProxyWidget

from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QLineF, QRectF
from PySide6.QtGui import QPen

from lightPallet import applyPalette


class DrawScene(QGraphicsScene):

    def __init__(self):
        super().__init__()

        self._start = None
        self._temp = None
        self.tool = "circle"
        
        self.edit = None
        self.proxy = None
        
        
        

    def mousePressEvent(self, e):

        if e.button() == Qt.MouseButton.LeftButton:

            self._start = e.scenePos()

            if self.tool == "line":

                self._temp = QGraphicsLineItem(QLineF(self._start, self._start))

            elif self.tool == "circle":

                self._temp = QGraphicsEllipseItem(QRectF(self._start, self._start))

            self._temp.setPen(QPen(Qt.black, 2))
            self.addItem(self._temp)

            e.accept()
            return

        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):

        if self._temp is not None:

            if self.tool == "line":

                self._temp.setLine(QLineF(self._start, e.scenePos()))

            elif self.tool == "circle":

                rect = QRectF(self._start, e.scenePos()).normalized()
                self._temp.setRect(rect)

            e.accept()
            return

        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):

        if self._temp is not None and e.button() == Qt.MouseButton.LeftButton:

            if self.tool == "line":

                self._temp.setLine(QLineF(self._start, e.scenePos()))
                

            elif self.tool == "circle":

                rect = QRectF(self._start, e.scenePos()).normalized()
                self._temp.setRect(rect)

            self._temp = None
            self._start = None

            e.accept()
            return

        super().mouseReleaseEvent(e)


app = QApplication(sys.argv)
applyPalette(app)

window = QWidget()

scene = DrawScene()
scene.setSceneRect(0, 0, 2000, 1500)

view = QGraphicsView(scene)

btnLine = QPushButton("Line")
btnCircle = QPushButton("Circle")

btnLine.clicked.connect(lambda: setattr(scene, "tool", "line"))

btnCircle.clicked.connect(lambda: setattr(scene, "tool", "circle"))

toolbar = QHBoxLayout()
toolbar.addWidget(btnLine)
toolbar.addWidget(btnCircle)

layout = QVBoxLayout(window)
layout.addLayout(toolbar)
layout.addWidget(view)

window.showMaximized()
app.exec()


```


```py
import sys

from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QLineF

from lightPallet import applyPalette

app = QApplication(sys.argv)
applyPalette(app)


class DrawScene(QGraphicsScene):
    def __init__(self):
        super().__init__()

        self._start = None
        self._temp = None
        self.tool = ""

    def mousePressEvent(self, e):

        if e.button() == Qt.MouseButton.LeftButton:
            self._start = e.scenePos()


            self._temp.setPen(QPen(Qt.black, 2))
            self.addItem(self._temp)
            e.accept()
            return

        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._temp is not None:

            e.accept()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._temp is not None and e.button() == Qt.MouseButton.LeftButton:


            self._temp = None
            self._start = None
            e.accept()
            return
        super().mouseReleaseEvent(e)


window = QWidget()


toolBar = QWidget()
workSpace = QWidget()

scene = DrawScene()
scene.setSceneRect(0, 0, 2000, 1500)
view = QGraphicsView(scene)

workSpaceL = QVBoxLayout(workSpace)
workSpaceL.addWidget(view)

mainL = QVBoxLayout(window)
mainL.addWidget(toolBar)
mainL.addWidget(workSpace)


# toolBar
toolBar.setFixedHeight(130)


window.setStyleSheet("border:0.5px solid red")
window.showMaximized()
app.exec()

```

```py
import sys

from PySide6.QtWidgets import *
from PySide6.QtCore import Qt, QLineF
from PySide6.QtGui import QPen

from lightPallet import applyPalette

app = QApplication(sys.argv)
applyPalette(app)


class DrawScene(QGraphicsScene):
    def __init__(self):
        super().__init__()

        self._start = None
        self._temp = None
        self.tool = ""

    def mousePressEvent(self, e):

        if e.button() == Qt.MouseButton.LeftButton:
            self._start = e.scenePos()

            if self.tool == "line":
                self._temp = QGraphicsLineItem(QLineF(self._start, self._start))

            self._temp.setPen(QPen(Qt.black, 2))
            self.addItem(self._temp)
            e.accept()
            return

        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._temp is not None:

            if self.tool == "line":
                self._temp.setLine(QLineF(self._start, e.scenePos()))

            e.accept()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self._temp is not None and e.button() == Qt.MouseButton.LeftButton:

            if self.tool == "line":
                self._temp.setLine(QLineF(self._start, e.scenePos()))

            self._temp = None
            self._start = None

            e.accept()
            return
        super().mouseReleaseEvent(e)


window = QWidget()


toolBar = QWidget()
workSpace = QWidget()

scene = DrawScene()
scene.setSceneRect(0, 0, 2000, 1500)
view = QGraphicsView(scene)

workSpaceL = QVBoxLayout(workSpace)
workSpaceL.addWidget(view)

mainL = QVBoxLayout(window)
mainL.addWidget(toolBar)
mainL.addWidget(workSpace)


# toolBar
toolBar.setFixedHeight(130)

lineBtn = QPushButton("Line")


lineBtn.clicked.connect(lambda: setattr(scene, "tool", "line"))


toolBarL = QHBoxLayout(toolBar)
toolBarL.addWidget(lineBtn)

window.setStyleSheet("border:0.5px solid red")
window.showMaximized()
app.exec()

```



