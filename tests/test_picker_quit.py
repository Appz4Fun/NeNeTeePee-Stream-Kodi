# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors

"""The picker's Back menu: quit, quit and drop the cache, or stay."""

import os
import tempfile
from unittest.mock import MagicMock, patch

import pytest
import resources.lib.cache as cache_module
from resources.lib import picker_quit
from resources.lib.results_dialog import (
    ACTION_NAV_BACK,
    ACTION_PREVIOUS_MENU,
    ResultsDialog,
)
from resources.lib.router_play import _handle_search_tag_and_picker
from resources.lib.router_scriptplay import _script_play_picker_and_resolve


class _Action:  # pylint: disable=too-few-public-methods
    def __init__(self, action_id):
        self._id = action_id

    def getId(self):
        return self._id


def _row(title="Movie.2024.1080p.x264"):
    return {"title": title, "size": "5000000000", "indexer": "test", "_meta": {}}


def _dialog(drop_cache=None):
    row = _row()
    return ResultsDialog(
        "results-dialog.xml",
        "",
        "Default",
        "1080i",
        results=[row],
        title="Movie",
        total_count=1,
        all_results=[row],
        drop_cache=drop_cache,
    )


@pytest.fixture(name="cache_dir")
def _cache_dir():
    """An empty search cache folder, with a 30 minute cache window."""
    with tempfile.TemporaryDirectory() as tmpdir, patch.object(
        cache_module, "_get_cache_dir", return_value=tmpdir
    ), patch.object(cache_module, "xbmcaddon") as addon_mod, patch.dict(
        cache_module._CURRENT, {"path": None}
    ):
        addon_mod.Addon.return_value.getSetting.return_value = "30"
        yield tmpdir


# ---------------------------------------------------------------------------
# The menu
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "answer, expected",
    [
        (0, picker_quit.CHOICE_QUIT),
        (1, picker_quit.CHOICE_QUIT_DROP),
        (2, picker_quit.CHOICE_STAY),
        (-1, picker_quit.CHOICE_STAY),  # Back on the menu
        (7, picker_quit.CHOICE_QUIT),  # not one of its rows
    ],
)
def test_ask_maps_the_menu_answer(answer, expected):
    with patch.object(picker_quit, "xbmcgui") as gui:
        gui.Dialog.return_value.select.return_value = answer
        assert picker_quit.ask() == expected
    heading, rows = gui.Dialog.return_value.select.call_args.args
    assert heading == "Quit the release list?"
    assert rows[0] == "Quit"
    assert rows[1].startswith("Quit & drop cache")
    assert rows[2] == "Cancel"


def test_ask_quits_when_kodi_cannot_show_the_menu():
    with patch.object(picker_quit, "xbmcgui") as gui:
        gui.Dialog.return_value.select.side_effect = RuntimeError("no window")
        assert picker_quit.ask() == picker_quit.CHOICE_QUIT


def test_drop_runs_the_callback_and_says_so():
    drop_cache = MagicMock(return_value=True)
    with patch.object(picker_quit, "notify") as notify:
        picker_quit.drop(drop_cache)
    drop_cache.assert_called_once_with()
    assert notify.call_args.args[1] == "Search cache dropped for this title"


def test_drop_that_could_not_delete_says_so():
    # cache.drop_current answers False when the file is still there.
    with patch.object(picker_quit, "notify") as notify:
        picker_quit.drop(MagicMock(return_value=False))
    assert notify.call_args.args[1] == "Could not drop the search cache for this title"


def test_drop_that_raises_is_logged_and_says_it_failed():
    drop_cache = MagicMock(side_effect=OSError("read-only"))
    with patch.object(picker_quit, "notify") as notify:
        picker_quit.drop(drop_cache)
    assert notify.call_args.args[1] == "Could not drop the search cache for this title"


