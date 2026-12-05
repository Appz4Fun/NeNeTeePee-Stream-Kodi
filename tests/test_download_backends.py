"""RustyGet and stock NZBGet: two download backends over one NZBGet protocol.

RustyGet is the backend that used to be called NZBGet (dropdown value 1). The
stock NZBGet backend (value 3) uses the upstream ``append`` call only.
"""

import base64
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from resources.lib import i18n, nzbget_api, playback_backend, router, router_conn

NZB = (
    b'<?xml version="1.0"?><nzb><file subject="a"><segments>'
    b'<segment bytes="1" number="1">id@host</segment></segments></file></nzb>'
)


def _getter(**values):
    values.setdefault("nzbget_url", "http://server:6789")
    return lambda key, default="": values.get(key, default)


@pytest.mark.parametrize(
    "values,backend,download,stock,name",
    [
        ({}, "nzbdav", False, False, "NZBGet"),
        ({"playback_backend": "0"}, "nzbdav", False, False, "NZBGet"),
        ({"playback_backend": "1"}, "rustyget", True, False, "RustyGet"),
        ({"playback_backend": "2"}, "streamnzb", False, False, "NZBGet"),
        ({"playback_backend": "3"}, "nzbget", True, True, "NZBGet"),
        # The toggle from before the dropdown: that backend is RustyGet now.
        ({"nzbget_enabled": "true"}, "rustyget", True, False, "RustyGet"),
    ],
)
def test_backend_kinds(values, backend, download, stock, name):
    getter = _getter(**values)
    assert playback_backend.get_backend(getter) == backend
    assert playback_backend.is_download_backend(backend) is download
    assert playback_backend.is_stock_nzbget(getter) is stock
    assert playback_backend.server_name(getter) == name


@pytest.mark.parametrize(
    "values,value",
    [
        ({}, "0"),
        ({"playback_backend": "1"}, "1"),
        ({"playback_backend": "3"}, "3"),
        ({"nzbget_enabled": "true"}, "1"),
        ({"playback_backend": "9"}, "0"),
    ],
)
def test_backend_value_round_trips_for_a_worker_snapshot(values, value):
    assert playback_backend.backend_value(_getter(**values)) == value


def test_saved_nzbget_choice_needs_no_migration():
    """Value 1 was NZBGet and is RustyGet: nothing is rewritten for it."""
    saved = {"playback_backend": "1"}
    with patch.object(
        router,
        "_get_script_setting",
        side_effect=lambda key, default="": saved.get(key, default),
    ), patch.object(playback_backend.xbmcaddon, "Addon") as addon:
        playback_backend.migrate_backend()
    addon.return_value.setSetting.assert_not_called()
    assert playback_backend.get_backend(saved.get) == "rustyget"


def test_server_name_reads_the_saved_settings_when_given_no_getter():
    with patch.object(
        router,
        "_get_script_setting",
        side_effect=lambda key, default="": {"playback_backend": "1"}.get(key, default),
    ):
        assert playback_backend.server_name() == "RustyGet"


# --- what each backend sends -------------------------------------------------


def _append(getter, **kwargs):
    with patch.object(
        nzbget_api, "_http_post_json", return_value=json.dumps({"result": 7})
    ) as post:
        assert nzbget_api.append_nzb(
            "http://indexer/nzb", "Release", settings_getter=getter, **kwargs
        ) == (7, None)
    (_url, payload), _kwargs = post.call_args
    return payload


def test_stock_nzbget_gets_the_upstream_append_and_the_nzb_as_fetched():
    payload = _append(_getter(playback_backend="3"), nzb_bytes=NZB, indexer="NZBgeek")
    assert payload["method"] == "append"
    params = payload["params"]
    # NZBFilename, Content, Category, Priority, AddToTop, AddPaused, DupeKey,
    # DupeScore, DupeMode, AutoCategory, PPParameters: the documented call.
    assert len(params) == 11
    assert params[0] == "Release.nzb"
    assert base64.b64decode(params[1]) == NZB
    assert params[2:10] == ["", 0, False, False, "", 0, "SCORE", False]
    # A post-processing parameter is upstream API; the NZB itself is untouched.
    assert params[10] == [["Indexer", "NZBgeek"]]


def test_rustyget_also_gets_the_indexer_written_into_the_nzb():
    payload = _append(_getter(playback_backend="1"), nzb_bytes=NZB, indexer="NZBgeek")
    body = base64.b64decode(payload["params"][1])
    assert b'<meta type="indexer">NZBgeek</meta>' in body
    assert payload["params"][10] == [["Indexer", "NZBgeek"]]


