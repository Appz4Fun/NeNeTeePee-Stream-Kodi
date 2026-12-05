# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""Stable backend values and migration from the former NZBGet toggle.

Two of the backends download first and play the finished file, and both speak
the NZBGet JSON-RPC protocol (``DOWNLOAD_BACKENDS``):

- ``rustyget`` (dropdown value ``1``) is the backend that used to be called
  NZBGet. It sends a release's NZB copies in one ``appendfleet`` call and tags
  each NZB with its indexer, both of which only RustyGet understands. The
  value did not change, so a saved NZBGet choice is a RustyGet choice.
- ``nzbget`` (value ``3``) is a stock NZBGet server: only the upstream
  ``append`` call, one NZB per call, each NZB sent as the indexer served it.

They share the ``nzbget_*`` connection settings.
"""

import xbmcaddon

_BACKENDS = {"0": "nzbdav", "1": "rustyget", "2": "streamnzb", "3": "nzbget"}
DOWNLOAD_BACKENDS = ("rustyget", "nzbget")
_SERVER_NAMES = {"rustyget": "RustyGet", "nzbget": "NZBGet"}
_BACKUP_SWITCH_MIGRATED = "nzbget_backup_switch_migrated"


def get_setting(key, default=""):
    """Adapt the shared addon-first reader to the backend's key-first API."""
    from resources.lib.router_settings import _get_addon_setting

    return _get_addon_setting(xbmcaddon.Addon("plugin.video.nzbdav"), key, default)


def get_backend(settings_getter=None):
    """Read the dropdown, with a legacy fallback for unmigrated settings."""
    try:
        if settings_getter is None:
            settings_getter = get_setting
        value = settings_getter("playback_backend", "")
        if value in _BACKENDS:
            return _BACKENDS[value]
        legacy = settings_getter("nzbget_enabled", "false")
        return "rustyget" if (legacy or "").strip().lower() == "true" else "nzbdav"
    except (RuntimeError, AttributeError, TypeError):
        return "nzbdav"


def is_download_backend(backend):
    """Whether ``backend`` downloads through the NZBGet protocol (either server)."""
    return backend in DOWNLOAD_BACKENDS


def is_stock_nzbget(settings_getter=None):
    """Whether the stock NZBGet backend is chosen: upstream ``append`` only.

    Only an explicit NZBGet choice counts. A reader that does not know the
    dropdown (a partial snapshot, an old profile) keeps the RustyGet path,
    which still falls back to ``append`` when a server refuses ``appendfleet``.
    """
    return get_backend(settings_getter) == "nzbget"


def backend_value(settings_getter=None):
    """The dropdown value of the chosen backend, for a settings snapshot.

    Worker threads read a snapshot rather than Kodi's settings; carrying this
    value in it keeps ``is_stock_nzbget`` true for them as well.
    """
    backend = get_backend(settings_getter)
    return next(value for value, name in _BACKENDS.items() if name == backend)


def server_name(settings_getter=None):
    """What to call the download server in text the user reads.

    ``RustyGet`` or ``NZBGet`` for the two download backends. ``NZBGet`` for
    the other backends too, so a stray string never names the wrong product.
    With no ``settings_getter`` the saved settings file is read, which is safe
    on any thread.
    """
    if settings_getter is None:
        from resources.lib.router import _get_script_setting

        settings_getter = _get_script_setting
    return _SERVER_NAMES.get(get_backend(settings_getter), "NZBGet")


def migrate_nzbget_backup_switch():
    """Keep NZBGet backups off for anyone who had turned them off before.

    NZBGet duplicate backups used to need **Enable fallback streams** as well as
    **Maximum duplicate backups**. That switch is now nzbdav-only, so an NZBGet
    user who had it off would suddenly get backups again. Once, that choice is
    carried over as ``nzbget_max_backups = 0``. Reads the saved XML (like
    ``migrate_backend``); a refused write leaves the flag unset for a retry.
    """
    from resources.lib.router import _get_script_setting

    if _get_script_setting(_BACKUP_SWITCH_MIGRATED, "false") == "true":
        return
    fallback_off = (
        _get_script_setting("fallback_streams_enabled", "true") or ""
    ).strip().lower() == "false"
    try:
        addon = xbmcaddon.Addon("plugin.video.nzbdav")
        if fallback_off and is_download_backend(get_backend(_get_script_setting)):
            addon.setSetting("nzbget_max_backups", "0")
        addon.setSetting(_BACKUP_SWITCH_MIGRATED, "true")
    except (RuntimeError, AttributeError, TypeError):
        # Kodi can refuse settings writes during startup or shutdown.
        pass


def migrate_backend():
    """Persist the old choice once, before Kodi's dropdown default masks it.

    Read the saved XML through the existing RunScript reader: getSetting may
    return the new default even when the user has never selected a backend,
    and the removed toggle may no longer be exposed through Kodi's API.
    """
    from resources.lib.router import _get_script_setting

    if _get_script_setting("playback_backend", "") in _BACKENDS:
        return
    value = backend_value(_get_script_setting)
    try:
        xbmcaddon.Addon("plugin.video.nzbdav").setSetting("playback_backend", value)
    except (RuntimeError, AttributeError, TypeError):
        # Kodi can refuse settings writes during startup or shutdown. Leave
        # the stored legacy value intact so the next invocation can retry.
        pass