# ---------------------------------------------------------------------------
# Back in the picker
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("action_id", [ACTION_NAV_BACK, ACTION_PREVIOUS_MENU])
def test_back_without_a_cache_entry_closes_at_once(action_id):
    dialog = _dialog()
    with patch.object(picker_quit, "ask") as ask:
        dialog.onAction(_Action(action_id))
    ask.assert_not_called()
    assert dialog._closed is True
    assert dialog.get_selected_result() is None


@pytest.mark.parametrize("action_id", [ACTION_NAV_BACK, ACTION_PREVIOUS_MENU])
def test_back_then_quit_closes_and_keeps_the_cache(action_id):
    drop_cache = MagicMock()
    dialog = _dialog(drop_cache)
    with patch.object(picker_quit, "ask", return_value=picker_quit.CHOICE_QUIT):
        dialog.onAction(_Action(action_id))
    drop_cache.assert_not_called()
    assert dialog._closed is True
    assert dialog.get_selected_result() is None


def test_back_then_quit_and_drop_drops_before_closing():
    order = []
    dialog = _dialog(lambda: order.append("drop"))
    dialog.close = lambda: order.append("close")
    with patch.object(
        picker_quit, "ask", return_value=picker_quit.CHOICE_QUIT_DROP
    ), patch.object(picker_quit, "notify"):
        dialog.onAction(_Action(ACTION_NAV_BACK))
    assert order == ["drop", "close"]
    assert dialog.get_selected_result() is None


def test_back_then_cancel_stays_in_the_picker_and_asks_again_next_time():
    drop_cache = MagicMock()
    dialog = _dialog(drop_cache)
    with patch.object(picker_quit, "ask", return_value=picker_quit.CHOICE_STAY) as ask:
        dialog.onAction(_Action(ACTION_NAV_BACK))
        assert dialog._closed is False
        dialog.onAction(_Action(ACTION_NAV_BACK))
    assert ask.call_count == 2
    drop_cache.assert_not_called()
    assert dialog._closed is False


def test_back_that_arrives_while_the_menu_is_open_does_not_ask_twice():
    dialog = _dialog(MagicMock())
    asked = []

    def _ask():
        asked.append(1)
        # A second Back delivered to the picker while its menu is up.
        dialog.onAction(_Action(ACTION_NAV_BACK))
        return picker_quit.CHOICE_STAY

    with patch.object(picker_quit, "ask", side_effect=_ask):
        dialog.onAction(_Action(ACTION_NAV_BACK))
    assert asked == [1]
    assert dialog._closed is False


def test_back_after_a_pick_does_not_ask():
    dialog = _dialog(MagicMock())
    dialog.close()
    with patch.object(picker_quit, "ask") as ask:
        dialog.onAction(_Action(ACTION_NAV_BACK))
    ask.assert_not_called()


# ---------------------------------------------------------------------------
# Dropping this search's cache entry
# ---------------------------------------------------------------------------


def test_no_dropper_before_any_search(cache_dir):
    del cache_dir
    assert cache_module.current_dropper() is None
    assert cache_module.drop_current() is False


def test_drop_current_deletes_only_this_search(cache_dir):
    cache_module.set_cached("movie", "Other", [_row("Other.2020.1080p")], year="2020")
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    assert len(os.listdir(cache_dir)) == 2

    drop = cache_module.current_dropper()
    assert drop is not None
    assert drop() is True

    assert cache_module.get_cached("movie", "Movie", year="2024") is None
    assert cache_module.get_cached("movie", "Other", year="2020") is not None


def test_drop_current_follows_a_cache_hit(cache_dir):
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    cache_module.set_cached("movie", "Other", [_row("Other.2020.1080p")], year="2020")
    # The picker lists the search read last, not the one written last.
    assert cache_module.get_cached("movie", "Movie", year="2024") is not None

    assert cache_module.drop_current() is True

    assert [name for name in os.listdir(cache_dir) if "Other" in name]
    assert not [name for name in os.listdir(cache_dir) if "Movie" in name]