@pytest.mark.parametrize("backend", ["1", "3"])
def test_unknown_indexer_sends_no_parameter_and_no_tag(backend):
    payload = _append(_getter(playback_backend=backend), nzb_bytes=NZB)
    assert base64.b64decode(payload["params"][1]) == NZB
    assert payload["params"][10] == []


def test_worker_snapshots_carry_the_chosen_backend():
    from resources.lib.nzbget_fleet_run import _snapshot_getter
    from resources.lib.nzbget_resolver_dupes import _rescue_snapshot_getter

    for build in (_snapshot_getter, _rescue_snapshot_getter):
        stock = build(_getter(playback_backend="3"))
        assert playback_backend.is_stock_nzbget(stock) is True
        assert stock("nzbget_url") == "http://server:6789"
        rusty = build(_getter(playback_backend="1"))
        assert playback_backend.is_stock_nzbget(rusty) is False
        # A snapshot of a snapshot (the fleet re-snapshots) keeps it.
        assert playback_backend.is_stock_nzbget(build(stock)) is True


def test_submit_context_knows_a_stock_server():
    from resources.lib import nzbget_resolver

    with patch.object(nzbget_api, "completed_base_dir", return_value=None):
        for backend, stock in (("1", False), ("3", True), ("", False)):
            ctx = nzbget_resolver._build_submit_ctx(
                _getter(playback_backend=backend),
                "smb://host/share",
                None,
                60,
                lambda _url: None,
                lambda _message: None,
            )
            assert ctx.stock_nzbget is stock


# --- the connection test -----------------------------------------------------


@pytest.mark.parametrize(
    "error,supported",
    [
        (None, True),
        ({"code": -32601, "message": "Method not found"}, False),
        ({"code": 1, "message": "Invalid procedure"}, False),
        # RustyGet refusing the empty call is still RustyGet.
        ({"code": 2, "message": "Invalid parameter (DupeKey)"}, True),
    ],
)
def test_appendfleet_probe_is_false_only_for_an_unknown_method(error, supported):
    reply = {"error": error} if error else {"result": {"Chosen": 0, "Members": []}}
    with patch.object(
        nzbget_api, "_http_post_json", return_value=json.dumps(reply)
    ) as post:
        assert nzbget_api.supports_appendfleet(_getter()) is supported
    payload = post.call_args.args[1]
    # No NZB is named, so nothing can be queued by the question.
    assert payload["method"] == "appendfleet"
    assert payload["params"] == ["", "", 0, 1]


def test_appendfleet_probe_counts_a_network_failure_as_supported():
    with patch.object(nzbget_api, "_http_post_json", side_effect=OSError("down")):
        assert nzbget_api.supports_appendfleet(_getter()) is True


@pytest.mark.parametrize(
    "backend,reachable,is_rustyget,toast,dialog,probed",
    [
        ("1", True, True, 30224, None, True),
        # RustyGet chosen, stock server: still usable, so say what to choose
        # in a dialog (the sentence is too long for a toast).
        ("1", True, False, None, 30802, True),
        ("1", False, True, 30225, None, False),
        # A stock NZBGet choice is never asked about appendfleet.
        ("3", True, False, 30224, None, False),
        ("3", False, False, 30225, None, False),
    ],
)
def test_connection_test_names_the_right_backend(
    backend, reachable, is_rustyget, toast, dialog, probed
):
    import xbmcgui

    with patch.object(
        nzbget_api, "test_connection", return_value=(reachable, None)
    ), patch.object(
        nzbget_api, "supports_appendfleet", return_value=is_rustyget
    ) as probe, patch.object(
        playback_backend, "get_setting", _getter(playback_backend=backend)
    ), patch(
        "resources.lib.http_util.notify"
    ) as notify, patch.object(
        xbmcgui, "Dialog"
    ) as box, patch.object(
        router, "_string", side_effect=lambda msg_id: msg_id
    ):
        router_conn._test_nzbget_connection()
    assert [call.args[1] for call in notify.call_args_list] == (
        [toast] if toast else []
    )
    assert [call.args[1] for call in box.return_value.ok.call_args_list] == (
        [dialog] if dialog else []
    )
    assert probe.called is probed


# --- what the user reads -----------------------------------------------------


def _choose(backend):
    return patch.object(
        router,
        "_get_script_setting",
        side_effect=lambda key, default="": {"playback_backend": backend}.get(
            key, default
        ),
    )


