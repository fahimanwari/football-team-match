"""Football pitch visualization — QPainter replacement for the Tkinter Canvas
drawing (draw_football_field / draw_team_formation in the old app.py).
"""

from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QColor, QPen, QFont
from PySide6.QtCore import Qt, QRectF, QPointF

from ui_qt.formation_layout import assign_positions, ROLE_COLOR

PITCH_GREEN = QColor("#2e7d32")
LINE_COLOR = QColor("#ffffff")
PLAYER_RADIUS = 12


class FootballFieldWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(380)
        self.team1_players = []
        self.team1_formation = "4-4-2"
        self.team2_players = []
        self.team2_formation = "4-4-2"

    def set_teams(self, team1_players, team1_formation, team2_players, team2_formation):
        self.team1_players = team1_players
        self.team1_formation = team1_formation
        self.team2_players = team2_players
        self.team2_formation = team2_formation
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(10, 10, -10, -10)
        self._draw_pitch(painter, rect)
        self._draw_team(painter, rect, self.team1_players, self.team1_formation, mirrored=False)
        self._draw_team(painter, rect, self.team2_players, self.team2_formation, mirrored=True)

    def _draw_pitch(self, painter: QPainter, rect: QRectF):
        painter.fillRect(rect, PITCH_GREEN)
        pen = QPen(LINE_COLOR, 2)
        painter.setPen(pen)
        painter.drawRect(rect)

        center_x = rect.center().x()
        painter.drawLine(int(center_x), rect.top(), int(center_x), rect.bottom())
        radius = min(rect.width(), rect.height()) * 0.12
        painter.drawEllipse(QPointF(center_x, rect.center().y()), radius, radius)

        # Penalty boxes (simplified)
        box_w = rect.width() * 0.15
        box_h = rect.height() * 0.5
        painter.drawRect(QRectF(rect.left(), rect.center().y() - box_h / 2, box_w, box_h))
        painter.drawRect(QRectF(rect.right() - box_w, rect.center().y() - box_h / 2, box_w, box_h))

    def _draw_team(self, painter: QPainter, rect: QRectF, players, formation, mirrored: bool):
        if not players:
            return
        assignments = assign_positions(players, formation)
        font = QFont()
        font.setPointSize(8)
        painter.setFont(font)

        for player, (fx, fy) in assignments:
            x_fraction = (1 - fx) if mirrored else fx
            x = rect.left() + x_fraction * rect.width()
            y = rect.top() + fy * rect.height()

            role = player.get('pos', 'MID')
            color = QColor(ROLE_COLOR.get(role, '#fb8c00'))
            painter.setPen(QPen(Qt.black, 1))
            painter.setBrush(color)
            painter.drawEllipse(QPointF(x, y), PLAYER_RADIUS, PLAYER_RADIUS)

            painter.setPen(QPen(Qt.white, 1))
            label = player.get('name', '')
            text_rect = QRectF(x - 40, y + PLAYER_RADIUS + 2, 80, 14)
            painter.drawText(text_rect, Qt.AlignCenter, label)
