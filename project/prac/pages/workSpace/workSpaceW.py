import math
import sys

from PySide6.QtCore import Qt, QPointF, QRectF, QLineF, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPalette, QPen
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsScene,
    QGraphicsView,
    QGraphicsRectItem,
    QVBoxLayout,
    QWidget,
)

from PySide6.QtWidgets import *
from PySide6.QtGui import *

from PySide6.QtPrintSupport import QPrinter, QPrintPreviewDialog, QPrintDialog
from PySide6.QtGui import QPageSize, QPageLayout


from pages.workSpace.lotTool import LotTool
from pages.workSpace.transformBox import TransformBox


class EditableScene(QGraphicsScene):
    """Jo bhi shape scene me add hogi wo automatically select + drag (move) ho sakegi."""

    def addItem(self, item):
        super().addItem(item)

        if isinstance(item, (QGraphicsProxyWidget, TransformBox)):
            return

        # (addItem se aaya item top-level hota hai, parentItem() yaha call nahi karna:
        #  PySide me ownership gadbad ho jaati hai aur shape scene se gayab ho jaati hai)
        item.setFlags(
            item.flags()
            | QGraphicsItem.GraphicsItemFlag.ItemIsMovable
            | QGraphicsItem.GraphicsItemFlag.ItemIsSelectable
        )


