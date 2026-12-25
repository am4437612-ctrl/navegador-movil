"""Temas (claro / oscuro) y hoja de estilos global de la aplicación."""

from __future__ import annotations

import re
from typing import Any

LIGHT: dict[str, str] = {
    "bg": "#F3F5FA",
    "surface": "#FFFFFF",
    "surface2": "#EDF0F7",
    "surface3": "#E1E6F0",
    "text": "#111827",
    "text2": "#4B5563",
    "muted": "#8A93A6",
    "border": "#E3E8F1",
    "scroll": "#C4CCDA",
    "accent": "#3566F0",
    "accent_hover": "#2A55D3",
    "accent_text": "#2B5CE0",
    "accent_soft": "#E8EFFF",
    "on_accent": "#FFFFFF",
    "danger": "#DC3D43",
    "danger_soft": "#FDECEC",
    "amber": "#F0A020",
    "success": "#1E9E6A",
    "private": "#6B46E5",
    "private_bar": "#EFE9FF",
    "private_bar_text": "#3D248F",
    "private_pill": "#FFFFFF",
    "private_pill_border": "#DCD0FB",
    "private_muted": "#7664A9",
    "private_surface": "#F6F3FF",
    "private_card": "#FFFFFF",
    "private_soft": "#EFE8FF",
    "private_accent": "#6B46E5",
    "private_accent_hover": "#5835D1",
    "private_on_accent": "#FFFFFF",
    "hero_a": "#2E5BEA",
    "hero_b": "#595AF4",
    "hero_c": "#8B4DFF",
    "hero_private_a": "#3B1E86",
    "hero_private_b": "#5B37D6",
    "hero_private_c": "#8F48F0",
    "scrim": "rgba(10, 15, 30, 0.45)",
    "toast_bg": "#111827",
    "toast_text": "#FFFFFF",
    "preview_bg": "#E8ECF4",
    "card_shadow": "#DDE3EE",
}

DARK: dict[str, str] = {
    "bg": "#0C0E13",
    "surface": "#151821",
    "surface2": "#1D212C",
    "surface3": "#282D3B",
    "text": "#F2F4F9",
    "text2": "#B4BCCB",
    "muted": "#7F889B",
    "border": "#252A36",
    "scroll": "#3A4153",
    "accent": "#3566F0",
    "accent_hover": "#4A75F5",
    "accent_text": "#8FA9FF",
    "accent_soft": "#1D294B",
    "on_accent": "#FFFFFF",
    "danger": "#FF6B6E",
    "danger_soft": "#3A1D21",
    "amber": "#FFC14D",
    "success": "#3DDC97",
    "private": "#A98BFF",
    "private_bar": "#1D1631",
    "private_bar_text": "#EBE4FF",
    "private_pill": "#2A2145",
    "private_pill_border": "#3E3360",
    "private_muted": "#AC9FD2",
    "private_surface": "#100D1B",
    "private_card": "#1B1629",
    "private_soft": "#2B2147",
    "private_accent": "#A98BFF",
    "private_accent_hover": "#BBA3FF",
    "private_on_accent": "#160F2B",
    "hero_a": "#2E5BEA",
    "hero_b": "#595AF4",
    "hero_c": "#8B4DFF",
    "hero_private_a": "#3B1E86",
    "hero_private_b": "#5B37D6",
    "hero_private_c": "#8F48F0",
    "scrim": "rgba(0, 0, 0, 0.6)",
    "toast_bg": "#E9ECF5",
    "toast_text": "#111827",
    "preview_bg": "#1D212C",
    "card_shadow": "#0B0D11",
}

_active = "light"


def set_active_theme(name: str) -> None:
    global _active
    _active = "dark" if name == "dark" else "light"


def active_theme() -> str:
    return _active


def colors() -> dict[str, str]:
    return DARK if _active == "dark" else LIGHT


def system_is_dark() -> bool:
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QGuiApplication

        app = QGuiApplication.instance()
        if app is not None:
            return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        pass
    return False


def resolve_theme(setting: str | None) -> str:
    if setting == "dark":
        return "dark"
    if setting == "light":
        return "light"
    return "dark" if system_is_dark() else "light"


