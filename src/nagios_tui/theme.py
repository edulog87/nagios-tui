"""Theme and styling definitions for Nagios TUI."""

# Tokyo Night inspired color scheme
THEME = {
    "bg": "#1a1b26",
    "bg_dark": "#16161e",
    "bg_highlight": "#292e42",
    "terminal_black": "#414868",
    "fg": "#c0caf5",
    "fg_dark": "#a9b1d6",
    "fg_gutter": "#3b4261",
    "dark3": "#545c7e",
    "comment": "#565f89",
    "dark5": "#737aa2",
    "blue0": "#3d59a1",
    "blue": "#7aa2f7",
    "cyan": "#7dcfff",
    "blue1": "#2ac3de",
    "blue2": "#0db9d7",
    "blue5": "#89ddff",
    "blue6": "#b4f9f8",
    "blue7": "#394b70",
    "magenta": "#bb9af7",
    "magenta2": "#ff007c",
    "purple": "#9d7cd8",
    "orange": "#ff9e64",
    "yellow": "#e0af68",
    "green": "#9ece6a",
    "green1": "#73daca",
    "green2": "#41a6b5",
    "teal": "#1abc9c",
    "red": "#f7768e",
    "red1": "#db4b4b",
}

# Status colors
STATUS_COLORS = {
    "ok": THEME["green"],
    "up": THEME["green"],
    "warning": THEME["yellow"],
    "critical": THEME["red"],
    "down": THEME["red"],
    "unknown": THEME["magenta"],
    "unreachable": THEME["orange"],
    "pending": THEME["dark5"],
}

# Application CSS
APP_CSS = """
Screen {
    background: #1a1b26;
}

Header {
    background: #7aa2f7;
    color: #1a1b26;
    text-style: bold;
}

Footer {
    background: #24283b;
}

#info-panel {
    layout: horizontal;
    background: #1a1b26;
    height: 5;
    border-bottom: double #414868;
    padding: 0 1;
}

.stat-box {
    width: 1fr;
    height: 100%;
    content-align: center middle;
    border: round #414868;
    background: #24283b;
    margin: 0 1;
}

#view-tabs {
    dock: top;
    height: 3;
    background: #24283b;
    border-bottom: solid #414868;
}

.tab-button {
    width: auto;
    min-width: 12;
    height: 3;
    margin: 0 1;
    background: #24283b;
    color: #a9b1d6;
    border: none;
    padding: 0 2;
}

.tab-button:hover {
    background: #414868;
}

.tab-button.-active {
    background: #7aa2f7;
    color: #1a1b26;
    text-style: bold;
}

DataTable {
    height: 1fr;
    border: none;
    background: #1a1b26;
    color: #c0caf5;
}

DataTable > .datatable--header {
    background: #24283b;
    color: #bb9af7;
    text-style: bold;
}

DataTable > .datatable--cursor {
    background: #414868;
}

DataTable > .datatable--odd-row {
    background: #1a1b26;
}

DataTable > .datatable--even-row {
    background: #16161e;
}

#status-bar {
    height: 1;
    background: #414868;
    color: #7aa2f7;
    padding: 0 1;
}

#search-container {
    display: none;
    height: 3;
    background: #24283b;
    border-bottom: solid #414868;
    padding: 0 1;
}

#search-container.-visible {
    display: block;
}

#search-input {
    background: #1a1b26;
    color: #c0caf5;
    border: round #414868;
    height: 3;
    padding: 0 1;
}

#search-input:focus {
    border: round #7aa2f7;
}

# Modal screens
#modal-container {
    width: 100%;
    height: 100%;
    max-width: 200;
    background: #24283b;
    border: none;
    padding: 1;
}

#modal-title {
    text-align: center;
    margin-bottom: 0;
    border-bottom: solid #414868;
    padding-bottom: 1;
    text-style: bold;
    color: #7aa2f7;
    height: 3;
}

TabbedContent {
    height: 1fr;
}

TabPane {
    padding: 0 1;
}

#details-list {
    height: 1fr;
    margin: 1 0;
}

.detail-row {
    height: auto;
    margin-bottom: 0;
}

.detail-label {
    color: #7dcfff;
    width: 25;
}

.detail-value {
    color: #c0caf5;
}

#modal-actions-buttons {
    height: 3;
    content-align: center middle;
    margin-top: 1;
    border-top: solid #414868;
    padding-top: 1;
}

#modal-actions-buttons Button {
    margin: 0 1;
}

#modal-footer {
    height: 1;
    background: #414868;
    color: #7aa2f7;
    content-align: center middle;
}

#action-hint {
    text-align: center;
    width: 100%;
}

/* Help screen */
#help-container {
    width: 90%;
    height: 90%;
    max-width: 100;
    background: #24283b;
    border: thick #7aa2f7;
    padding: 1;
}

#help-title {
    text-align: center;
    margin-bottom: 1;
    border-bottom: solid #414868;
    padding-bottom: 1;
    text-style: bold;
    color: #7aa2f7;
}

#help-content {
    height: 1fr;
    margin: 1 0;
    border: round #414868;
    padding: 1;
}

#help-footer {
    text-align: center;
    margin-top: 1;
    color: #565f89;
}

/* Group screens */
#group-list {
    width: 30%;
    min-width: 25;
    border-right: solid #414868;
    background: #16161e;
}

#group-details {
    width: 70%;
    background: #1a1b26;
}

.group-item {
    height: 3;
    padding: 0 1;
    background: #16161e;
    color: #c0caf5;
}

.group-item:hover {
    background: #292e42;
}

.group-item.-selected {
    background: #3d59a1;
    color: #c0caf5;
}

/* Status badges */
.status-ok {
    color: #9ece6a;
    text-style: bold;
}

.status-warning {
    color: #e0af68;
    text-style: bold;
}

.status-critical {
    color: #f7768e;
    text-style: bold;
}

.status-unknown {
    color: #bb9af7;
    text-style: bold;
}

.status-up {
    color: #9ece6a;
    text-style: bold;
}

.status-down {
    color: #f7768e;
    text-style: bold;
}

.status-unreachable {
    color: #ff9e64;
    text-style: bold;
}

/* Notification toast */
Toast {
    background: #24283b;
    color: #c0caf5;
    border: solid #7aa2f7;
}

Toast.-information {
    border: solid #9ece6a;
}

Toast.-warning {
    border: solid #e0af68;
}

Toast.-error {
    border: solid #f7768e;
}

/* Tree widget for groups */
Tree {
    background: #16161e;
    color: #c0caf5;
    padding: 1;
}

Tree > .tree--cursor {
    background: #3d59a1;
}

Tree > .tree--guides {
    color: #414868;
}

Tree > .tree--guides-hover {
    color: #7aa2f7;
}

/* Loading indicator */
LoadingIndicator {
    background: #1a1b26;
    color: #7aa2f7;
}

/* Progress bar */
ProgressBar {
    color: #7aa2f7;
}

ProgressBar > .bar--complete {
    color: #9ece6a;
}
"""
