# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""The menu Back opens in the release picker.

Back used to close the picker at once. A title opened again within the
search cache window lists the same stored answer, so there was no way to
ask the indexers afresh short of clearing every title's cache from the
main menu. The menu offers that for the one title on screen, and a way
back into the list for a Back pressed by mistake.
"""

import xbmc
import xbmcgui

from resources.lib.http_util import notify
from resources.lib.i18n import addon_name as _addon_name
from resources.lib.i18n import string as _string

# The menu's rows, in the order it lists them.
CHOICE_QUIT = 0
CHOICE_QUIT_DROP = 1
CHOICE_STAY = 2

_TOAST_MS = 3000


def ask():
    """Ask what a Back press in the picker meant; one of the ``CHOICE_*`` values.

    Back on the menu itself (Kodi's ``-1``) stays in the picker. A menu Kodi
    refuses to show, or an answer that is not one of its rows, quits as the
    press used to, so the picker can always be left.
    """
    try:
        choice = xbmcgui.Dialog().select(
            _string(30795), [_string(30796), _string(30797), _string(30798)]
        )
    except Exception as exc:  # pylint: disable=broad-except
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: picker quit menu unavailable, quitting: "
            "{}".format(exc),
            xbmc.LOGWARNING,
        )
        return CHOICE_QUIT
    if choice == -1:
        return CHOICE_STAY
    if choice in (CHOICE_QUIT, CHOICE_QUIT_DROP, CHOICE_STAY):
        return choice
    return CHOICE_QUIT


def drop(drop_cache):
    """Run ``drop_cache`` and say whether the next open searches again.

    ``drop_cache`` answers False when the entry is still there
    (``cache.drop_current``). A drop that fails must not keep the viewer in
    the picker: it is logged, the toast says so, and the quit goes on.
    """
    try:
        dropped = drop_cache() is not False
    except Exception as exc:  # pylint: disable=broad-except
        xbmc.log(
            "NeNeTeePee-Stream-Kodi: dropping the search cache entry failed: "
            "{}".format(exc),
            xbmc.LOGWARNING,
        )
        dropped = False
    notify(_addon_name(), _string(30799 if dropped else 30800), _TOAST_MS)
