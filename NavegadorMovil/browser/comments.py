"""Panel «Comentarios y sugerencias»: contacto privado por correo y comentarios locales.

La app no envía nada a ningún servidor: los comentarios se guardan en
`datos.sqlite` (tabla `comments`) y solo salen del equipo cuando el usuario
pulsa «Enviar por correo», que abre su programa de correo con el mensaje ya
escrito dirigido a CONTACT_EMAIL.
"""

from __future__ import annotations

from urllib.parse import quote

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .config import (
    APP_NAME,
    COMMENT_KINDS,
    COMMENT_MAX_LENGTH,
    CONTACT_EMAIL,
    OFFICIAL_SITE,
    VERSION,
    YOUTUBE_CHANNEL,
)
from .panels import FullPageOverlay
from .storage import Database
from .urlutils import friendly_time
from .widgets import SettingChoiceRow, clear_layout, confirm, icon_button, text_button


# --------------------------------------------------------------------------- #
# Utilidades de correo (sin interfaz, fáciles de probar)
# --------------------------------------------------------------------------- #

def comment_subject(kind: str, message: str = "") -> str:
    """Asunto del correo para un comentario."""
    resumen = " ".join((message or "").split())
    if len(resumen) > 48:
        resumen = resumen[:47].rstrip() + "…"
    base = f"[{APP_NAME}] {kind}"
    return f"{base}: {resumen}" if resumen else base


def comment_body(message: str, contact: str = "") -> str:
    """Cuerpo del correo con el comentario y la firma de la app."""
    parts = [message.strip()]
    if contact.strip():
        parts.append(f"Contacto para responderte: {contact.strip()}")
    parts.append(f"—\nEnviado desde {APP_NAME} {VERSION} (PC · Windows)")
    return "\n\n".join(parts)


def mailto_url(to: str, subject: str = "", body: str = "") -> str:
    """URL mailto: con destinatario, asunto y cuerpo codificados."""
    url = f"mailto:{to}"
    params: list[str] = []
    if subject:
        params.append("subject=" + quote(subject, safe=""))
    if body:
        params.append("body=" + quote(body, safe=""))
    if params:
        url += "?" + "&".join(params)
    return url


def comment_mailto(kind: str, message: str, contact: str = "") -> str:
    """URL mailto: lista para abrir el correo con un comentario."""
    return mailto_url(CONTACT_EMAIL, comment_subject(kind, message), comment_body(message, contact))


def comment_email_text(kind: str, message: str, contact: str = "") -> str:
    """Texto listo para copiar y pegar en un correo."""
    return "\n".join(
        [
            f"Para: {CONTACT_EMAIL}",
            f"Asunto: {comment_subject(kind, message)}",
            "",
            comment_body(message, contact),
        ]
    )


# --------------------------------------------------------------------------- #
# Fila de comentario guardado
# --------------------------------------------------------------------------- #

class CommentRow(QFrame):
    """Comentario guardado con acciones para enviarlo, copiarlo o eliminarlo."""

    sendRequested = Signal(int)
    copyRequested = Signal(int)
    deleteRequested = Signal(int)

    def __init__(self, row: dict, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("commentItem")
        cid = int(row["id"])
        self.comment_id = cid

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 10, 8)
        layout.setSpacing(6)

        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 4, 0)
        head.setSpacing(6)
        kind = QLabel(str(row.get("kind") or "Sugerencia"))
        kind.setObjectName("commentKind")
        head.addWidget(kind)
        sent = bool(row.get("sent"))
        status = QLabel("Enviado por correo" if sent else "Guardado")
        status.setObjectName("commentStatus")
        status.setProperty("sent", "true" if sent else "false")
        head.addWidget(status)
        head.addStretch(1)
        when = QLabel(friendly_time(float(row.get("created_at") or 0)))
        when.setObjectName("commentMeta")
        head.addWidget(when)
        layout.addLayout(head)

        message = QLabel(str(row.get("message") or ""))
        message.setObjectName("commentMessage")
        message.setWordWrap(True)
        message.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(message)

        contact = str(row.get("contact") or "").strip()
        if contact:
            contact_label = QLabel(f"Respuesta a: {contact}")
            contact_label.setObjectName("commentMeta")
            contact_label.setWordWrap(True)
            contact_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            layout.addWidget(contact_label)

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.setSpacing(2)
        send_btn = icon_button("send", "accent_text", 17, 34, "rowButton", "Enviar este comentario por correo")
        send_btn.clicked.connect(lambda: self.sendRequested.emit(cid))
        copy_btn = icon_button(
            "copy", "text2", 17, 34, "rowButton", "Copiar el comentario para pegarlo en un correo"
        )
        copy_btn.clicked.connect(lambda: self.copyRequested.emit(cid))
        del_btn = icon_button("trash", "muted", 16, 34, "rowButton", "Eliminar este comentario")
        del_btn.clicked.connect(lambda: self.deleteRequested.emit(cid))
        actions.addStretch(1)
        actions.addWidget(send_btn)
        actions.addWidget(copy_btn)
        actions.addWidget(del_btn)
        layout.addLayout(actions)