@pytest.mark.parametrize(
    "backend,text",
    [
        ("1", "Sending 4 NZBs to RustyGet..."),
        ("3", "Sending 4 NZBs to NZBGet..."),
        ("0", "Sending 4 NZBs to NZBGet..."),
    ],
)
def test_strings_name_the_chosen_server(backend, text):
    with _choose(backend):
        assert i18n.fmt(30617, 4) == text


def test_kodi_supplied_strings_are_renamed_too():
    with _choose("1"), patch.object(i18n.xbmcaddon, "Addon") as addon:
        addon.return_value.getLocalizedString.return_value = "NZBGet connection OK"
        assert i18n.string(30224) == "RustyGet connection OK"


def test_text_that_tells_the_two_servers_apart_is_left_as_written():
    with _choose("1"):
        assert i18n.string(30208) == "NZBGet"
        message = i18n.string(30802)
    assert "this server is not RustyGet" in message
    assert message.endswith("set Playback backend to NZBGet.")


def test_strings_without_the_server_never_read_settings():
    with patch.object(router, "_get_script_setting") as read:
        assert i18n.string(30100) == "Download failed"
    read.assert_not_called()


def test_server_name_is_reread_after_a_few_seconds():
    with _choose("1"):
        assert i18n.string(30224) == "RustyGet connection OK"
    with _choose("3"):
        # Remembered for a moment: the download dialog asks many times a second.
        assert i18n.string(30224) == "RustyGet connection OK"
        i18n._SERVER_NAME["at"] -= i18n._SERVER_NAME_TTL + 1
        assert i18n.string(30224) == "NZBGet connection OK"


def test_unreadable_settings_leave_the_text_as_written():
    with patch.object(router, "_get_script_setting", side_effect=OSError("gone")):
        assert i18n.string(30224) == "NZBGet connection OK"


def test_downloaded_pack_row_names_the_chosen_server():
    from resources.lib import season_pack

    record = {"backend": "nzbget", "job_name": "Show.S01.1080p"}
    with _choose("1"):
        assert season_pack.picker_result(record, "S01")["indexer"] == "RustyGet"
    with _choose("3"):
        assert season_pack.picker_result(record, "S01")["indexer"] == "NZBGet"
    record["backend"] = "nzbdav"
    assert season_pack.picker_result(record, "S01")["indexer"] == "nzbdav"


# --- settings ----------------------------------------------------------------


def _po_strings():
    path = (
        Path(__file__).parents[1]
        / "repo/plugin.video.nzbdav/resources/language"
        / "resource.language.en_gb/strings.po"
    )
    text = path.read_text(encoding="utf-8")
    strings = {}
    for block in text.split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) >= 2 and lines[0].startswith('msgctxt "#'):
            strings[int(lines[0][10:-1])] = lines[1][len('msgid "') : -1]
    return strings


def test_backend_names_and_shared_labels():
    strings = _po_strings()
    assert strings[30801] == "RustyGet"
    assert strings[30208] == "NZBGet"
    # One set of server settings serves both, so its labels name neither.
    for msg_id in (30211, 30212, 30213, 30214, 30215):
        assert "NZBGet" not in strings[msg_id] and "RustyGet" not in strings[msg_id]
    assert "RustyGet" in strings[30604] and "NZBGet" in strings[30604]
    for msg_id in (30801, 30802, 30211, 30212, 30213, 30214, 30215):
        assert i18n._FALLBACK_STRINGS[msg_id] == strings[msg_id]


# --- the whole submit, call by call -------------------------------------------

# Every method the stock NZBGet backend may call is in the upstream API
# reference (nzbget.com/documentation/api).
UPSTREAM_METHODS = {
    "version",
    "append",
    "config",
    "listgroups",
    "history",
    "editqueue",
    "loadlog",
    "status",
}


def _fake_server(calls, known=frozenset(UPSTREAM_METHODS)):
    """A server that records each call and answers the ones it knows."""
    next_id = [40]

    def post(_url, payload, **_kwargs):
        if hasattr(payload, "read"):  # the streamed appendfleet body
            payload = json.loads(payload.read().decode("utf-8"))
        method = payload["method"]
        calls.append((method, payload["params"]))
        if method not in known:
            return json.dumps({"error": {"code": 1, "message": "Invalid procedure"}})
        if method == "append":
            next_id[0] += 1
            return json.dumps({"result": next_id[0]})
        if method == "appendfleet":
            return json.dumps(
                {
                    "result": {
                        "Chosen": 41,
                        "Members": [
                            {"NZBID": 41, "Status": "QUEUED", "Alive": 100},
                            {"NZBID": 42, "Status": "BACKUP", "Alive": 99},
                        ],
                    }
                }
            )
        if method == "config":
            return json.dumps({"result": [{"Name": "DupeCheck", "Value": "yes"}]})
        return json.dumps({"result": []})

    return post


