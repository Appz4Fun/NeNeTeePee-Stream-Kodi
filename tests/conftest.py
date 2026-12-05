# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""Mock Kodi modules for testing outside of Kodi."""

import contextlib
import os
import shutil
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from tests.kodi_mocks import install_kodi_mocks

install_kodi_mocks()


@pytest.fixture(autouse=True)
def _forget_download_server_name():
    """Drop the download server's remembered name (``i18n._SERVER_NAME``).

    ``i18n.string`` keeps the chosen server's name for a few seconds; a test
    that chose RustyGet must not rename the next test's NZBGet strings.
    """
    from resources.lib import i18n

    i18n._SERVER_NAME.update(name=None, at=0.0)
    yield
    i18n._SERVER_NAME.update(name=None, at=0.0)


@pytest.fixture(autouse=True)
def _reap_readahead_threads():
    """Stop any read-ahead prefetch daemon a test left running.

    ``prepare_stream()`` spawns a per-session ``nzbdav-readahead`` daemon
    thread (default on via ``readahead_buffer_mb``). In production
    ``_cleanup_session`` stops it and ``waitForAbort`` really blocks; in the
    test harness neither happens, so without this reaper one such daemon
    leaks per ``prepare_stream`` test and they accumulate across the suite,
    adding timer/GIL load that flakes timing-sensitive tests (for example, the
    byte-0 prefetch 0.08 s deadline). After each test, signal shutdown (so the
    loop's ``waitForAbort`` returns True and it exits) and join briefly,
    then restore the monitor defaults. Cheap no-op when none were spawned.
    """
    yield
    import threading

    leftover = [
        t
        for t in threading.enumerate()
        if t.name == "nzbdav-readahead" and t.is_alive()
    ]
    if not leftover:
        return
    monitor = sys.modules["xbmc"].Monitor.return_value
    saved_side = monitor.waitForAbort.side_effect
    saved_ret = monitor.waitForAbort.return_value
    saved_abort = monitor.abortRequested.return_value
    monitor.waitForAbort.side_effect = lambda timeout=-1: True
    monitor.abortRequested.return_value = True
    try:
        for thread in leftover:
            thread.join(timeout=2)
    finally:
        monitor.waitForAbort.side_effect = saved_side
        monitor.waitForAbort.return_value = saved_ret
        monitor.abortRequested.return_value = saved_abort


@pytest.fixture(autouse=True)
def _suppress_readahead_daemon(request):
    """Skip spawning the read-ahead prefetch daemon in tests that don't target it.

    ``prepare_stream`` spawns a per-session ``nzbdav-readahead`` daemon (read-ahead
    is on by default). Because ``Monitor.waitForAbort`` REALLY sleeps in this
    harness, that daemon backs off on real 0.25 s / 1.0 s sleeps: the autouse reaper
    then pays ~1.5 s per ``prepare_stream`` test joining it (≈30 s across the
    suite), and any daemon that outlives the reaper's join races sibling tests'
    patched ``urlopen``—the root of the nondeterministic
    ``test_prevalidated_fallback_reuses_current_probe`` full-suite flake. No general
    test asserts the daemon spawned (``_serve_proxy`` never spawns it; only
    ``prepare_stream`` does), so no-op the spawn by default.

    Exemptions keep the REAL daemon running:
      * ``real_readahead``—unit tests that exercise the spawn directly.
      * ``functional`` / ``integration`` / ``extreme``—the live/dev-box suites
        (``just functional-test`` etc.) exist to catch real prefetch/cutover races
        against actual playback; users get read-ahead by default, so suppressing it
        there would hide exactly what those suites validate. They are excluded from
        the default ``just test`` run, so this does not affect the fast unit suite's
        speed-up or de-flaking.
    """
    keep_real_daemon = ("real_readahead", "functional", "integration", "extreme")
    if any(request.node.get_closest_marker(marker) for marker in keep_real_daemon):
        yield
        return
    from resources.lib import stream_proxy

    with patch.object(
        stream_proxy.StreamProxy,
        "_start_readahead_prefetch",
        lambda self, ctx: None,
    ):
        yield


@pytest.fixture(autouse=True)
def _isolated_nzbget_submit_ledger():
    """Give every test its own NZBGet ledger, NZB cache, search cache and parse store.

    The mocked ``translatePath`` returns one shared path for the whole run, so
    without this a fleet test's sends would make a later test skip backups,
    and one test's cached search would answer a later test's search.
    """
    from resources.lib import cache as search_cache
    from resources.lib import nzb_cache, nzbget_submit_ledger, parse_store

    # Outside tmp_path: some tests assert their tmp_path stays empty.
    state = tempfile.mkdtemp(prefix="nzbdav-test-state-")
    path = os.path.join(state, "nzbget_submitted.json")
    cache_dir = os.path.join(state, "nzb_cache")
    os.makedirs(cache_dir)
    search_dir = os.path.join(state, "search_cache")
    os.makedirs(search_dir)
    try:
        with patch.object(
            nzbget_submit_ledger, "_path", return_value=path
        ), patch.object(nzb_cache, "_cache_dir", return_value=cache_dir), patch.object(
            search_cache, "_get_cache_dir", return_value=search_dir
        ), patch.object(
            # Its own file too: some tests point the search cache at a
            # folder whose parent other tests share.
            parse_store,
            "_store_path",
            return_value=os.path.join(state, "parsed_names.json"),
        ):
            # Parsed names kept by an earlier test are not this test's.
            parse_store.forget()
            yield
    finally:
        parse_store.forget()
        shutil.rmtree(state, ignore_errors=True)


