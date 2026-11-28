# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors
"""The NZBGet download dialog: the add-on's own window, text only.

Kodi's progress dialog has room for three or four lines and a bar. The
download has more to say than that (the copy and its stage, size and speed, a
failed copy, missing articles, parity, backups, what was not sent), and the
first line already carries the percent, so this window drops the bar and
shows up to eight lines.

It is driven like ``xbmcgui.DialogProgress``: ``create``, ``update``,
``iscanceled``, ``close``. ``open_dialog`` returns Kodi's own dialog instead
when the window cannot be opened, so a skin or Kodi build that refuses it
never stops a download.

Cancel is read from a Home window property the window's Cancel button sets
(on a click and on Back; the button always has the focus). That is a plain
read, so it is seen at once from any thread; a script callback would only
arrive when the polling thread next waits. ``onAction`` covers only the keys
the property does not: Escape (previous menu) and Stop. Back and a click also
reach ``onAction`` / ``onClick``, late; taking those too would count one press
twice and ask again after the menu was answered.

A press does not stop the download by itself: ``iscanceled`` first asks what
the press meant (``ask_cancel_choice``). Stop it and remove it from NZBGet,
go back and leave it downloading (``detached`` turns True, ``iscanceled``
stays False, and the resolve leaves without deleting anything), or carry on
watching (the press is forgotten). Only the thread that opened the dialog
asks; any other thread that polls it sees no cancel until the answer is in.
"""

import os
import threading

import xbmc
import xbmcgui

from resources.lib.i18n import string as _string

WINDOW_XML = "download-dialog.xml"
# How many lines the window has room for (``nzbget_progress`` asks).
MAX_LINES = 8
CANCEL_BUTTON_ID = 10
CANCEL_PROPERTY = "nzbdav.download.cancel"
_HOME_WINDOW = 10000
_ACTION_PREVIOUS_MENU = 10
_ACTION_STOP = 13
# Back (92) and a click on Cancel are seen through CANCEL_PROPERTY.
_CANCEL_ACTIONS = frozenset((_ACTION_PREVIOUS_MENU, _ACTION_STOP))
_LINE_BREAK = "[CR]"
# The cancel menu's rows, in the order it lists them.
CHOICE_STOP = 0
CHOICE_DETACH = 1
CHOICE_RESUME = 2
_STOPPED = "stop"
_DETACHED = "detach"


def ask_cancel_choice():
    """Ask what a Cancel or Back press meant; one of the ``CHOICE_*`` values.

    Back on the menu itself (Kodi's ``-1``) is "no, carry on". A menu Kodi
    refuses to show, or an answer that is not one of its rows, stops the
    download as the press used to, so a cancel always stays possible.
    """
    try:
        choice = xbmcgui.Dialog().select(
            _string(30789), [_string(30790), _string(30791), _string(30792)]
        )
    except Exception as exc:  # pylint: disable=broad-except
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: cancel menu unavailable, stopping the "
            "download: {}".format(exc),
            xbmc.LOGWARNING,
        )
        return CHOICE_STOP
    if choice == -1:
        return CHOICE_RESUME
    if choice in (CHOICE_STOP, CHOICE_DETACH, CHOICE_RESUME):
        return choice
    return CHOICE_STOP


class _CancelGate:
    """Turns a raw Cancel/Back press into the answer from the cancel menu."""

    def __init__(self):
        self._lock = threading.Lock()
        self._owner = threading.get_ident()
        self.state = None

    def claim(self):
        """The calling thread is the one that asks (the one showing the dialog)."""
        self._owner = threading.get_ident()
        self.state = None

    def check(self, pressed, forget_press, on_detach=None):
        """True when the download is to stop; asks once per press."""
        if self.state == _STOPPED:
            return True
        if self.state == _DETACHED or not pressed():
            return False
        if threading.get_ident() != self._owner:
            return False
        if not self._lock.acquire(False):  # pylint: disable=consider-using-with
            return False
        try:
            if self.state is not None or not pressed():
                return self.state == _STOPPED
            choice = ask_cancel_choice()
            if choice == CHOICE_STOP:
                self.state = _STOPPED
                return True
            forget_press()
            if choice == CHOICE_DETACH:
                self.state = _DETACHED
                if on_detach is not None:
                    on_detach()
            return False
        finally:
            self._lock.release()


def split_message(message):
    """``(headline, body)``: the first line, and the rest up to ``MAX_LINES``."""
    lines = [
        line.strip()
        for line in str(message or "").replace("\n", _LINE_BREAK).split(_LINE_BREAK)
    ]
    lines = [line for line in lines if line][:MAX_LINES]
    if not lines:
        return "", ""
    return lines[0], _LINE_BREAK.join(lines[1:])