def _submit(backend, calls, known=frozenset(UPSTREAM_METHODS)):
    import pathlib
    import threading
    from contextlib import ExitStack
    from types import SimpleNamespace

    from resources.lib import nzbget_resolver
    from resources.lib.nzbget_fleet_run import submit_fleet

    def body(url):
        return NZB.replace(b"id@host", url.encode() + b"@host")

    getter = _getter(playback_backend=backend)
    ctx = SimpleNamespace(
        settings_getter=getter,
        stock_nzbget=playback_backend.is_stock_nzbget(getter),
        dupe={
            "key": "k",
            "pick": {"indexer": "NZBgeek"},
            "backups": [{"link": "backup", "title": "T", "indexer": "NZB Finder"}],
            "max_backups": -1,
        },
        dialog=None,
        cancel_event=threading.Event(),
        submitted_nzbids=[],
        adopted_nzbids=[],
    )
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(nzbget_api, "_http_post_json", _fake_server(calls, known))
        )
        stack.enter_context(
            patch.object(
                nzbget_api, "fetch_nzb_bytes", side_effect=lambda url, **_kw: body(url)
            )
        )
        stack.enter_context(
            patch.object(
                nzbget_api,
                "download_nzb",
                side_effect=lambda url, path, **_kw: pathlib.Path(path).write_bytes(
                    body(url)
                ),
            )
        )
        stack.enter_context(
            patch(
                "resources.lib.nzbget_fleet_run._fleet_backups",
                side_effect=lambda dupe, *_a, **_kw: dupe["backups"],
            )
        )
        stack.enter_context(
            patch.object(
                nzbget_resolver, "_copy_vetoed_after_append", return_value=False
            )
        )
        stack.enter_context(patch.object(nzbget_resolver, "_notify"))
        result = submit_fleet(ctx, "pick", "T", "k")
        nzbget_resolver._discard_parked_pick(ctx)
    return result, ctx


def test_stock_nzbget_submit_uses_only_upstream_calls():
    calls = []
    (nzbid, error), _ctx = _submit("3", calls)
    assert (nzbid, error) == (41, None)
    methods = [method for method, _params in calls]
    assert set(methods) <= UPSTREAM_METHODS
    assert "appendfleet" not in methods
    appends = [params for method, params in calls if method == "append"]
    # One NZB per call, the pick first, each sent exactly as fetched.
    assert [params[0] for params in appends] == ["T.nzb", "T.nzb"]
    bodies = [base64.b64decode(params[1]) for params in appends]
    assert bodies == [
        NZB.replace(b"id@host", b"pick@host"),
        NZB.replace(b"id@host", b"backup@host"),
    ]
    assert all(b"<meta" not in sent for sent in bodies)
    assert [params[10] for params in appends] == [
        [["Indexer", "NZBgeek"]],
        [["Indexer", "NZB Finder"]],
    ]
    # Same DupeKey, the pick scored higher: NZBGet parks the other as a backup.
    assert [params[6] for params in appends] == ["k", "k"]
    assert appends[0][7] > appends[1][7]


def test_rustyget_submit_sends_one_fleet():
    calls = []
    (nzbid, error), ctx = _submit("1", calls, UPSTREAM_METHODS | {"appendfleet"})
    assert (nzbid, error) == (41, None)
    methods = [method for method, _params in calls]
    assert methods.count("appendfleet") == 1
    assert "append" not in methods
    assert ctx.bulk_fleet is True
    params = next(params for method, params in calls if method == "appendfleet")
    assert params[4::2] == ["T [NZBgeek copy 01].nzb", "T [NZB Finder copy 02].nzb"]
    assert all(
        b'<meta type="indexer">' in base64.b64decode(sent) for sent in params[5::2]
    )


def test_rustyget_choice_on_a_stock_server_still_downloads():
    """Someone upgrading with a stock server keeps working before they switch."""
    calls = []
    (nzbid, error), ctx = _submit("1", calls)
    assert (nzbid, error) == (41, None)
    methods = [method for method, _params in calls]
    assert methods.count("appendfleet") == 1
    assert methods.count("append") == 2
    assert ctx.bulk_fleet is False