@pytest.fixture
def resolver_mocks():
    """Patch the dependencies that nearly every resolver test needs.

    Before this fixture, ``tests/test_resolver_errors.py`` stacked
    6-13 ``@patch`` decorators per test function (plus the fiddly
    argument-order that comes with decorator patching). Every test
    also re-built the same ``DialogProgress`` / ``Monitor`` / time
    scaffolding. This fixture consolidates the common set and
    exposes the mocks as a namespace so tests can customize return
    values without re-threading decorator arguments.

    Defaults mirror the v0.6.20 lesson (pin ``time.time()`` to 0.0
    so elapsed stays well under the download timeout) and the
    1 s-poll / 60 s-timeout values used by almost every test.
    """
    with contextlib.ExitStack() as stack:
        xbmc_mock = stack.enter_context(patch("resources.lib.resolver.xbmc"))
        gui_mock = stack.enter_context(patch("resources.lib.resolver.xbmcgui"))
        plugin_mock = stack.enter_context(patch("resources.lib.resolver.xbmcplugin"))
        submit_mock = stack.enter_context(patch("resources.lib.resolver.submit_nzb"))
        poll_mock = stack.enter_context(
            patch("resources.lib.resolver._get_poll_settings")
        )
        status_mock = stack.enter_context(
            patch("resources.lib.resolver.get_job_status")
        )
        history_mock = stack.enter_context(
            patch("resources.lib.resolver.get_job_history")
        )
        time_mock = stack.enter_context(patch("resources.lib.resolver.time"))
        probe_mock = stack.enter_context(
            patch("resources.lib.resolver.probe_webdav_reachable")
        )

        dialog = MagicMock()
        dialog.iscanceled.return_value = False
        gui_mock.DialogProgress.return_value = dialog

        monitor = MagicMock()
        monitor.waitForAbort.return_value = False
        xbmc_mock.Monitor.return_value = monitor

        poll_mock.return_value = (1, 60)
        time_mock.time.return_value = 0.0
        # resolver._poll_until_ready uses time.monotonic for elapsed-time
        # tracking. Default to 0.0 so tests that don't override it stay
        # below the timeout; tests that need a stale clock override
        # `resolver_mocks.time.monotonic.side_effect`.
        time_mock.monotonic.return_value = 0.0

        yield SimpleNamespace(
            xbmc=xbmc_mock,
            gui=gui_mock,
            plugin=plugin_mock,
            submit=submit_mock,
            poll=poll_mock,
            status=status_mock,
            history=history_mock,
            time=time_mock,
            probe=probe_mock,
            dialog=dialog,
            monitor=monitor,
        )


@pytest.fixture(autouse=True)
def _isolated_playback_handoff_lock(monkeypatch):
    """Use real process locking without touching a Kodi profile in unit tests."""
    from resources.lib import playback_handoff

    with tempfile.TemporaryDirectory(prefix="nzbdav-handoff-test-") as folder:
        monkeypatch.setattr(
            playback_handoff, "_lock_path", lambda: os.path.join(folder, "handoff.lock")
        )
        yield


@pytest.fixture
def stateful_handoff_windows():
    """Give legacy bare window mocks Kodi's property read-back semantics.

    The real handoff, ownership validation and file lock remain in use. Preserve
    existing mock readers for properties that a test configures independently.
    """
    from resources.lib import playback_context, playback_handoff

    original = playback_handoff.handoff
    changed = {}

    def attach(home):
        old = tuple(
            getattr(home, name).side_effect
            for name in ("getProperty", "setProperty", "clearProperty")
        )
        values = {}

        def read(key):
            if key in values:
                return values[key]
            if key in (
                playback_handoff.SESSION_PROPERTY,
                playback_handoff.PENDING_PROPERTY,
            ):
                return ""
            return old[0](key) if callable(old[0]) else home.getProperty.return_value

        def write(key, value):
            if callable(old[1]):
                old[1](key, value)
            values[key] = value

        def clear(key):
            if callable(old[2]):
                old[2](key)
            values[key] = ""

        home.getProperty.side_effect = read
        home.setProperty.side_effect = write
        home.clearProperty.side_effect = clear
        changed[home] = old

    def stateful(home=None, **kwargs):
        home = home if home is not None else playback_handoff.xbmcgui.Window(10000)
        if isinstance(home, MagicMock) and home not in changed:
            attach(home)
        return original(home=home, **kwargs)

    try:
        with patch.object(
            playback_handoff, "handoff", side_effect=stateful
        ), patch.object(playback_context, "handoff", side_effect=stateful):
            yield
    finally:
        for home, previous in changed.items():
            for name, effect in zip(
                ("getProperty", "setProperty", "clearProperty"), previous
            ):
                getattr(home, name).side_effect = effect


@pytest.fixture(autouse=True)
def _offline_episode_order(monkeypatch):
    """Keep the next-episode season lookup off the network in unit tests.

    ``router_lastepisode`` asks ``episode_order`` for per-season episode
    counts whenever it recalls a pick, which would otherwise call TMDB/TVmaze
    for real. Tests that exercise the lookup pass their own ``http_get``.
    """
    from resources.lib import episode_order

    def _offline(*_args, **_kwargs):
        raise OSError("network disabled in unit tests")

    monkeypatch.setattr(episode_order, "_default_http_get", lambda: _offline)