# --------------------------------------------------------------------------- #
# Panel
# --------------------------------------------------------------------------- #

class CommentsPanel(FullPageOverlay):
    """Contacto privado por correo y comentarios guardados solo en este equipo."""

    notified = Signal(str)
    commentsChanged = Signal()

    def __init__(self, db: Database, parent: QWidget | None = None):
        super().__init__("Comentarios", parent)
        self.db = db

        self.clear_btn = text_button("Borrar todos", danger=True)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setToolTip("Borrar todos los comentarios guardados en este dispositivo")
        self.clear_btn.clicked.connect(self._clear_all)
        self.clear_btn.hide()
        self.add_header_action(self.clear_btn)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("panelScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.viewport().setAutoFillBackground(False)
        content = QWidget()
        content.setObjectName("panelContent")
        content.setAutoFillBackground(False)
        self.form = QVBoxLayout(content)
        self.form.setContentsMargins(16, 12, 16, 28)
        self.form.setSpacing(8)
        self.scroll.setWidget(content)
        self.body.addWidget(self.scroll, 1)

        self._build_contact()
        self._build_form()
        self._build_saved()
        self.form.addStretch(1)

    # ------------------------------------------------------------------ #
    # Construcción
    # ------------------------------------------------------------------ #
    def _section(self, text: str) -> QLabel:
        label = QLabel(text.upper())
        label.setObjectName("sectionLabel")
        label.setContentsMargins(4, 8, 4, 0)
        return label

    def _build_contact(self) -> None:
        card = QFrame()
        card.setObjectName("contactCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(8)

        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(10)
        icon_wrap = QLabel()
        icon_wrap.setObjectName("contactIcon")
        icon_wrap.setFixedSize(44, 44)
        icon_wrap.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons.apply_icon(icon_wrap, "mail", "on_accent", 22, color="#FFFFFF")
        titles = QVBoxLayout()
        titles.setContentsMargins(0, 0, 0, 0)
        titles.setSpacing(1)
        title = QLabel("Escríbeme al privado")
        title.setObjectName("contactTitle")
        sub = QLabel("Comentarios, sugerencias, errores o felicitaciones")
        sub.setObjectName("contactSub")
        sub.setWordWrap(True)
        titles.addWidget(title)
        titles.addWidget(sub)
        head.addWidget(icon_wrap)
        head.addLayout(titles, 1)
        lay.addLayout(head)

        text = QLabel(
            "¿Quieres contarme algo en privado? Escríbeme directamente a mi correo: solo yo lo leo."
        )
        text.setObjectName("contactText")
        text.setWordWrap(True)
        lay.addWidget(text)

        email = QLabel(CONTACT_EMAIL)
        email.setObjectName("contactEmail")
        email.setAlignment(Qt.AlignmentFlag.AlignCenter)
        email.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        email.setToolTip("Selecciona el texto para copiarlo o pulsa «Copiar correo»")
        lay.addWidget(email)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 2, 0, 0)
        buttons.setSpacing(8)
        self.email_btn = QPushButton("Escribir correo")
        self.email_btn.setObjectName("primaryButton")
        self.email_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.email_btn.setToolTip("Abre tu aplicación de correo con un mensaje nuevo a " + CONTACT_EMAIL)
        self.email_btn.clicked.connect(self._compose_email)
        self.copy_email_btn = QPushButton("Copiar correo")
        self.copy_email_btn.setObjectName("secondaryButton")
        self.copy_email_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_email_btn.setToolTip("Copiar mi dirección de correo al portapapeles")
        self.copy_email_btn.clicked.connect(self._copy_email)
        buttons.addWidget(self.email_btn, 1)
        buttons.addWidget(self.copy_email_btn, 1)
        lay.addLayout(buttons)

        site = OFFICIAL_SITE.replace("https://", "").replace("http://", "")
        note = QLabel(f"Web oficial: {site} · YouTube: @NavegadorMovil")
        note.setObjectName("contactNote")
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        note.setToolTip(YOUTUBE_CHANNEL)
        lay.addWidget(note)

        self.form.addWidget(card)

    def _build_form(self) -> None:
        self.form.addWidget(self._section("Escribe tu comentario"))
        card = QFrame()
        card.setObjectName("settingsCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 12)
        lay.setSpacing(8)

        self.kind_row = SettingChoiceRow("Tipo", [(kind, kind) for kind in COMMENT_KINDS], COMMENT_KINDS[0])
        lay.addWidget(self.kind_row)

        message_title = QLabel("Tu comentario")
        message_title.setObjectName("settingTitle")
        message_title.setContentsMargins(4, 2, 4, 0)
        lay.addWidget(message_title)
        self.message_edit = QPlainTextEdit()
        self.message_edit.setObjectName("commentInput")
        self.message_edit.setPlaceholderText("Cuéntame qué piensas, qué mejorarías o qué error encontraste…")
        self.message_edit.setFixedHeight(118)
        self.message_edit.setTabChangesFocus(True)
        self.message_edit.textChanged.connect(self._on_message_changed)
        lay.addWidget(self.message_edit)

        counter_row = QHBoxLayout()
        counter_row.setContentsMargins(4, 0, 4, 0)
        counter_row.setSpacing(6)
        counter_row.addStretch(1)
        self.counter = QLabel(f"0 / {COMMENT_MAX_LENGTH}")
        self.counter.setObjectName("commentMeta")
        counter_row.addWidget(self.counter)
        lay.addLayout(counter_row)

        self.contact_edit = QLineEdit()
        self.contact_edit.setObjectName("formInput")
        self.contact_edit.setPlaceholderText("Tu correo o usuario (opcional, para responderte)")
        self.contact_edit.setMaxLength(120)
        self.contact_edit.setContentsMargins(4, 0, 4, 0)
        lay.addWidget(self.contact_edit)

        self.error_label = QLabel("")
        self.error_label.setObjectName("settingError")
        self.error_label.setWordWrap(True)
        self.error_label.setContentsMargins(4, 0, 4, 0)
        self.error_label.hide()
        lay.addWidget(self.error_label)

        hint = QLabel(
            "Se guarda solo en este dispositivo. Al pulsar «Enviar por correo» se abrirá tu aplicación "
            "de correo con el mensaje ya escrito; la app no envía nada por su cuenta."
        )
        hint.setObjectName("settingHint")
        hint.setWordWrap(True)
        hint.setContentsMargins(4, 0, 4, 0)
        lay.addWidget(hint)

        buttons = QHBoxLayout()
        buttons.setContentsMargins(0, 2, 0, 0)
        buttons.setSpacing(8)
        self.save_btn = QPushButton("Guardar")
        self.save_btn.setObjectName("secondaryButton")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setToolTip("Guardar el comentario en este dispositivo sin enviarlo")
        self.save_btn.clicked.connect(self._save_draft)
        self.send_btn = QPushButton("Enviar por correo")
        self.send_btn.setObjectName("primaryButton")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.setToolTip(
            "Guardar el comentario y abrir tu correo con el mensaje listo para enviar a " + CONTACT_EMAIL
        )
        self.send_btn.clicked.connect(self._send_new)
        buttons.addWidget(self.save_btn)
        buttons.addStretch(1)
        buttons.addWidget(self.send_btn)
        lay.addLayout(buttons)

        self.form.addWidget(card)

    def _build_saved(self) -> None:
        head = QHBoxLayout()
        head.setContentsMargins(4, 8, 4, 0)
        head.setSpacing(6)
        title = QLabel("Tus comentarios")
        title.setObjectName("groupHeading")
        self.count_badge = QLabel("0")
        self.count_badge.setObjectName("countBadge")
        self.count_badge.setToolTip("Comentarios guardados en este dispositivo")
        head.addWidget(title)
        head.addWidget(self.count_badge)
        head.addStretch(1)
        self.form.addLayout(head)
        self.list_layout = QVBoxLayout()
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(8)
        self.form.addLayout(self.list_layout)

    # ------------------------------------------------------------------ #
    # Apertura y listado
    # ------------------------------------------------------------------ #
    def on_open(self) -> None:
        self.kind_row.set_value(COMMENT_KINDS[0])
        self.message_edit.clear()
        self.contact_edit.clear()
        self.error_label.hide()
        self._update_counter()
        self.scroll.verticalScrollBar().setValue(0)
        self.populate()

    def populate(self) -> None:
        rows = self.db.list_comments()
        self.count_badge.setText(str(len(rows)))
        self.clear_btn.setVisible(bool(rows))
        clear_layout(self.list_layout)
        if not rows:
            empty = QFrame()
            empty.setObjectName("settingsCard")
            lay = QVBoxLayout(empty)
            lay.setContentsMargins(16, 14, 16, 14)
            lay.setSpacing(4)
            title = QLabel("Todavía no has guardado comentarios")
            title.setObjectName("settingTitle")
            hint = QLabel(
                "Escribe uno arriba y pulsa «Enviar por correo» o «Guardar». "
                "Los comentarios se quedan solo en este dispositivo."
            )
            hint.setObjectName("settingHint")
            hint.setWordWrap(True)
            lay.addWidget(title)
            lay.addWidget(hint)
            self.list_layout.addWidget(empty)
            return
        for row in rows:
            item = CommentRow(row)
            item.sendRequested.connect(self._send_saved)
            item.copyRequested.connect(self._copy_saved)
            item.deleteRequested.connect(self._delete_saved)
            self.list_layout.addWidget(item)

    # ------------------------------------------------------------------ #
    # Formulario
    # ------------------------------------------------------------------ #
    def _update_counter(self) -> None:
        length = len(self.message_edit.toPlainText())
        self.counter.setText(f"{length} / {COMMENT_MAX_LENGTH}")

    def _on_message_changed(self) -> None:
        text = self.message_edit.toPlainText()
        if len(text) > COMMENT_MAX_LENGTH:
            cursor = self.message_edit.textCursor()
            position = min(cursor.position(), COMMENT_MAX_LENGTH)
            self.message_edit.blockSignals(True)
            self.message_edit.setPlainText(text[:COMMENT_MAX_LENGTH])
            cursor = self.message_edit.textCursor()
            cursor.setPosition(position)
            self.message_edit.setTextCursor(cursor)
            self.message_edit.blockSignals(False)
        self._update_counter()
        if self.error_label.isVisible():
            self.error_label.hide()

    def _read_form(self) -> dict | None:
        message = self.message_edit.toPlainText().strip()
        if not message:
            self.error_label.setText("Escribe tu comentario antes de continuar.")
            self.error_label.show()
            self.message_edit.setFocus()
            return None
        if len(message) > COMMENT_MAX_LENGTH:
            self.error_label.setText(
                f"El comentario es demasiado largo (máximo {COMMENT_MAX_LENGTH} caracteres)."
            )
            self.error_label.show()
            return None
        return {
            "kind": self.kind_row.value(),
            "message": message,
            "contact": self.contact_edit.text().strip(),
        }

    def _reset_form(self) -> None:
        self.kind_row.set_value(COMMENT_KINDS[0])
        self.message_edit.clear()
        self.contact_edit.clear()
        self.error_label.hide()
        self._update_counter()

    def _save_comment(self, data: dict) -> dict:
        cid = self.db.add_comment(data["kind"], data["message"], data["contact"])
        self.commentsChanged.emit()
        row = self.db.get_comment(cid)
        if row is None:
            row = {"id": cid, "sent": 0, **data}
        return row

    # ------------------------------------------------------------------ #
    # Correo
    # ------------------------------------------------------------------ #
    @staticmethod
    def _open_mailto(url: str) -> bool:
        try:
            return bool(QDesktopServices.openUrl(QUrl(url)))
        except Exception:
            return False

    @staticmethod
    def _copy_to_clipboard(text: str) -> None:
        try:
            clipboard = QApplication.clipboard()
            if clipboard is not None:
                clipboard.setText(text)
        except Exception:
            pass

    def _compose_email(self) -> None:
        subject = f"[{APP_NAME}] Contacto"
        body = f"Hola:\n\n\n—\nEnviado desde {APP_NAME} {VERSION} (PC · Windows)"
        if self._open_mailto(mailto_url(CONTACT_EMAIL, subject, body)):
            self.notified.emit("Se abrió tu aplicación de correo.")
        else:
            self._copy_to_clipboard(CONTACT_EMAIL)
            self.notified.emit(f"No se pudo abrir el correo. Dirección copiada: {CONTACT_EMAIL}")

    def _copy_email(self) -> None:
        self._copy_to_clipboard(CONTACT_EMAIL)
        self.notified.emit(f"Correo copiado: {CONTACT_EMAIL}")

    def _send_new(self) -> None:
        data = self._read_form()
        if data is None:
            return
        comment = self._save_comment(data)
        self._reset_form()
        url = comment_mailto(comment["kind"], comment["message"], comment.get("contact", ""))
        if self._open_mailto(url):
            self.db.mark_comment_sent(int(comment["id"]))
            self.commentsChanged.emit()
            self.notified.emit("Comentario guardado. Se abrió tu aplicación de correo.")
        else:
            self._copy_to_clipboard(
                comment_email_text(comment["kind"], comment["message"], comment.get("contact", ""))
            )
            self.notified.emit(
                f"No se pudo abrir el correo. El mensaje se copió; envíalo a {CONTACT_EMAIL}."
            )
        self.populate()

    def _save_draft(self) -> None:
        data = self._read_form()
        if data is None:
            return
        self._save_comment(data)
        self._reset_form()
        self.populate()
        self.notified.emit("Comentario guardado en este dispositivo.")

    # ------------------------------------------------------------------ #
    # Acciones sobre comentarios guardados
    # ------------------------------------------------------------------ #
    def _send_saved(self, comment_id: int) -> None:
        comment = self.db.get_comment(int(comment_id))
        if comment is None:
            self.populate()
            return
        url = comment_mailto(comment["kind"], comment["message"], comment.get("contact", ""))
        if self._open_mailto(url):
            self.db.mark_comment_sent(int(comment_id))
            self.commentsChanged.emit()
            self.notified.emit("Se abrió tu aplicación de correo con el comentario.")
        else:
            self._copy_to_clipboard(
                comment_email_text(comment["kind"], comment["message"], comment.get("contact", ""))
            )
            self.notified.emit(
                f"No se pudo abrir el correo. Se copió el mensaje; envíalo a {CONTACT_EMAIL}."
            )
        self.populate()

    def _copy_saved(self, comment_id: int) -> None:
        comment = self.db.get_comment(int(comment_id))
        if comment is None:
            self.populate()
            return
        self._copy_to_clipboard(
            comment_email_text(comment["kind"], comment["message"], comment.get("contact", ""))
        )
        self.notified.emit(f"Comentario copiado. Pégalo en un correo a {CONTACT_EMAIL}.")

    def _delete_saved(self, comment_id: int) -> None:
        comment = self.db.get_comment(int(comment_id))
        if comment is None:
            self.populate()
            return
        preview = " ".join(comment["message"].split())
        if len(preview) > 60:
            preview = preview[:59].rstrip() + "…"
        ok = confirm(
            self,
            "Eliminar comentario",
            f"¿Eliminar este comentario guardado?\n\n«{preview}»\n\nEsta acción no se puede deshacer.",
            "Eliminar",
            danger=True,
        )
        if not ok:
            return
        self.db.delete_comment(int(comment_id))
        self.commentsChanged.emit()
        self.populate()
        self.notified.emit("Comentario eliminado.")

    def _clear_all(self) -> None:
        if self.db.comment_count() == 0:
            return
        ok = confirm(
            self,
            "Borrar comentarios",
            "Se borrarán todos los comentarios guardados en este dispositivo.\n\n"
            "Esta acción no se puede deshacer.",
            "Borrar todo",
            danger=True,
        )
        if not ok:
            return
        self.db.clear_comments()
        self.commentsChanged.emit()
        self.populate()
        self.notified.emit("Comentarios borrados.")
