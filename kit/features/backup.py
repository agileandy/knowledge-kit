"""Card C23 backup: the Backup page. See BACKLOG.md.

/backup                                  the backups, newest first, and a "Backup now" button
POST action=backup                       write the data folder to backups/kit-YYYYMMDD-HHMMSS.zip
POST action=restore name=N               ask the user to confirm the restore
POST action=restore name=N confirm=yes   back up the current data, then replace the data folder with N
"""

from __future__ import annotations

from kit import html
from kit.core import backup as core

TITLE = "Backup"
ORDER = 90

BACKUP_FORM = (
    '<form method="post" action="/backup"><input type="hidden" name="action" value="backup">'
    '<button type="submit">Backup now</button></form>'
)


def _size(size: int) -> str:
    return f"{size / 1024:.1f} KB" if size >= 1024 else f"{size} bytes"


def _restore_form(name: str, label: str, confirm: bool = False) -> str:
    extra = '<input type="hidden" name="confirm" value="yes">' if confirm else ""
    return (
        '<form method="post" action="/backup"><input type="hidden" name="action" value="restore">'
        f'<input type="hidden" name="name" value="{html.escape(name)}">{extra}'
        f'<button type="submit">{html.escape(label)}</button></form>'
    )


def _backup_html(item: dict) -> str:
    return (
        '<div class="card">'
        f"<strong>{html.escape(item['name'])}</strong> "
        f'<span class="cite">{item["created"]:%Y-%m-%d %H:%M:%S}, {_size(item["size"])}</span>'
        f"{_restore_form(item['name'], 'Restore')}"
        "</div>"
    )


def _message(text: str, error: bool = False) -> str:
    css = ' class="error"' if error else ""
    return f"<p{css}>{html.escape(text)}</p>"


def show(request, message: str = ""):
    items = core.list_backups(core.backup_dir(request.config.data_dir))
    listing = "".join(_backup_html(item) for item in items) or "<p>No backups.</p>"
    return html.page(request, TITLE, message + '<div class="card">' + BACKUP_FORM + "</div>" + listing)


def confirm(request, name: str):
    body = (
        '<div class="card">'
        f"<p>Restore <strong>{html.escape(name)}</strong>? This replaces all the app data. "
        "The app makes a backup of the current data first.</p>"
        f"{_restore_form(name, 'Yes, restore', confirm=True)}"
        '<p><a href="/backup">Cancel</a></p></div>'
    )
    return html.page(request, TITLE, body)


def handle(request):
    if request.method != "POST":
        return show(request)

    data_dir = request.config.data_dir
    backups = core.backup_dir(data_dir)
    action = request.form.get("action", "")

    if action == "backup":
        try:
            path = core.create(data_dir, backups)
        except OSError as error:
            return show(request, _message(f"The backup failed: {error}", error=True))
        return show(request, _message(f"Saved the backup {path.name}."))

    if action == "restore":
        name = request.form.get("name", "").strip()
        if not core.exists(backups, name):
            return show(request, _message(f"There is no backup with the name {name!r}.", error=True))
        if request.form.get("confirm") != "yes":
            return confirm(request, name)
        try:
            safety = core.restore(data_dir, backups, name)
        except (core.BackupError, OSError) as error:
            return show(request, _message(f"The restore failed: {error}", error=True))
        return show(request, _message(f"Restored {name}. The data before the restore is in {safety.name}."))

    return show(request)
