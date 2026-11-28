
from PySide6.QtCore import QObject, Qt, QEvent, QPointF
from PySide6.QtGui import QPen, QBrush, QColor, QPolygonF, QDoubleValidator
from PySide6.QtWidgets import (
    QGraphicsPolygonItem,
    QGraphicsProxyWidget,
    QGraphicsTextItem,
    QLineEdit,
)


# Measurement text: double-click to edit
class MeasurementLabel(QGraphicsTextItem):

    def __init__(self, text, editCallback):
        super().__init__(text)

        self.editCallback = editCallback

        self.setDefaultTextColor(QColor("#1546d9"))
        self.setFont(self.font())
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        self.setZValue(10)

    def mouseDoubleClickEvent(self, event):
        self.editCallback()
        event.accept()


class LotTool(QObject):

    def __init__(self, view):
        super().__init__()

        self.view = view
        self.scene = view.scene()

        self.active = False
        self.points = []
        self.preview = None
        self.lotItem = None

        self.view.viewport().installEventFilter(self)

    # LOT tool start
    def start(self):

        self.cancel()

        self.active = True
        self.view.setCursor(Qt.CursorShape.CrossCursor)

    # Mouse events
    def eventFilter(self, obj, event):

        if not self.active:
            return False

        if event.type() == QEvent.Type.MouseButtonPress:

            pos = self.view.mapToScene(
                event.position().toPoint()
            )

            if event.button() == Qt.MouseButton.LeftButton:

                self.points.append(pos)
                self.updatePreview(pos)

                return True

            elif event.button() == Qt.MouseButton.RightButton:

                self.finish()
                return True

        # Double click = LOT complete
        elif event.type() == QEvent.Type.MouseButtonDblClick:

            if event.button() == Qt.MouseButton.LeftButton:

                self.finish()
                return True

        # Mouse movement preview
        elif event.type() == QEvent.Type.MouseMove:

            pos = self.view.mapToScene(
                event.position().toPoint()
            )

            self.updatePreview(pos)
            return True

        # Escape = Cancel
        elif event.type() == QEvent.Type.KeyPress:

            if event.key() == Qt.Key.Key_Escape:

                self.cancel()
                return True

        return False

    # Drawing preview
    def updatePreview(self, cursorPos):

        if self.preview:
            self.scene.removeItem(self.preview)

        if len(self.points) == 0:
            return

        previewPoints = self.points + [cursorPos]

        self.preview = QGraphicsPolygonItem(
            QPolygonF(previewPoints)
        )

        self.preview.setPen(
            QPen(QColor("#008000"), 2)
        )

        self.preview.setBrush(
            QBrush(QColor(0, 128, 0, 20))
        )

        self.scene.addItem(self.preview)

    # Finish LOT
    def finish(self):

        if len(self.points) < 3:
            return

        if self.preview:
            self.scene.removeItem(self.preview)
            self.preview = None

        self.active = False
        self.view.unsetCursor()

        lotItem = QGraphicsPolygonItem(
            QPolygonF(self.points)
        )

        lotItem.setPen(
            QPen(QColor("#008000"), 2)
        )

        lotItem.setBrush(
            QBrush(QColor(0, 128, 0, 20))
        )

        lotItem.setFlag(
            QGraphicsPolygonItem.GraphicsItemFlag.ItemIsSelectable
        )

        self.scene.addItem(lotItem)

        # Store this LOT separately
        count = len(self.points)

        lengths = []

        for i in range(count):

            p1 = self.points[i]
            p2 = self.points[(i + 1) % count]

            distance = (
                (p2.x() - p1.x()) ** 2 +
                (p2.y() - p1.y()) ** 2
            ) ** 0.5

            lengths.append(distance)

        lotData = {
            "points": self.points.copy(),
            "item": lotItem,
            "lengths": lengths,
            "inputs": [],
            "labels": [],
        }

        self.lotItem = lotItem

        self.createMeasurements(lotData)

        self.points = []

    # Create measurement boxes on every edge
    def createMeasurements(self, lotData):

        points = lotData["points"]

        for i in range(len(points)):

            p1 = points[i]
            p2 = points[(i + 1) % len(points)]

            mid = QPointF(
                (p1.x() + p2.x()) / 2,
                (p1.y() + p2.y()) / 2
            )

            # Input box
            lineEdit = QLineEdit()

            lineEdit.setFixedSize(85, 27)
            lineEdit.setAlignment(Qt.AlignmentFlag.AlignCenter)

            lineEdit.setValidator(
                QDoubleValidator(0.01, 1000000, 2, lineEdit)
            )

            lineEdit.setText(
                f"{lotData['lengths'][i]:.2f}"
            )

            lineEdit.setStyleSheet("""
                QLineEdit {
                    background: white;
                    border: 1px solid #2563eb;
                    border-radius: 4px;
                    padding: 3px;
                    color: #111827;
                }
            """)

            proxy = QGraphicsProxyWidget()
            proxy.setWidget(lineEdit)
            proxy.setZValue(20)

            self.scene.addItem(proxy)

            proxy.setPos(
                mid.x() - 42,
                mid.y() - 13
            )

            lotData["inputs"].append(proxy)

            # Measurement label
            label = MeasurementLabel(
                f"{lotData['lengths'][i]:.2f}",
                lambda d=lotData, index=i:
                    self.openMeasurement(d, index)
            )

            self.scene.addItem(label)

            lotData["labels"].append(label)

            label.setVisible(False)

            lineEdit.returnPressed.connect(
                lambda d=lotData, index=i:
                    self.commitMeasurement(d, index)
            )

    # Enter pressed = save measurement
    def commitMeasurement(self, lotData, index):

        proxy = lotData["inputs"][index]
        lineEdit = proxy.widget()

        try:
            value = float(lineEdit.text())
        except ValueError:
            lineEdit.setFocus()
            return

        if value <= 0:
            lineEdit.setFocus()
            return

        lotData["lengths"][index] = value

        # Hide input box
        proxy.setVisible(False)

        # Show measurement text
        label = lotData["labels"][index]

        label.setPlainText(f"{value:.2f}")
        label.setVisible(True)

        self.updateLabelPositions(lotData)

        # Adjust LOT only when every measurement is entered
        if all(
            not item.isVisible()
            for item in lotData["inputs"]
        ):

            adjustedPoints = self.adjustPoints(
                lotData["points"],
                lotData["lengths"]
            )

            lotData["points"] = adjustedPoints

            lotData["item"].setPolygon(
                QPolygonF(adjustedPoints)
            )

            self.updateLabelPositions(lotData)

            self.view.viewport().update()

    # Double-click measurement = edit again
    def openMeasurement(self, lotData, index):

        proxy = lotData["inputs"][index]
        lineEdit = proxy.widget()

        lineEdit.setText(
            f"{lotData['lengths'][index]:.2f}"
        )

        proxy.setVisible(True)
        lotData["labels"][index].setVisible(False)

        lineEdit.setFocus()
        lineEdit.selectAll()

    # Update label and box positions
    def updateLabelPositions(self, lotData):

        points = lotData["points"]

        for i in range(len(points)):

            p1 = points[i]
            p2 = points[(i + 1) % len(points)]

            midX = (p1.x() + p2.x()) / 2
            midY = (p1.y() + p2.y()) / 2

            proxy = lotData["inputs"][i]
            label = lotData["labels"][i]

            proxy.setPos(
                midX - 42,
                midY - 13
            )

            labelRect = label.boundingRect()

            label.setPos(
                midX - labelRect.width() / 2,
                midY - labelRect.height() / 2
            )

    # Adjust polygon according to measurements
    def adjustPoints(self, originalPoints, lengths):

        pts = [
            [p.x(), p.y()]
            for p in originalPoints
        ]

        count = len(pts)

        # First point fixed
        for iteration in range(3000):

            for i in range(count):

                j = (i + 1) % count

                dx = pts[j][0] - pts[i][0]
                dy = pts[j][1] - pts[i][1]

                distance = (
                    dx * dx + dy * dy
                ) ** 0.5

                if distance < 0.0001:
                    continue

                error = lengths[i] - distance

                ux = dx / distance
                uy = dy / distance

                if i == 0:

                    pts[j][0] += ux * error
                    pts[j][1] += uy * error

                elif j == 0:

                    pts[i][0] -= ux * error
                    pts[i][1] -= uy * error

                else:

                    pts[i][0] -= ux * error / 2
                    pts[i][1] -= uy * error / 2

                    pts[j][0] += ux * error / 2
                    pts[j][1] += uy * error / 2

        return [
            QPointF(p[0], p[1])
            for p in pts
        ]

    # Cancel drawing
    def cancel(self):

        self.active = False
        self.points = []

        if self.preview:
            self.scene.removeItem(self.preview)
            self.preview = None

        self.view.unsetCursor()