def test_drop_current_after_a_miss_counts_as_dropped(cache_dir):
    del cache_dir
    assert cache_module.get_cached("movie", "Movie", year="2024") is None
    # The menu is still offered: the search just was not stored, and the
    # next open searches again either way.
    assert cache_module.current_dropper() is not None
    assert cache_module.drop_current() is True


def test_no_dropper_when_the_cache_is_off(cache_dir):
    del cache_dir
    cache_module.xbmcaddon.Addon.return_value.getSetting.return_value = "0"
    assert cache_module.get_cached("movie", "Movie", year="2024") is None
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    assert cache_module.current_dropper() is None


def test_drop_current_reports_a_delete_that_fails(cache_dir):
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    with patch.object(cache_module.os, "remove", side_effect=PermissionError("ro")):
        assert cache_module.drop_current() is False
    # The entry is still there and still served.
    assert len(os.listdir(cache_dir)) == 1
    assert cache_module.get_cached("movie", "Movie", year="2024") is not None


def test_dropped_entry_is_not_rewritten_by_keep_parsed(cache_dir):
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    rows = cache_module.get_cached("movie", "Movie", year="2024")
    assert cache_module.drop_current() is True
    for row in rows:
        row.pop("_meta", None)
    cache_module.keep_parsed("movie", "Movie", rows, year="2024")
    assert os.listdir(cache_dir) == []


# ---------------------------------------------------------------------------
# The pickers that have a search cache pass the dropper
# ---------------------------------------------------------------------------


def test_plugin_search_picker_gets_the_dropper(cache_dir):
    del cache_dir
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    rows = [_row()]
    with patch(
        "resources.lib.results_dialog.show_results_dialog", return_value=None
    ) as dialog, patch("resources.lib.router._tag_available", return_value=None), patch(
        "resources.lib.router_play.xbmcplugin"
    ):
        _handle_search_tag_and_picker(1, {}, rows, rows, "Movie", "2024", 1)
    assert dialog.call_args.kwargs["drop_cache"] is cache_module.drop_current


def test_plugin_play_picker_gets_the_dropper(cache_dir):
    from resources.lib.router_play import _handle_play_filter_and_select

    del cache_dir
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    rows = [_row()]
    with patch(
        "resources.lib.results_dialog.show_results_dialog", return_value=None
    ) as dialog, patch("xbmcaddon.Addon") as addon_cls, patch(
        "resources.lib.filter.filter_results", return_value=(rows, rows)
    ), patch(
        "resources.lib.router._tag_available", return_value=None
    ), patch(
        "resources.lib.router_play.xbmcplugin"
    ) as plugin:
        addon_cls.return_value.getSetting.return_value = "false"
        _handle_play_filter_and_select(9, rows, "Movie", "2024", MagicMock(), None)
    assert dialog.call_args.kwargs["drop_cache"] is cache_module.drop_current
    # Leaving the picker without a pick still resolves the handle as failed.
    assert plugin.setResolvedUrl.call_args.args[:2] == (9, False)


def test_script_picker_gets_the_dropper(cache_dir):
    del cache_dir
    cache_module.set_cached("movie", "Movie", [_row()], year="2024")
    rows = [_row()]
    with patch(
        "resources.lib.results_dialog.show_results_dialog", return_value=None
    ) as dialog:
        _script_play_picker_and_resolve({}, rows, rows, "Movie", "2024", 1, None)
    assert dialog.call_args.kwargs["drop_cache"] is cache_module.drop_current


def test_script_picker_gets_no_dropper_without_a_cached_search(cache_dir):
    del cache_dir
    rows = [_row()]
    with patch(
        "resources.lib.results_dialog.show_results_dialog", return_value=None
    ) as dialog:
        _script_play_picker_and_resolve({}, rows, rows, "Movie", "2024", 1, None)
    assert dialog.call_args.kwargs["drop_cache"] is None