_QSS_TEMPLATE = r"""
/* ===================== Base ===================== */
QWidget {
    color: @text@;
    font-family: "Segoe UI", "Inter", "Roboto", sans-serif;
    font-size: 14px;
}
QWidget#root, QMainWindow {
    background: @bg@;
}
QToolTip {
    background: @surface@;
    color: @text@;
    border: 1px solid @border@;
    padding: 5px 8px;
    border-radius: 6px;
}

/* ===================== Barras superior e inferior ===================== */
QFrame#topBar {
    background: @surface@;
    border-bottom: 1px solid @border@;
}
QFrame#topBar[private="true"] {
    background: @private_bar@;
    border-bottom: 1px solid @private_pill_border@;
}
QFrame#addressPill {
    background: @surface2@;
    border: 1px solid transparent;
    border-radius: 22px;
}
QFrame#addressPill[focused="true"] {
    background: @surface@;
    border: 1px solid @accent@;
}
QFrame#topBar[private="true"] QFrame#addressPill {
    background: @private_pill@;
    border: 1px solid @private_pill_border@;
}
QFrame#topBar[private="true"] QFrame#addressPill[focused="true"] {
    border: 1px solid @private_accent@;
}
QLineEdit#addressEdit {
    background: transparent;
    border: none;
    color: @text@;
    font-size: 15px;
    padding: 0px;
    selection-background-color: @accent@;
    selection-color: #FFFFFF;
}
QFrame#topBar[private="true"] QLineEdit#addressEdit {
    color: @private_bar_text@;
}
QFrame#topBar[private="true"] QLineEdit#addressEdit {
    selection-background-color: @private_accent@;
    selection-color: @private_on_accent@;
}
QToolButton#pillButton {
    background: transparent;
    border: none;
    border-radius: 15px;
    padding: 4px;
}
QToolButton#pillButton:hover {
    background: @surface3@;
}
QToolButton#pillButton:pressed {
    background: @border@;
}
QFrame#topBar[private="true"] QToolButton#pillButton:hover {
    background: @private_soft@;
}
QFrame#topBar[private="true"] QToolButton#pillButton:pressed {
    background: @private_pill_border@;
}

QProgressBar#progress {
    background: transparent;
    border: none;
    min-height: 3px;
    max-height: 3px;
}
QProgressBar#progress::chunk {
    background: @accent@;
    border-radius: 1px;
}
QFrame#topBar[private="true"] + QProgressBar#progress::chunk {
    background: @private_accent@;
}

QFrame#bottomBar {
    background: @surface@;
    border-top: 1px solid @border@;
}
QFrame#bottomBar[private="true"] {
    background: @private_bar@;
    border-top: 1px solid @private_pill_border@;
}
QToolButton#navButton {
    background: transparent;
    border: none;
    border-radius: 16px;
    padding: 10px;
}
QToolButton#navButton:hover {
    background: @surface2@;
}
QToolButton#navButton:pressed {
    background: @surface3@;
}
QToolButton#navButton:disabled {
    background: transparent;
}
QToolButton#navButton[active="true"] {
    background: @accent_soft@;
}
QFrame#bottomBar[private="true"] QToolButton#navButton:hover {
    background: @private_soft@;
}
QFrame#bottomBar[private="true"] QToolButton#navButton:pressed {
    background: @private_pill_border@;
}
QFrame#bottomBar[private="true"] QToolButton#navButton[active="true"] {
    background: @private_soft@;
}
QPushButton#tabCounter {
    background: @surface2@;
    border: 1px solid @border@;
    border-radius: 12px;
    color: @text@;
    font-size: 14px;
    font-weight: 700;
    padding: 0px;
}
QPushButton#tabCounter:hover {
    background: @accent_soft@;
    border: 1px solid @accent@;
    color: @accent_text@;
}
QPushButton#tabCounter:pressed {
    background: @accent_soft@;
}
QFrame#bottomBar[private="true"] QPushButton#tabCounter {
    background: @private_pill@;
    border: 1px solid @private_pill_border@;
    color: @private_bar_text@;
}
QFrame#bottomBar[private="true"] QPushButton#tabCounter:hover {
    border: 1px solid @private_accent@;
    color: @private_bar_text@;
}

/* ===================== Página de inicio ===================== */
QWidget#startPage {
    background: @bg@;
}
QWidget#startPage[private="true"] {
    background: @private_surface@;
}
QScrollArea#startScroll, QScrollArea#startScroll > QWidget > QWidget {
    background: transparent;
    border: none;
}
QScrollArea#startScroll QScrollBar:vertical {
    width: 0px;
}
QWidget#startContent {
    background: transparent;
}
QStackedWidget#contentStack {
    background: @bg@;
}

/* Portada con degradado */
QFrame#heroCard {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 @hero_a@, stop: 0.55 @hero_b@, stop: 1 @hero_c@);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 26px;
}
QWidget#startPage[private="true"] QFrame#heroCard {
    background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 @hero_private_a@, stop: 0.55 @hero_private_b@, stop: 1 @hero_private_c@);
    border: 1px solid rgba(255, 255, 255, 0.16);
}
QFrame#heroLogoWrap {
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.26);
    border-radius: 22px;
}
QFrame#heroCard QLabel#brandTitle {
    font-size: 26px;
    font-weight: 700;
    color: #FFFFFF;
    background: transparent;
}
QFrame#heroCard QLabel#brandSub {
    font-size: 13px;
    font-weight: 500;
    color: rgba(255, 255, 255, 0.84);
    background: transparent;
}
QFrame#heroCard QFrame#startSearch {
    background: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.9);
    border-radius: 25px;
}
QFrame#heroCard QFrame#startSearch[focused="true"] {
    background: #FFFFFF;
    border: 2px solid #FFFFFF;
}
QFrame#heroCard QLineEdit#startSearchEdit {
    background: transparent;
    border: none;
    font-size: 15px;
    color: #111827;
    padding: 2px 4px;
    selection-background-color: @accent@;
    selection-color: #FFFFFF;
}
QFrame#heroCard QPushButton#startGo {
    background: @accent@;
    color: #FFFFFF;
    border: none;
    border-radius: 18px;
    padding: 0px;
}
QFrame#heroCard QPushButton#startGo:hover {
    background: @accent_hover@;
}
QWidget#startPage[private="true"] QFrame#heroCard QPushButton#startGo {
    background: @private_accent@;
}
QWidget#startPage[private="true"] QFrame#heroCard QPushButton#startGo:hover {
    background: @private_accent_hover@;
}
QFrame#heroChip {
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 12px;
}
QFrame#heroChip[on="false"] {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.10);
}
QLabel#heroChipDot {
    color: #A7F3D0;
    font-size: 9px;
    background: transparent;
}
QFrame#heroChip[on="false"] QLabel#heroChipDot {
    color: rgba(255, 255, 255, 0.32);
}
QLabel#heroChipText {
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 600;
    background: transparent;
}
QFrame#heroChip[on="false"] QLabel#heroChipText {
    color: rgba(255, 255, 255, 0.58);
}

/* Aviso de modo privado */
QFrame#noteCard {
    background: @private_card@;
    border: 1px solid @private_pill_border@;
    border-radius: 18px;
}
QLabel#noteTitle {
    font-size: 13px;
    font-weight: 700;
    color: @private_bar_text@;
}
QLabel#noteText {
    font-size: 12px;
    color: @private_muted@;
}

/* Accesos rápidos y tarjetas de la portada */
QToolButton#quickAction {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 16px;
    color: @text2@;
    font-size: 11px;
    font-weight: 600;
    padding: 8px 2px 6px 2px;
}
QToolButton#quickAction:hover {
    background: @accent_soft@;
    border: 1px solid @accent@;
    color: @accent_text@;
}
QToolButton#quickAction:pressed {
    background: @surface3@;
}
QWidget#startPage[private="true"] QToolButton#quickAction {
    background: @private_card@;
    border: 1px solid @private_pill_border@;
    color: @private_bar_text@;
}
QWidget#startPage[private="true"] QToolButton#quickAction:hover {
    background: @private_soft@;
    border: 1px solid @private_accent@;
}
QFrame#homeCard {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 22px;
}
QWidget#startPage[private="true"] QFrame#homeCard {
    background: @private_card@;
    border: 1px solid @private_pill_border@;
}
QLabel#cardTitle {
    font-size: 15px;
    font-weight: 700;
    color: @text@;
    background: transparent;
}
QWidget#startPage[private="true"] QLabel#cardTitle {
    color: @private_bar_text@;
}
QLabel#countBadge {
    background: @accent_soft@;
    color: @accent_text@;
    border-radius: 9px;
    padding: 1px 8px;
    font-size: 11px;
    font-weight: 700;
}
QWidget#startPage[private="true"] QLabel#countBadge {
    background: @private_soft@;
    color: @private_bar_text@;
}
QPushButton#linkButton {
    background: transparent;
    border: none;
    color: @accent_text@;
    font-size: 13px;
    font-weight: 600;
    padding: 4px 8px;
    border-radius: 8px;
}
QPushButton#linkButton:hover {
    background: @accent_soft@;
}
QWidget#startPage[private="true"] QPushButton#linkButton {
    color: @private_accent@;
}
QWidget#startPage[private="true"] QPushButton#linkButton:hover {
    background: @private_soft@;
}
QToolButton#shortcutTile {
    background: transparent;
    border: none;
    border-radius: 16px;
    color: @text@;
    font-size: 11px;
    font-weight: 500;
    padding: 8px 2px 6px 2px;
}
QToolButton#shortcutTile:hover {
    background: @surface2@;
}
QToolButton#shortcutTile:pressed {
    background: @surface3@;
}
QWidget#startPage[private="true"] QToolButton#shortcutTile {
    color: @private_bar_text@;
}
QWidget#startPage[private="true"] QToolButton#shortcutTile:hover {
    background: @private_soft@;
}
QFrame#recentRow {
    background: transparent;
    border: none;
    border-radius: 12px;
}
QFrame#recentRow:hover {
    background: @surface2@;
}
QWidget#startPage[private="true"] QFrame#recentRow:hover {
    background: @private_soft@;
}
QLabel#recentTitle {
    font-size: 13px;
    font-weight: 600;
    color: @text@;
    background: transparent;
}
QLabel#recentSub {
    font-size: 11px;
    color: @muted@;
    background: transparent;
}
QLabel#startFooter {
    font-size: 11px;
    color: @muted@;
}
QWidget#startPage[private="true"] QLabel#startFooter {
    color: @private_muted@;
}

/* ===================== Página de error ===================== */
QWidget#errorPage {
    background: @bg@;
}
QLabel#emptyTitle {
    font-size: 18px;
    font-weight: 600;
    color: @text@;
}
QLabel#emptyText {
    font-size: 13px;
    color: @muted@;
}
QLabel#errorHost {
    font-size: 12px;
    color: @muted@;
}

/* ===================== Botones y formularios ===================== */
QPushButton#primaryButton {
    background: @accent@;
    color: @on_accent@;
    border: none;
    border-radius: 12px;
    padding: 10px 18px;
    font-size: 14px;
    font-weight: 600;
}
QPushButton#primaryButton:hover {
    background: @accent_hover@;
}
QPushButton#primaryButton:pressed {
    background: @accent_hover@;
}
QPushButton#privateButton {
    background: @private_soft@;
    color: @private_accent@;
    border: none;
    border-radius: 12px;
    padding: 10px 18px;
    font-size: 14px;
    font-weight: 600;
}
QPushButton#privateButton:hover {
    background: @private_pill_border@;
}
QPushButton#textButton {
    background: transparent;
    border: none;
    color: @accent_text@;
    font-size: 13px;
    font-weight: 600;
    padding: 8px 10px;
    border-radius: 10px;
}
QPushButton#textButton:hover {
    background: @accent_soft@;
}
QPushButton#textButton[danger="true"] {
    color: @danger@;
}
QPushButton#textButton[danger="true"]:hover {
    background: @danger_soft@;
}
QPushButton#textButton:disabled {
    color: @muted@;
    background: transparent;
}
QPushButton#secondaryButton {
    background: @surface2@;
    border: 1px solid @border@;
    border-radius: 12px;
    color: @text@;
    font-weight: 600;
    padding: 10px 14px;
}
QPushButton#secondaryButton:hover {
    background: @surface3@;
}
QLineEdit#formInput {
    background: @surface2@;
    border: 1px solid @border@;
    border-radius: 12px;
    padding: 10px 12px;
    font-size: 14px;
    color: @text@;
    selection-background-color: @accent@;
    selection-color: #FFFFFF;
}
QLineEdit#formInput:focus {
    border: 1px solid @accent@;
    background: @surface@;
}
QLineEdit#searchInput, QLineEdit#findEdit {
    background: transparent;
    border: none;
    font-size: 14px;
    color: @text@;
    padding: 4px;
    selection-background-color: @accent@;
    selection-color: #FFFFFF;
}
QFrame#searchBar {
    background: @surface2@;
    border: 1px solid transparent;
    border-radius: 18px;
}
QFrame#searchBar[focused="true"] {
    background: @surface@;
    border: 1px solid @accent@;
}

/* ===================== Overlays y hojas ===================== */
QFrame#sheet {
    background: @surface@;
    border-top-left-radius: 24px;
    border-top-right-radius: 24px;
    border: 1px solid @border@;
    border-bottom: none;
}
QWidget#sheetHandle {
    background: @scroll@;
    border-radius: 2px;
}
QScrollArea#menuScroll, QScrollArea#menuScroll > QWidget > QWidget, QWidget#menuRows {
    background: transparent;
    border: none;
}
QLabel#menuSection {
    color: @muted@;
    font-size: 11px;
    font-weight: 700;
    padding: 10px 12px 4px 12px;
}
QFrame#menuRow {
    background: transparent;
    border: none;
    border-radius: 14px;
}
QFrame#menuRow:hover {
    background: @surface2@;
}
QFrame#menuRow:disabled {
    background: transparent;
}
QLabel#menuRowTitle {
    font-size: 15px;
    color: @text@;
}
QLabel#menuRowTitle[danger="true"] {
    color: @danger@;
}
QFrame#menuSeparator {
    background: @border@;
    max-height: 1px;
    min-height: 1px;
}
QLabel#menuFooter {
    color: @muted@;
    font-size: 11px;
}
QWidget#tabsOverlay {
    background: @bg@;
}
QLabel#overlayTitle {
    font-size: 24px;
    font-weight: 700;
    color: @text@;
}
QScrollArea#tabsScroll, QScrollArea#tabsScroll > QWidget > QWidget {
    background: transparent;
    border: none;
}
QWidget#tabsGrid {
    background: transparent;
}
QFrame#tabCard {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 18px;
}
QFrame#tabCard:hover {
    border: 1px solid @accent@;
}
QFrame#tabCard[active="true"] {
    border: 2px solid @accent@;
}
QFrame#tabCard[private="true"] {
    background: @private_card@;
    border: 1px solid @private_pill_border@;
}
QFrame#tabCard[private="true"][active="true"] {
    border: 2px solid @private_accent@;
}
QLabel#tabCardTitle {
    font-size: 13px;
    font-weight: 600;
    color: @text@;
}
QLabel#tabCardHost {
    font-size: 11px;
    color: @muted@;
}
QToolButton#rowButton {
    background: transparent;
    border: none;
    border-radius: 12px;
    padding: 5px;
}
QToolButton#rowButton:hover {
    background: @surface2@;
}
QToolButton#rowButton:pressed {
    background: @surface3@;
}
QToolButton#rowButton:disabled {
    background: transparent;
}

/* ===================== Páginas completas (paneles) ===================== */
QWidget#fullPage {
    background: @bg@;
}
QFrame#pageHeader {
    background: @bg@;
    border-bottom: 1px solid @border@;
}
QLabel#pageTitle {
    font-size: 19px;
    font-weight: 700;
    color: @text@;
}
QLabel#pageSubtitle {
    font-size: 12px;
    color: @muted@;
}
QFrame#groupCard {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 18px;
}
QFrame#listRow {
    background: transparent;
    border: none;
    border-radius: 12px;
}
QFrame#listRow:hover {
    background: @surface2@;
}
QLabel#listTitle {
    font-size: 14px;
    font-weight: 600;
    color: @text@;
}
QLabel#listSub {
    font-size: 12px;
    color: @muted@;
}
QLabel#listTime {
    font-size: 11px;
    color: @muted@;
}
QFrame#rowSeparator {
    background: @border@;
    max-height: 1px;
    min-height: 1px;
}
QLabel#groupHeading {
    font-size: 12px;
    font-weight: 700;
    color: @text2@;
}
QFrame#settingsCard {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 18px;
}
QLabel#sectionLabel {
    font-size: 11px;
    font-weight: 700;
    color: @muted@;
    padding-left: 4px;
}
QFrame#settingChoice {
    background: transparent;
    border: none;
    border-radius: 14px;
}
QFrame#settingChoice:hover {
    background: @surface2@;
}
QLabel#settingTitle {
    font-size: 14px;
    font-weight: 600;
    color: @text@;
}
QLabel#settingHint {
    font-size: 12px;
    color: @muted@;
}
QLabel#settingValue {
    font-size: 13px;
    font-weight: 600;
    color: @accent_text@;
}
QLabel#settingError {
    font-size: 12px;
    color: @danger@;
}
QFrame#segmented {
    background: @surface2@;
    border: 1px solid @border@;
    border-radius: 12px;
}
QPushButton#segment {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    padding: 8px 10px;
    color: @text2@;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#segment:hover {
    color: @text@;
}
QPushButton#segment:checked {
    background: @surface@;
    color: @accent_text@;
    border: 1px solid @border@;
}
QLabel#aboutName {
    font-size: 15px;
    font-weight: 700;
    color: @text@;
}
QLabel#aboutVersion {
    font-size: 12px;
    color: @muted@;
}
QLabel#emptyIcon {
    background: @surface2@;
    border-radius: 36px;
}
QFrame#downloadProgress {
    background: @surface2@;
    border: none;
    border-radius: 3px;
    max-height: 6px;
    min-height: 6px;
}
QFrame#downloadProgress::chunk {
    background: @accent@;
    border-radius: 3px;
}
QLabel#downloadIcon {
    background: @accent_soft@;
    border-radius: 19px;
}
QProgressBar#downloadBar {
    background: @surface2@;
    border: none;
    border-radius: 3px;
    max-height: 6px;
    min-height: 6px;
}
QProgressBar#downloadBar::chunk {
    background: @accent@;
    border-radius: 3px;
}
QLabel#downloadStatus {
    font-size: 12px;
    color: @muted@;
}
QLabel#downloadStatus[state="progress"] {
    color: @accent_text@;
}
QLabel#downloadStatus[state="paused"] {
    color: @amber@;
}
QLabel#downloadStatus[state="completed"] {
    color: @success@;
}
QLabel#downloadStatus[state="interrupted"] {
    color: @danger@;
}
QScrollArea#panelScroll, QScrollArea#panelScroll > QWidget > QWidget, QWidget#panelContent {
    background: transparent;
    border: none;
}

/* ===================== Buscar en página ===================== */
QFrame#findBar {
    background: @surface@;
    border-bottom: 1px solid @border@;
}
QToolButton#findButton {
    background: transparent;
    border: none;
    border-radius: 12px;
    padding: 5px;
}
QToolButton#findButton:hover {
    background: @surface2@;
}
QLabel#findCount {
    color: @muted@;
    font-size: 12px;
    min-width: 52px;
}

/* ===================== Botón salir de pantalla completa ===================== */
QPushButton#fsExit {
    background: rgba(15, 18, 28, 0.78);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 19px;
    padding: 8px 14px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#fsExit:hover {
    background: rgba(15, 18, 28, 0.92);
}

/* ===================== Toast ===================== */
QLabel#toast {
    background: @toast_bg@;
    color: @toast_text@;
    border-radius: 18px;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 500;
}
QLabel#toast[danger="true"] {
    background: @danger@;
    color: #FFFFFF;
}

/* ===================== Diálogos y menús ===================== */
QMessageBox, QInputDialog, QDialog {
    background: @surface@;
}
QMessageBox QLabel, QInputDialog QLabel {
    color: @text@;
    font-size: 14px;
}
QMessageBox QPushButton, QInputDialog QPushButton {
    min-width: 92px;
    padding: 8px 16px;
    border-radius: 10px;
    background: @surface2@;
    color: @text@;
    border: 1px solid @border@;
    font-weight: 600;
}
QMessageBox QPushButton:hover, QInputDialog QPushButton:hover {
    background: @surface3@;
}
QMessageBox QPushButton:default, QInputDialog QPushButton:default {
    background: @accent@;
    color: @on_accent@;
    border: 1px solid @accent@;
}
QMessageBox QPushButton[danger="true"] {
    background: @danger@;
    color: #FFFFFF;
    border: 1px solid @danger@;
}
QLineEdit {
    selection-background-color: @accent@;
    selection-color: #FFFFFF;
}
QInputDialog QLineEdit {
    background: @surface2@;
    border: 1px solid @border@;
    border-radius: 10px;
    padding: 8px 10px;
    color: @text@;
}
QMenu {
    background: @surface@;
    border: 1px solid @border@;
    padding: 6px;
    border-radius: 10px;
}
QMenu::item {
    background: transparent;
    color: @text@;
    padding: 9px 22px 9px 12px;
    border-radius: 8px;
    font-size: 14px;
}
QMenu::item:selected {
    background: @accent_soft@;
    color: @text@;
}

/* ===================== Seguridad y apps ===================== */
QFrame#securitySummary {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 20px;
}
QFrame#securitySummary[level="high"] {
    border: 1px solid @success@;
}
QFrame#securitySummary[level="medium"] {
    border: 1px solid @amber@;
}
QFrame#securitySummary[level="low"] {
    border: 1px solid @danger@;
}
QLabel#securityBadge {
    background: @surface2@;
    border-radius: 26px;
}
QLabel#securityTitle {
    font-size: 17px;
    font-weight: 700;
    color: @text@;
}
QLabel#securitySub {
    font-size: 12px;
    color: @text2@;
}
QLabel#emptyHint {
    font-size: 12px;
    color: @muted@;
    padding: 4px 2px;
}
QFrame#simpleRow {
    background: transparent;
    border: none;
}

/* ===================== Comentarios y sugerencias ===================== */
QFrame#contactCard {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2E5BEA, stop:1 #7B46F0);
    border: none;
    border-radius: 22px;
}
QLabel#contactIcon {
    background: rgba(255, 255, 255, 0.18);
    border-radius: 22px;
}
QLabel#contactTitle {
    color: #FFFFFF;
    font-size: 18px;
    font-weight: 700;
}
QLabel#contactSub {
    color: #DCE6FF;
    font-size: 12px;
}
QLabel#contactText {
    color: #E4ECFF;
    font-size: 13px;
}
QLabel#contactEmail {
    color: #FFFFFF;
    font-size: 15px;
    font-weight: 700;
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-radius: 12px;
    padding: 9px 10px;
}
QLabel#contactNote {
    color: #C9D8FF;
    font-size: 11px;
}
QFrame#contactCard QPushButton#primaryButton {
    background: #FFFFFF;
    color: #2B4ED8;
}
QFrame#contactCard QPushButton#primaryButton:hover,
QFrame#contactCard QPushButton#primaryButton:pressed {
    background: #E8EEFF;
}
QFrame#contactCard QPushButton#secondaryButton {
    background: rgba(255, 255, 255, 0.16);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.42);
}
QFrame#contactCard QPushButton#secondaryButton:hover {
    background: rgba(255, 255, 255, 0.26);
}
QPlainTextEdit#commentInput {
    background: @surface2@;
    border: 1px solid @border@;
    border-radius: 12px;
    padding: 8px 10px;
    font-size: 14px;
    color: @text@;
    selection-background-color: @accent@;
    selection-color: #FFFFFF;
}
QPlainTextEdit#commentInput:focus {
    border: 1px solid @accent@;
    background: @surface@;
}
QFrame#commentItem {
    background: @surface@;
    border: 1px solid @border@;
    border-radius: 18px;
}
QLabel#commentKind {
    background: @accent_soft@;
    color: @accent_text@;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 700;
}
QLabel#commentStatus {
    font-size: 11px;
    font-weight: 600;
    color: @muted@;
}
QLabel#commentStatus[sent="true"] {
    color: @success@;
}
QLabel#commentMeta {
    font-size: 11px;
    color: @muted@;
}
QLabel#commentMessage {
    font-size: 13px;
    color: @text@;
    background: transparent;
}

/* ===================== Scrollbars ===================== */
QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 2px 1px;
}
QScrollBar::handle:vertical {
    background: @scroll@;
    border-radius: 3px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover {
    background: @muted@;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    height: 0px;
}
"""


def _render(template: str, palette: dict[str, Any]) -> str:
    return re.sub(r"@(\w+)@", lambda m: str(palette[m.group(1)]), template)


def build_qss() -> str:
    return _render(_QSS_TEMPLATE, colors())