class MiniMap(QGraphicsView):
    """Navigator: neeche-right me chhota preview, same scene dikhata hai."""

    def __init__(self, main):
        super().__init__(main.scene(), main.viewport())
        self.main = main
        self.setFixedSize(220, 160)
        self.setFrameShape(QFrame.Shape.Box)
        self.setInteractive(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        main.viewChanged.connect(self.viewport().update)
        main.scene().changed.connect(self._refit)

    def _refit(self, *_):
        self.fitInView(self.main.contentRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def showEvent(self, e):
        super().showEvent(e)
        self._refit()

    def drawBackground(self, painter, rect):
        painter.fillRect(
            rect, self.main.palette().color(QPalette.ColorRole.Window).darker(112)
        )
        painter.fillRect(self.main.pageRect, QColor("#ffffff"))
        pen = QPen(QColor("#9e9e9e"))
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(self.main.pageRect)

    def drawForeground(self, painter, rect):
        # main view me abhi jo area dikh raha hai
        vr = self.main.mapToScene(self.main.viewport().rect()).boundingRect()
        pen = QPen(QColor("#e53935"))
        pen.setCosmetic(True)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.setBrush(QColor(229, 57, 53, 40))
        painter.drawRect(vr)

    # click / drag karke main view ko wahan le jao
    def _jump(self, e):
        self.main.centerOn(self.mapToScene(e.position().toPoint()))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._jump(e)

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton:
            self._jump(e)

    def wheelEvent(self, e):
        e.accept()


class CanvasView(QGraphicsView):
    PAGE_W, PAGE_H = 794, 1123  # A4 @ 96 dpi
    GRID = 10  # minor grid step (scene units)
    MAJOR_EVERY = 5  # har 5th line major
    viewChanged = Signal()  # scroll / zoom / resize par emit hota hai

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.pageRect = QRectF(0, 0, self.PAGE_W, self.PAGE_H)
        self.showGrid = False  # default me grid band, toolbar button se on hoga
        self.gridOnlyOnPage = False
        self._panning = False
        self._lastPos = QPointF()

        # Workspace ko bada rakho taaki chaaro taraf pan ho sake
        scene.setSceneRect(QRectF(-5000, -5000, 10000, 10000))

        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setFrameShape(QGraphicsView.Shape.NoFrame)

        # transformBox minimap se pehle None rahe (contentRect safe rahe)
        self.transformBox = None

        self.minimap = MiniMap(self)

        # Scale / Rotate handles (selected shapes ke liye)
        self.transformBox = TransformBox(self)

    # ---------- page orientation (toolbar button isi ko call karega) ----------
    def setLandscape(self, landscape: bool):
        w, h = self.PAGE_W, self.PAGE_H  # portrait base size
        if landscape:
            w, h = h, w
        self.pageRect = QRectF(0, 0, w, h)
        self.fitPage()
        self.scene().update()
        self.viewport().update()
        self.minimap._refit()
        self.viewChanged.emit()

    # ---------- grid on/off (toolbar button isi ko call karega) ----------
    def setGridVisible(self, visible: bool):
        self.showGrid = visible
        self.viewport().update()
        self.minimap.viewport().update()

    # ---------- navigator helpers ----------
    def contentRect(self):
        """Page + saare objects ka area (minimap isi ko fit karta hai)."""
        r = QRectF(self.pageRect)
        for it in self.scene().items():
            if it is self.transformBox:
                continue
            r = r.united(it.sceneBoundingRect())
        m = max(r.width(), r.height()) * 0.08
        return r.adjusted(-m, -m, m, m)

    def _placeMinimap(self):
        margin = 12
        vp = self.viewport()
        self.minimap.move(
            vp.width() - self.minimap.width() - margin,
            vp.height() - self.minimap.height() - margin,
        )
        self.minimap.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._placeMinimap()
        self.viewChanged.emit()

    def scrollContentsBy(self, dx, dy):
        super().scrollContentsBy(dx, dy)
        self.viewChanged.emit()

    # ---------- background: pasteboard + page + grid ----------
    def drawBackground(self, painter, rect):
        pal = self.palette()
        pasteboard = pal.color(QPalette.ColorRole.Window).darker(112)
        painter.fillRect(rect, pasteboard)

        # page shadow + page
        painter.fillRect(self.pageRect.translated(4, 4), QColor(0, 0, 0, 50))
        painter.fillRect(self.pageRect, QColor("#ffffff"))

        if self.showGrid:
            self._drawGrid(painter, rect)

        # page border
        pen = QPen(QColor("#9e9e9e"))
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRect(self.pageRect)

    def _drawGrid(self, painter, rect):
        zoom = self.transform().m11()
        step = self.GRID
        while step * zoom < 8:  # zoom out par grid halka kar do
            step *= self.MAJOR_EVERY

        area = rect.intersected(self.pageRect) if self.gridOnlyOnPage else rect
        if area.isEmpty():
            return

        left = math.floor(area.left() / step) * step
        top = math.floor(area.top() / step) * step
        major = step * self.MAJOR_EVERY

        minor_lines, major_lines = [], []
        x = left
        while x <= area.right():
            tgt = (
                major_lines if round(x / step) % self.MAJOR_EVERY == 0 else minor_lines
            )
            tgt.append(QLineF(x, area.top(), x, area.bottom()))
            x += step
        y = top
        while y <= area.bottom():
            tgt = (
                major_lines if round(y / step) % self.MAJOR_EVERY == 0 else minor_lines
            )
            tgt.append(QLineF(area.left(), y, area.right(), y))
            y += step

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        pen = QPen(QColor(0, 0, 0, 22))
        pen.setCosmetic(True)  # zoom karne par bhi 1px hi rahe
        painter.setPen(pen)
        painter.drawLines(minor_lines)

        pen = QPen(QColor(0, 0, 0, 55))
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.drawLines(major_lines)
        painter.restore()

    # ---------- zoom ----------
    def wheelEvent(self, e):
        factor = 1.15 if e.angleDelta().y() > 0 else 1 / 1.15
        new_zoom = self.transform().m11() * factor
        if 0.05 <= new_zoom <= 50:
            self.scale(factor, factor)
            self.viewChanged.emit()

    def fitPage(self):
        self.fitInView(
            self.pageRect.adjusted(-40, -40, 40, 40), Qt.AspectRatioMode.KeepAspectRatio
        )

    def showEvent(self, e):
        super().showEvent(e)
        if not getattr(self, "_fitted", False):
            self._fitted = True
            self.fitPage()

    # ---------- pan (middle mouse) ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.MiddleButton:
            self._panning = True
            self._lastPos = e.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self._panning:
            d = e.position() - self._lastPos
            self._lastPos = e.position()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - int(d.x())
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - int(d.y())
            )
            e.accept()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.MiddleButton and self._panning:
            self._panning = False
            self.unsetCursor()
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_F:  # F = fit page
            self.fitPage()
            self.viewChanged.emit()
        elif e.key() == Qt.Key.Key_M:  # M = navigator show/hide
            self.minimap.setVisible(not self.minimap.isVisible())
        elif e.key() in (
            Qt.Key.Key_Left,
            Qt.Key.Key_Right,
            Qt.Key.Key_Up,
            Qt.Key.Key_Down,
        ):
            # Arrow keys = selected shape ko nudge (Shift = 10 step)
            items = [
                i
                for i in self.scene().selectedItems()
                if i.parentItem() is None and not isinstance(i, QGraphicsProxyWidget)
            ]
            if not items:
                super().keyPressEvent(e)
                return
            step = 10 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
            dx = {Qt.Key.Key_Left: -step, Qt.Key.Key_Right: step}.get(e.key(), 0)
            dy = {Qt.Key.Key_Up: -step, Qt.Key.Key_Down: step}.get(e.key(), 0)
            for i in items:
                i.moveBy(dx, dy)
            e.accept()
        else:
            super().keyPressEvent(e)


class WorkSpaceW(QWidget):

    def startLot(self):
        self.lotTool.start()

    def __init__(self):
        super().__init__()

        self.landscape = False

        self.scene = EditableScene(self)
        self.view = CanvasView(self.scene)

        mainL = QVBoxLayout(self)
        mainL.setContentsMargins(0, 0, 0, 0)
        mainL.addWidget(self.view)

        # Test shapes
        # for x, y, c in [(100, 100, "#ef5350"), (300, 250, "#42a5f5")]:
        #     item = QGraphicsRectItem(0, 0, 150, 100)
        #     item.setPos(x, y)
        #     item.setBrush(QBrush(QColor(c)))

        #     item.setFlags(
        #         QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable
        #         | QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable
        #     )

        #     self.scene.addItem(item)

        self.lotTool = LotTool(self.view)
        
        
        
        

    # Grid ON / OFF
    def setGridVisible(self, visible: bool):
        self.view.setGridVisible(visible)

    # Portrait / Landscape
    def setLandscape(self, landscape: bool):
        self.landscape = landscape
        self.view.setLandscape(landscape)

    # Printer Settings
    def setupPrinter(self, printer):

        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))

        orientation = (
            QPageLayout.Orientation.Landscape
            if self.landscape
            else QPageLayout.Orientation.Portrait
        )

        printer.setPageOrientation(orientation)
        printer.setFullPage(False)

    # Print Page
    def printPage(self, printer):

        # Print me transform handles nahi aane chahiye
        box = self.view.transformBox
        if box is not None:
            box.setVisible(False)

        painter = QPainter()

        if not painter.begin(printer):
            if box is not None:
                box.setVisible(box.F is not None)
            return

        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        target = QRectF(painter.viewport())
        source = self.view.pageRect

        self.scene.render(painter, target, source, Qt.AspectRatioMode.KeepAspectRatio)

        painter.end()

        if box is not None:
            box.setVisible(box.F is not None)

    # Print Preview
    def printPreview(self):

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)

        self.setupPrinter(printer)

        preview = QPrintPreviewDialog(printer, self)

        preview.setWindowTitle("Print Preview - A4")

        preview.paintRequested.connect(self.printPage)

        preview.exec()

    # Actual Print
    def printDocument(self):

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)

        self.setupPrinter(printer)

        dialog = QPrintDialog(printer, self)

        if dialog.exec():
            self.printPage(printer)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = WorkSpaceW()
    w.resize(1100, 750)
    w.show()
    sys.exit(app.exec())