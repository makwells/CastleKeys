import sqlite3
from PySide6.QtCore import QObject, QEvent, Signal, Qt
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QFrame, QMessageBox
from src.models.database import database
from src.views.ui.pages.passwords_page import Passwords_page


class Favorites_page(Passwords_page):
    open_requested = Signal(int)
    favorites_changed = Signal()

    def __init__(self):
        QObject.__init__(self)
        self.favorites_changed.connect(self.refresh)
        self.favorites_widget = QWidget()
        self.favorites_widget.setObjectName("RightWorkspace")
        self.favorites_widget.installEventFilter(self)
        layout = QVBoxLayout(self.favorites_widget)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.title = QLabel("Favorite passwords")
        self.title.setStyleSheet("font-size: 24pt;")
        title_widget = QWidget()
        title_layout = QHBoxLayout(title_widget)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.addWidget(self.title)
        title_layout.addStretch()
        layout.addWidget(title_widget)
        self.empty_label = QLabel("Пока нет избранных паролей. Нажмите сердечко у записи в All passwords.")
        self.empty_label.setWordWrap(True)
        layout.addWidget(self.empty_label)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.cards_widget = QWidget()
        self.cards_widget.setStyleSheet("background-color: #111;")
        self.cards_layout = QVBoxLayout(self.cards_widget)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(8)
        self.scroll_area.setWidget(self.cards_widget)
        layout.addWidget(self.scroll_area, 1)

    def eventFilter(self, obj, event):
        if obj is self.favorites_widget and event.type() == QEvent.Type.Show:
            self.refresh()
        open_card = (
            event.type() == QEvent.Type.MouseButtonRelease
            and event.button() == Qt.MouseButton.LeftButton
        ) or (
            event.type() == QEvent.Type.KeyPress
            and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space)
        )
        if open_card:
            entry_id = obj.property("entry_id")
            if entry_id is not None:
                self.open_requested.emit(entry_id)
                return True
        return QObject.eventFilter(self, obj, event)

    def refresh(self):
        try:
            rows = database.get_favorite_passwords()
        except (sqlite3.Error, RuntimeError):
            QMessageBox.warning(self.favorites_widget, "Ошибка", "Не удалось загрузить избранное.")
            return
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        self.title.setText("Favorite passwords")
        self.empty_label.setVisible(not rows)
        self.scroll_area.setVisible(bool(rows))
        for entry_id, service, url, created_at in rows:
            card = self.all_passwords_page_add_section(
                entry_id, service, url or "", created_at or "",
            )
            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch()

    def toggle_favorite(self, entry_id, enabled, button):
        if not database.set_favorite(entry_id, enabled):
            button.setChecked(not enabled)
            self.update_favorite_button(button)
            QMessageBox.warning(self.favorites_widget, "Ошибка", "Не удалось изменить избранное.")
            return
        self.update_favorite_button(button)
        self.favorites_changed.emit()

    def remove_favorite(self, entry_id):
        if not database.set_favorite(entry_id, False):
            QMessageBox.warning(self.favorites_widget, "Ошибка", "Не удалось убрать запись из избранного.")
            return
        self.refresh()
        self.favorites_changed.emit()
