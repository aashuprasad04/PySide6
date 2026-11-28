import math
import weakref

from shiboken6 import isValid

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPen, QPolygonF, QTransform
from PySide6.QtWidgets import QGraphicsItem, QGraphicsProxyWidget

# Handle indexes
TL, T, TR, R, BR, B, BL, L, ROT = range(9)

CURSORS = {
    TL: Qt.CursorShape.SizeFDiagCursor,
    BR: Qt.CursorShape.SizeFDiagCursor,
    TR: Qt.CursorShape.SizeBDiagCursor,
    BL: Qt.CursorShape.SizeBDiagCursor,
    T: Qt.CursorShape.SizeVerCursor,
    B: Qt.CursorShape.SizeVerCursor,
    L: Qt.CursorShape.SizeHorCursor,
    R: Qt.CursorShape.SizeHorCursor,
    ROT: Qt.CursorShape.PointingHandCursor,
}


def _ratio(p, a, h):
    d = h - a
    return (p - a) / d if abs(d) > 1e-9 else 1.0


def _clamp(s):
    if abs(s) < 0.01:
        return 0.01 if s >= 0 else -0.01
    return s


class TransformBox(QGraphicsItem):
    """
    CorelDraw jaisa transform box.

    - Corner handle drag  : poora shape proportional scale (Shift = free scale)
    - Middle handle drag  : sirf ek side scale (opposite side fixed)
    - Upar wala gol handle: rotate (Shift = 15 degree snap)
    """

    HANDLE_PX = 9  # handle size (screen pixels)
    ROT_OFFSET_PX = 26  # rotate handle distance (screen pixels)

    def __init__(self, view):
        super().__init__()

        # weak reference: view <-> item ka Python cycle na bane (exit par crash se bachne ke liye)
        self._viewRef = weakref.ref(view)

        self.F = None  # frame transform (local -> scene)
        self.R = QRectF()  # frame rect (local)
        self.zoom = 1.0

        self._drag = False
        self.handle = None

        self.setZValue(1_000_000)
        self.setAcceptHoverEvents(True)
        self.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)

        scene = view.scene()
        scene.addItem(self)

        scene.selectionChanged.connect(self.refresh)
        scene.changed.connect(lambda *_: self.refresh())
        view.viewChanged.connect(self.refresh)

        self.setVisible(False)

    @property
    def view(self):
        return self._viewRef()

    # ---------------------------------
    # Which items are transformed
    # ---------------------------------

    def targets(self):
        scene = self.scene()
        if scene is None:
            return []

        out = []
        for it in scene.selectedItems():
            if it is self:
                continue
            if it.parentItem() is not None:
                continue
            if isinstance(it, QGraphicsProxyWidget):
                continue
            out.append(it)
        return out

    # ---------------------------------
    # Frame (box) calculation
    # ---------------------------------

    def refresh(self):
        # Scene/view band hote waqt signal aaye to ignore karo
        if not isValid(self) or self.scene() is None or self.view is None:
            return

        if self._drag:
            return

        items = self.targets()

        if not items:
            if self.F is not None:
                self.prepareGeometryChange()
                self.F = None
                self.setVisible(False)
            return

        if len(items) == 1:
            it = items[0]
            F = QTransform(it.sceneTransform())
            Rr = it.boundingRect().united(it.childrenBoundingRect())
        else:
            F = QTransform()
            Rr = items[0].sceneBoundingRect()
            for it in items[1:]:
                Rr = Rr.united(it.sceneBoundingRect())

        zoom = max(self.view.transform().m11(), 1e-6)

        if (
            self.F is not None
            and F == self.F
            and Rr == self.R
            and zoom == self.zoom
        ):
            return

        self.prepareGeometryChange()
        self.F = F
        self.R = QRectF(Rr)
        self.zoom = zoom
        self.setVisible(True)
        self.update()

    # ---------------------------------
    # Handle positions (scene coords)
    # ---------------------------------

    def _localPoints(self, r=None):
        r = r if r is not None else self.R
        cx = r.center().x()
        cy = r.center().y()
        return [
            r.topLeft(),
            QPointF(cx, r.top()),
            r.topRight(),
            QPointF(r.right(), cy),
            r.bottomRight(),
            QPointF(cx, r.bottom()),
            r.bottomLeft(),
            QPointF(r.left(), cy),
        ]

    def handlePoints(self):
        local = self._localPoints()
        pts = [self.F.map(p) for p in local]

        # rotate handle: top-center ke bahar
        top = pts[T]
        up = self.F.map(QPointF(local[T].x(), local[T].y() - 1)) - top
        ln = math.hypot(up.x(), up.y())

        if ln == 0:
            dx, dy = 0.0, -1.0
        else:
            dx, dy = up.x() / ln, up.y() / ln

        off = self.ROT_OFFSET_PX / self.zoom
        pts.append(QPointF(top.x() + dx * off, top.y() + dy * off))

        return pts

    def _hs(self):
        return self.HANDLE_PX / self.zoom

    # ---------------------------------
    # QGraphicsItem API
    # ---------------------------------

    def boundingRect(self):
        if self.F is None:
            return QRectF()

        pts = self.handlePoints()
        xs = [p.x() for p in pts]
        ys = [p.y() for p in pts]

        m = self._hs() * 2

        return QRectF(
            min(xs) - m,
            min(ys) - m,
            max(xs) - min(xs) + 2 * m,
            max(ys) - min(ys) + 2 * m,
        )

    def shape(self):
        # Sirf handles clickable, baaki jagah click neeche ke item ko milega
        path = QPainterPath()

        if self.F is None:
            return path

        hs = self._hs() * 1.6

        for p in self.handlePoints():
            path.addRect(QRectF(p.x() - hs / 2, p.y() - hs / 2, hs, hs))

        return path

    def paint(self, painter, option, widget=None):
        if self.F is None:
            return

        pts = self.handlePoints()
        hs = self._hs()

        # Box outline
        pen = QPen(QColor("#2784df"))
        pen.setCosmetic(True)
        pen.setStyle(Qt.PenStyle.DashLine)

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        painter.drawPolygon(
            QPolygonF([pts[TL], pts[TR], pts[BR], pts[BL]])
        )

        # Line to rotate handle
        solid = QPen(QColor("#2784df"))
        solid.setCosmetic(True)

        painter.setPen(solid)
        painter.drawLine(pts[T], pts[ROT])

        painter.setBrush(QBrush(QColor("white")))

        # 8 resize handles
        for i in range(8):
            p = pts[i]
            painter.drawRect(
                QRectF(p.x() - hs / 2, p.y() - hs / 2, hs, hs)
            )

        # rotate handle
        p = pts[ROT]
        painter.setBrush(QBrush(QColor("#2784df")))
        painter.drawEllipse(p, hs * 0.6, hs * 0.6)

    # ---------------------------------
    # Hit test
    # ---------------------------------

    def _handleAt(self, pos):
        if self.F is None:
            return None

        tol = self._hs() * 0.8

        best = None
        best_d = None

        for i, p in enumerate(self.handlePoints()):
            d = math.hypot(p.x() - pos.x(), p.y() - pos.y())
            if d <= tol and (best_d is None or d < best_d):
                best, best_d = i, d

        return best

    def hoverMoveEvent(self, e):
        h = self._handleAt(e.scenePos())

        if h is None:
            self.unsetCursor()
        else:
            self.setCursor(CURSORS[h])

        super().hoverMoveEvent(e)

    # ---------------------------------
    # Mouse
    # ---------------------------------

    def mousePressEvent(self, e):
        h = self._handleAt(e.scenePos())

        if h is None or self.F is None:
            e.ignore()
            return

        Finv, ok = self.F.inverted()

        if not ok:
            e.ignore()
            return

        items = self.targets()

        if not items:
            e.ignore()
            return

        self.handle = h
        self.F0 = QTransform(self.F)
        self.Finv0 = Finv
        self.R0 = QRectF(self.R)

        self.initial = [(it, QTransform(it.sceneTransform())) for it in items]

        if h == ROT:
            self.center = self.F0.map(self.R0.center())
            p = e.scenePos()
            self.a0 = math.degrees(
                math.atan2(p.y() - self.center.y(), p.x() - self.center.x())
            )
        else:
            pts = self._localPoints(self.R0)
            self.hpt = pts[h]
            self.anchor = pts[(h + 4) % 8]

        self._drag = True
        e.accept()

    def mouseMoveEvent(self, e):
        if not self._drag:
            e.ignore()
            return

        shift = bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        pos = e.scenePos()

        if self.handle == ROT:
            ang = math.degrees(
                math.atan2(pos.y() - self.center.y(), pos.x() - self.center.x())
            )
            delta = ang - self.a0

            if shift:
                delta = round(delta / 15.0) * 15.0

            tr = (
                QTransform()
                .translate(self.center.x(), self.center.y())
                .rotate(delta)
                .translate(-self.center.x(), -self.center.y())
            )

        else:
            p = self.Finv0.map(pos)
            a = self.anchor
            h = self.hpt

            if self.handle in (T, B):
                sx = 1.0
                sy = _ratio(p.y(), a.y(), h.y())

            elif self.handle in (L, R):
                sx = _ratio(p.x(), a.x(), h.x())
                sy = 1.0

            else:
                if shift:
                    # Free (non-proportional) corner scale
                    sx = _ratio(p.x(), a.x(), h.x())
                    sy = _ratio(p.y(), a.y(), h.y())
                else:
                    # Proportional corner scale
                    vx, vy = h.x() - a.x(), h.y() - a.y()
                    wx, wy = p.x() - a.x(), p.y() - a.y()
                    l2 = vx * vx + vy * vy
                    s = (wx * vx + wy * vy) / l2 if l2 else 1.0
                    sx = sy = s

            sx, sy = _clamp(sx), _clamp(sy)

            S = (
                QTransform()
                .translate(a.x(), a.y())
                .scale(sx, sy)
                .translate(-a.x(), -a.y())
            )

            # local frame me scale -> scene space transform
            tr = self.Finv0 * S * self.F0

        # Items par apply
        for it, M0 in self.initial:
            M = M0 * tr

            it.setTransform(
                QTransform(
                    M.m11(), M.m12(), M.m13(),
                    M.m21(), M.m22(), M.m23(),
                    0.0, 0.0, M.m33(),
                )
            )
            it.setPos(M.dx(), M.dy())

        # Box ko bhi saath update karo
        self.prepareGeometryChange()
        self.F = self.F0 * tr
        self.update()

        e.accept()

    def mouseReleaseEvent(self, e):
        if not self._drag:
            e.ignore()
            return

        self._drag = False
        self.handle = None

        self.refresh()

        e.accept()