def _home():
    return xbmcgui.Window(_HOME_WINDOW)


class DownloadDialog(xbmcgui.WindowXMLDialog):
    """A text-only download dialog with the ``DialogProgress`` calls."""

    max_lines = MAX_LINES

    def __init__(self, *args, **kwargs):
        del kwargs
        super().__init__(*args)
        self._canceled = False
        self._shown = False
        self._gate = _CancelGate()

    @property
    def detached(self):
        """True once the user chose to go back and leave it downloading."""
        return self._gate.state == _DETACHED

    def create(self, heading, message=""):
        """Show the window with ``heading`` and the first ``message``."""
        _home().clearProperty(CANCEL_PROPERTY)
        self._canceled = False
        self._gate.claim()
        self.setProperty("heading", str(heading or ""))
        self._set_message(message)
        self.show()
        self._shown = True

    def update(self, percent, message=None):
        """Replace the text. ``percent`` is not drawn: the text carries it."""
        del percent
        if message is not None:
            self._set_message(message)

    def _set_message(self, message):
        headline, body = split_message(message)
        self.setProperty("headline", headline)
        self.setProperty("body", body)

    def iscanceled(self):
        """True once Cancel or Back was pressed and the menu said stop it."""
        return self._gate.check(self._pressed, self._forget_press, self._on_detach)

    def _pressed(self):
        if not self._canceled and _home().getProperty(CANCEL_PROPERTY) == "1":
            self._canceled = True
        return self._canceled

    def _forget_press(self):
        self._canceled = False
        _home().clearProperty(CANCEL_PROPERTY)

    def _on_detach(self):
        self._set_message(_string(30794))

    def close(self):
        """Close the window and forget the cancel mark."""
        try:
            if self._shown:
                self._shown = False
                super().close()
        finally:
            _home().clearProperty(CANCEL_PROPERTY)

    def onAction(self, action):  # pylint: disable=invalid-name
        """Escape and Stop ask to cancel; nothing else closes the window.

        Back is not taken here: the Cancel button's ``<onback>`` already set
        the property for it, and this callback can arrive after the menu
        for that press was answered.
        """
        if action.getId() in _CANCEL_ACTIONS:
            self._canceled = True


def _addon_path():
    """The add-on's folder, from this file's place in it.

    Not the Kodi add-on info API: that lookup can crash CoreELEC inside the
    TMDBHelper RunScript context (see ``cache._get_cache_dir``).
    """
    lib = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(lib))


def open_dialog(heading, message=""):
    """Open the download dialog and return it.

    The add-on's own window when it opens, otherwise Kodi's progress dialog,
    which takes the same calls and shows the first lines.
    """
    try:
        dialog = DownloadDialog(WINDOW_XML, _addon_path(), "Default", "1080i")
        dialog.create(heading, message)
        return dialog
    except Exception as exc:  # pylint: disable=broad-except
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: download dialog unavailable, using "
            "Kodi's progress dialog: {}".format(exc),
            xbmc.LOGWARNING,
        )
    dialog = KodiProgressDialog()
    dialog.create(heading, message)
    return dialog


class KodiProgressDialog:
    """Kodi's progress dialog, with the same cancel menu as the own window.

    Kodi's dialog cannot forget a Cancel press, so "carry on" closes it and
    opens a fresh one with the same text.
    """

    def __init__(self):
        self._dialog = xbmcgui.DialogProgress()
        self._gate = _CancelGate()
        self._text = ("", "", 0)

    @property
    def detached(self):
        """True once the user chose to go back and leave it downloading."""
        return self._gate.state == _DETACHED

    def create(self, heading, message=""):
        """Open Kodi's dialog with ``heading`` and ``message``."""
        self._gate.claim()
        self._text = (heading, message, 0)
        self._dialog.create(heading, message)

    def update(self, percent, message=None):
        """Move the bar and, when given, replace the text."""
        heading, last, _percent = self._text
        self._text = (heading, last if message is None else message, percent)
        if message is None:
            self._dialog.update(percent)
        else:
            self._dialog.update(percent, message)

    def iscanceled(self):
        """True once Cancel was pressed and the menu said stop it."""
        return self._gate.check(
            lambda: self._dialog.iscanceled() is True, self._reopen, self._on_detach
        )

    def _reopen(self):
        heading, message, percent = self._text
        try:
            self._dialog.close()
        except Exception:  # pylint: disable=broad-except
            pass
        self._dialog = xbmcgui.DialogProgress()
        self._dialog.create(heading, message)
        self._dialog.update(percent, message)

    def _on_detach(self):
        self.update(self._text[2], _string(30794))

    def close(self):
        """Close Kodi's dialog."""
        self._dialog.close()
