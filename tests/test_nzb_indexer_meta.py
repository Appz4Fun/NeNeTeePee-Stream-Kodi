"""The source indexer's name in the NZBs and copy names sent to NZBGet."""

import base64
import io
import json
from unittest.mock import patch

import pytest
from resources.lib import nzb_indexer_meta, nzbget_api
from resources.lib.nzbget_fleet_identity import (
    member_filename,
    record_members,
    release_name,
)
from resources.lib.nzbget_fleet_payload import fleet_payload
from resources.lib.xml_safety import safe_fromstring

_NS = "{http://www.newzbin.com/DTD/2003/nzb}"
_FILE = (
    b'<file poster="p" date="1" subject="s"><groups><group>a.b</group></groups>'
    b'<segments><segment bytes="1" number="1">id@example</segment></segments></file>'
)
_OPEN = b'<?xml version="1.0" encoding="UTF-8"?>\n<nzb xmlns="http://www.newzbin.com/DTD/2003/nzb">'


def _nzb(head=b"", files=1):
    return _OPEN + head + _FILE * files + b"</nzb>"


def _metas(nzb_bytes):
    """``[(type, text)]`` of every head meta, read by the add-on's XML parser."""
    root = safe_fromstring(nzb_bytes)
    assert root.tag == _NS + "nzb"
    return [
        (meta.get("type"), meta.text or "")
        for head in root.findall(_NS + "head")
        for meta in head.findall(_NS + "meta")
    ]


def _files(nzb_bytes):
    return len(safe_fromstring(nzb_bytes).findall(_NS + "file"))


# --- the tag in the NZB ---------------------------------------------------


def test_nzb_without_head_gets_a_head_holding_the_tag():
    out = nzb_indexer_meta.inject(_nzb(), "NZBgeek")
    assert out == (
        _OPEN + b'<head><meta type="indexer">NZBgeek</meta></head>' + _FILE + b"</nzb>"
    )
    assert _metas(out) == [("indexer", "NZBgeek")]
    assert _files(out) == 1
    assert len(safe_fromstring(out).findall(_NS + "head")) == 1


def test_existing_head_keeps_its_password_and_gains_the_tag():
    head = b'<head><meta type="password">secret</meta></head>'
    out = nzb_indexer_meta.inject(_nzb(head), "NZB Finder")
    assert out == _nzb(
        b'<head><meta type="password">secret</meta>'
        b'<meta type="indexer">NZB Finder</meta></head>'
    )
    assert _metas(out) == [("password", "secret"), ("indexer", "NZB Finder")]


@pytest.mark.parametrize(
    "existing",
    [
        b'<meta type="indexer">DrunkenSlug</meta>',
        b"<meta type='indexer'>DrunkenSlug</meta>",
        b'<meta  type = "Indexer" >DrunkenSlug</meta >',
        b'<meta type="indexer"><![CDATA[DrunkenSlug]]></meta>',
    ],
)
def test_existing_indexer_tag_is_neither_duplicated_nor_overwritten(existing):
    body = _nzb(b'<head><meta type="password">pw</meta>' + existing + b"</head>")
    assert nzb_indexer_meta.inject(body, "NZBgeek") == body


@pytest.mark.parametrize(
    "empty",
    [
        b'<meta type="indexer"></meta>',
        b'<meta type="indexer">  \n </meta>',
        b'<meta type="indexer"/>',
        b'<meta type="indexer"><!-- none --></meta>',
    ],
)
def test_empty_indexer_tag_does_not_count_as_named(empty):
    out = nzb_indexer_meta.inject(_nzb(b"<head>" + empty + b"</head>"), "altHUB")
    assert ("indexer", "altHUB") in _metas(out)
    assert out.count(b'<meta type="indexer">altHUB</meta></head>') == 1


def test_self_closed_meta_before_a_named_indexer_tag_is_read_apart():
    head = b'<head><meta type="x"/><meta type="indexer">Slug</meta></head>'
    assert nzb_indexer_meta.inject(_nzb(head), "NZBgeek") == _nzb(head)


@pytest.mark.parametrize("head", [b"<head/>", b"<head />", b"<head></head>"])
def test_empty_head_is_filled_not_doubled(head):
    out = nzb_indexer_meta.inject(_nzb(head), "NZBgeek")
    assert _metas(out) == [("indexer", "NZBgeek")]
    assert len(safe_fromstring(out).findall(_NS + "head")) == 1


def test_special_xml_characters_are_escaped_and_brackets_dropped():
    out = nzb_indexer_meta.inject(_nzb(), "A&B <[Usenet]> Co")
    assert b'<meta type="indexer">A&amp;B &lt;Usenet&gt; Co</meta>' in out
    assert _metas(out) == [("indexer", "A&B <Usenet> Co")]


def test_name_outside_ascii_reads_back_in_any_declared_encoding():
    latin = (
        b'<?xml version="1.0" encoding="ISO-8859-1"?><nzb><head>'
        b'<meta type="title">Caf\xe9</meta></head></nzb>'
    )
    out = nzb_indexer_meta.inject(latin, "Indéx ☃")
    root = safe_fromstring(out)
    assert [(m.get("type"), m.text) for m in root.iter("meta")] == [
        ("title", "Café"),
        ("indexer", "Indéx ☃"),
    ]
    assert out.isascii() is False and b"&#233;" in out and b"&#9731;" in out


@pytest.mark.parametrize("name", ["", None, "   ", "[]", "\x00\x07", 7])
def test_unknown_indexer_leaves_the_nzb_untouched(name):
    body = _nzb()
    assert nzb_indexer_meta.inject(body, name) is body


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"not xml at all",
        b"<html><body>Sign in <nzb></nzb></body></html>",
        b"<rss><channel><item><nzb/></item></channel></rss>",
        b"<nzb/>",
        b"<nzb><head><meta type='a'>b</meta>" + _FILE + b"</head></nzb>",
        '<?xml version="1.0" encoding="UTF-16"?><nzb></nzb>'.encode("utf-16"),
        "<nzb></nzb>".encode("utf-16-le"),
    ],
)
def test_bodies_that_are_not_a_plain_nzb_start_are_sent_unchanged(body):
    assert nzb_indexer_meta.inject(body, "NZBgeek") == body


def test_markup_inside_comments_and_the_doctype_is_not_taken_for_real():
    lead = (
        b'<?xml version="1.0"?><!-- <nzb><head></head> <file> -->\n'
        b'<!DOCTYPE nzb PUBLIC "-//newzBin//DTD NZB 1.1//EN" "nzb-1.1.dtd">\n'
        b'<nzb xmlns="http://www.newzbin.com/DTD/2003/nzb">'
    )
    rest = b'<!-- <head><meta type="indexer">Fake</meta></head> -->' + _FILE + b"</nzb>"
    out = nzb_indexer_meta.inject(lead + rest, "NZBgeek")
    assert out == lead + b'<head><meta type="indexer">NZBgeek</meta></head>' + rest
    assert _metas(out) == [("indexer", "NZBgeek")]


def test_attribute_holding_a_closing_bracket_does_not_end_the_nzb_tag():
    body = b'<nzb note="a>b" xmlns="http://www.newzbin.com/DTD/2003/nzb">' + _FILE
    out = nzb_indexer_meta.inject(body + b"</nzb>", "NZBgeek")
    assert out.startswith(
        b'<nzb note="a>b" xmlns="http://www.newzbin.com/DTD/2003/nzb"><head>'
    )
    assert _metas(out) == [("indexer", "NZBgeek")]


def test_first_file_far_into_a_large_nzb_is_still_found():
    comment = b"<!--" + b"x" * (200 * 1024) + b"-->"
    out = nzb_indexer_meta.inject(_OPEN + comment + _FILE * 3 + b"</nzb>", "NZBgeek")
    assert _metas(out) == [("indexer", "NZBgeek")]
    assert _files(out) == 3


def test_nzb_with_no_file_inside_the_search_window_is_sent_unchanged():
    body = _OPEN + b"<!--" + b"x" * (2 * 1024 * 1024) + b"-->" + _FILE + b"</nzb>"
    assert nzb_indexer_meta.inject(body, "NZBgeek") is body


def test_stream_start_plus_rest_equals_the_in_memory_result():
    body = _nzb(b'<head><meta type="password">pw</meta></head>', files=2000)
    source = io.BytesIO(body)
    start = nzb_indexer_meta.read_start(source, "NZBgeek")
    assert start + source.read() == nzb_indexer_meta.inject(body, "NZBgeek")
    assert len(start) < len(body)


def test_stream_is_not_read_for_an_unknown_indexer():
    source = io.BytesIO(_nzb())
    assert nzb_indexer_meta.read_start(source, "") == b""
    assert source.tell() == 0


# --- the name itself --------------------------------------------------------


@pytest.mark.parametrize(
    "raw, clean",
    [
        ("NZBgeek", "NZBgeek"),
        ("  NZB   Finder \t\n", "NZB Finder"),
        ("Drunken[Slug]", "DrunkenSlug"),
        ("alt\x00HUB\x07\x1b\x7f\x9f", "altHUB"),
        ("line\r\nbreak here", "line break here"),
        ("A&B <x>", "A&B <x>"),
        ("\ud800lone￿", "lone"),
        ("[ ]", ""),
        (None, ""),
        (b"bytes", ""),
    ],
)
def test_clean_name(raw, clean):
    assert nzb_indexer_meta.clean_name(raw) == clean


def test_clean_name_is_cut_to_64_utf8_bytes_on_a_character_boundary():
    assert nzb_indexer_meta.clean_name("x" * 100) == "x" * 64
    cut = nzb_indexer_meta.clean_name("x" * 63 + "é" + "tail")
    assert cut == "x" * 63  # the two-byte character would end at byte 65
    assert len(nzb_indexer_meta.clean_name("☃" * 40).encode("utf-8")) == 63
    assert nzb_indexer_meta.clean_name("x" * 63 + " yz") == "x" * 63


def test_supplier_prefers_the_listing_that_delivered_the_nzb():
    assert nzb_indexer_meta.supplier({"indexer": " NZBgeek "}) == "NZBgeek"
    row = {"indexer": "NZBgeek", nzb_indexer_meta.SUPPLIED_BY: "NZB Finder"}
    assert nzb_indexer_meta.supplier(row) == "NZB Finder"
    # A mirror with no name delivered it: the first listing's name would be wrong.
    row[nzb_indexer_meta.SUPPLIED_BY] = ""
    assert nzb_indexer_meta.supplier(row) == ""
    assert nzb_indexer_meta.supplier({}) == ""
    assert nzb_indexer_meta.supplier(None) == ""


# --- copy names -------------------------------------------------------------


def test_copy_name_with_a_known_indexer():
    row = {"title": "Show.S01E01.1080p.WEB-GRP", "indexer": "NZBgeek"}
    assert member_filename(row, 1) == "Show.S01E01.1080p.WEB-GRP [NZBgeek copy 01].nzb"
    row["indexer"] = "NZB Finder"
    assert (
        member_filename(row, 12) == "Show.S01E01.1080p.WEB-GRP [NZB Finder copy 12].nzb"
    )


@pytest.mark.parametrize("row", [{}, {"indexer": ""}, {"indexer": None}])
def test_copy_name_with_an_unknown_indexer(row):
    assert member_filename(dict(row, title="T"), 1) == "T [copy 01].nzb"
    assert member_filename(row, 2) == "submission [copy 02].nzb"


def test_copy_name_drops_brackets_and_keeps_other_special_characters():
    row = {"title": "T", "indexer": "A&B <[Use]net>\t[x]"}
    name = member_filename(row, 1)
    assert name == "T [A&B <Usenet> x copy 01].nzb"
    assert name.count("[") == name.count("]") == 1


def test_copy_name_uses_the_supplying_mirror():
    row = {
        "title": "T",
        "indexer": "NZBgeek",
        nzb_indexer_meta.SUPPLIED_BY: "altHUB",
    }
    assert member_filename(row, 3) == "T [altHUB copy 03].nzb"


@pytest.mark.parametrize(
    "name",
    [
        "Movie.2024 [NZBgeek copy 01]",
        "Movie.2024 [NZB Finder copy 02].nzb",
        "Movie.2024 [copy 03]",
        "Movie.2024 [copy 04].nzb",
        "Movie.2024 [NZBDAV copy 05]",
        "Movie.2024 [A&B <Usenet> copy 06].nzb",
    ],
)
def test_release_name_drops_every_copy_label(name):
    assert release_name(name) == "Movie.2024"


@pytest.mark.parametrize(
    "name",
    [
        "Movie.2024",
        "Movie.2024 [1080p]",
        "Movie.2024 [copy]",
        "Movie.2024 [a]b copy 01]",
        "Movie.2024[NZBgeek copy 01]",
        "Movie [NZBgeek copy 01] extended",
    ],
)
def test_release_name_keeps_names_without_a_copy_label(name):
    assert release_name(name) == name


def test_release_name_round_trips_every_copy_name():
    for indexer in ("NZBgeek", "NZB Finder", "", "A&B <[x]>"):
        row = {"title": "Some [Group] Title", "indexer": indexer}
        assert release_name(member_filename(row, 7)) == "Some [Group] Title"


def test_echoed_copy_names_map_back_to_their_rows():
    geek = {"title": "T", "indexer": "NZBgeek", "link": "a"}
    finder = {"title": "T", "indexer": "NZB Finder", "link": "b"}
    reply = {
        "Members": [
            {"Name": "T [NZB Finder copy 02]", "NZBID": 8, "Status": "BACKUP"},
            {"Name": "T [NZBgeek copy 01].nzb", "NZBID": 7, "Status": "QUEUED"},
        ]
    }
    with patch("resources.lib.nzbget_submit_ledger.record"):
        mapped = record_members(reply, [(geek, b"x", None), (finder, b"y", None)], "k")
    assert mapped == [8, 7]
    assert (geek["_nzbid"], finder["_nzbid"]) == (7, 8)


# --- appendfleet ------------------------------------------------------------


def _decoded_members(payload):
    params = json.load(payload)["params"]
    return [
        (name, base64.b64decode(content))
        for name, content in zip(params[4::2], params[5::2])
    ]


@pytest.mark.parametrize("files", [1, 2, 3, 700, 2000])
def test_spooled_member_is_streamed_with_the_tag(tmp_path, files):
    body = _nzb(b'<head><meta type="password">pw</meta></head>', files=files)
    path = tmp_path / "00001.nzb"
    path.write_bytes(body)
    members = [
        {
            "NZBFilename": "T [NZBgeek copy 01].nzb",
            "ContentPath": str(path),
            "Indexer": "NZBgeek",
        },
        {"NZBFilename": "T [copy 02].nzb", "ContentPath": str(path)},
        {"NZBFilename": "T [copy 03].nzb", "Content": "aGVsbG8="},
    ]
    with fleet_payload(["k", "movies", 0, 45], members) as payload:
        raw = payload.read()
        payload.seek(0)
        decoded = _decoded_members(payload)
    assert decoded == [
        ("T [NZBgeek copy 01].nzb", nzb_indexer_meta.inject(body, "NZBgeek")),
        ("T [copy 02].nzb", body),
        ("T [copy 03].nzb", b"hello"),
    ]
    assert _metas(decoded[0][1]) == [("password", "pw"), ("indexer", "NZBgeek")]
    # One base64 run per member: padding only at its very end.
    for content in json.loads(raw)["params"][5::2]:
        assert "=" not in content.rstrip("=")
    assert path.read_bytes() == body  # the spool file is left as fetched


def test_bulk_member_names_the_indexer_in_memory_and_on_disk(tmp_path):
    from resources.lib.nzbget_bulk import _member

    row = {"title": "T", "indexer": "NZBgeek"}
    in_memory = _member(row, _nzb(), 1)
    assert in_memory["NZBFilename"] == "T [NZBgeek copy 01].nzb"
    assert _metas(base64.b64decode(in_memory["Content"])) == [("indexer", "NZBgeek")]
    assert "Indexer" not in in_memory

    path = str(tmp_path / "00002.nzb")
    spooled = _member(row, path, 2)
    assert spooled == {
        "NZBFilename": "T [NZBgeek copy 02].nzb",
        "ContentPath": path,
        "Indexer": "NZBgeek",
    }

    unknown = _member({"title": "T"}, path, 3)
    assert unknown == {"NZBFilename": "T [copy 03].nzb", "ContentPath": path}
    body = _nzb()
    assert base64.b64decode(_member({"title": "T"}, body, 4)["Content"]) == body


# --- append -----------------------------------------------------------------


def _append(indexer=None, body=None):
    captured = {}

    def fake_post(_url, payload, **_kw):
        captured.update(payload)
        return '{"result": 42, "error": null}'

    def getter(key, default=""):
        return {"nzbget_url": "http://server"}.get(key, default)

    extra = {} if indexer is None else {"indexer": indexer}
    with patch.object(nzbget_api, "_http_post_json", side_effect=fake_post):
        result = nzbget_api.append_nzb(
            "http://indexer/x.nzb",
            "The.Movie.2024",
            settings_getter=getter,
            nzb_bytes=_nzb() if body is None else body,
            **extra,
        )
    assert result == (42, None)
    assert captured["method"] == "append"
    return captured["params"]


def test_append_names_the_indexer_in_pp_parameters_and_in_the_nzb():
    params = _append("NZB [Finder]")
    assert len(params) == 11
    assert params[0] == "The.Movie.2024.nzb"
    assert params[9] is False
    assert params[10] == [["Indexer", "NZB Finder"]]
    assert _metas(base64.b64decode(params[1])) == [("indexer", "NZB Finder")]


def test_append_keeps_an_indexer_tag_the_nzb_already_has():
    body = _nzb(b'<head><meta type="indexer">DrunkenSlug</meta></head>')
    params = _append("NZBgeek", body)
    assert params[10] == [["Indexer", "NZBgeek"]]
    assert base64.b64decode(params[1]) == body


@pytest.mark.parametrize("indexer", [None, "", "  ", "[]"])
def test_append_with_an_unknown_indexer_is_sent_as_before(indexer):
    params = _append(indexer)
    assert params[10] == []
    assert base64.b64decode(params[1]) == _nzb()


def test_backup_append_passes_the_supplying_indexer():
    from resources.lib import nzbget_resolver

    backup = {
        "title": "T",
        "link": "u",
        "indexer": "NZBgeek",
        nzb_indexer_meta.SUPPLIED_BY: "altHUB",
    }
    with patch.object(nzbget_api, "append_nzb", return_value=(5, None)) as append:
        assert nzbget_resolver._append_one_backup("u", backup, "k", None, b"x") == 5
    assert append.call_args.kwargs["indexer"] == "altHUB"


def test_plain_pick_append_passes_the_selected_indexer():
    from types import SimpleNamespace

    from resources.lib import nzbget_resolver

    ctx = SimpleNamespace(dupe=None, settings_getter=None, pick_indexer="NZBgeek")
    with patch.object(nzbget_api, "append_nzb", return_value=(5, None)) as append:
        assert nzbget_resolver._submit_pick(ctx, "u", "T", "") == (5, None)
    assert append.call_args.kwargs["indexer"] == "NZBgeek"


@pytest.mark.parametrize("entry", ["play_nzbget", "resolve_and_play_nzbget"])
def test_selected_indexer_reaches_the_submit_context(entry):
    from resources.lib import nzbget_resolver

    params = {"nzburl": "u", "title": "T", "_selected_indexer": "NZB Finder"}
    with patch.object(nzbget_resolver, "_run_nzbget_backend") as backend:
        if entry == "play_nzbget":
            nzbget_resolver.play_nzbget("u", "T", params=params)
        else:
            nzbget_resolver.resolve_and_play_nzbget(1, params)
    assert backend.call_args.kwargs["pick_indexer"] == "NZB Finder"


# --- bytes no parser has vetted ---------------------------------------------


def test_head_text_inside_cdata_is_not_taken_for_markup():
    head = (
        b'<head><meta type="note"><![CDATA[</head> <meta type="indexer">Fake</meta>'
        b" <file> ]]></meta></head>"
    )
    out = nzb_indexer_meta.inject(_nzb(head), "NZBgeek")
    tag = b'<meta type="indexer">NZBgeek</meta>'
    assert out == _nzb(head[: -len(b"</head>")] + tag + b"</head>")
    assert _metas(out)[-1] == ("indexer", "NZBgeek")
    assert _files(out) == 1


@pytest.mark.parametrize(
    "body",
    [
        b"<!DOCTYPE " + b"[]" * 40,
        b"<!DOCTYPE [" + b"]" * 200000,
        b"<!DOCTYPE [" * 90000,
        b'<!DOCTYPE "' * 90000,
        b"<!DOCTYPE '\"" * 90000,
        b"<nzb " * 200000,
        b'<nzb a="' * 100000,
        b"<nzb><head>" + b'<meta type="indexer">' * 40000,
        b"<nzb><head>" + b"<meta " * 150000,
        b"<nzb>" + b"<head>" * 150000,
        b"<?" * 400000,
        b"<!--" * 200000,
        b"<![CDATA[" * 100000,
        b"<" * 900000,
    ],
)
def test_hostile_bodies_are_answered_at_once_and_sent_unchanged(body):
    import time

    started = time.monotonic()
    assert nzb_indexer_meta.inject(body, "NZBgeek") is body
    source = io.BytesIO(body)
    start = nzb_indexer_meta.read_start(source, "NZBgeek")
    assert start + source.read() == body
    # Milliseconds when each pattern stops at once; minutes if one rescans.
    assert time.monotonic() - started < 5


@pytest.mark.parametrize(
    "body",
    [b"<nzb><head " * 90000, b"<nzb><file " * 90000, b"<nzb>" + b"</head>" * 100000],
)
def test_hostile_bodies_with_a_real_nzb_start_are_answered_at_once(body):
    import time

    started = time.monotonic()
    out = nzb_indexer_meta.inject(body, "NZBgeek")
    assert out == b'<nzb><head><meta type="indexer">NZBgeek</meta></head>' + body[5:]
    assert time.monotonic() - started < 5


@pytest.mark.parametrize(
    "attributes",
    [
        b"a" * 900000,
        b" a" * 400000,
        b" a=" * 300000,
        b" a = " * 180000,
        b" a='1'" * 150000,
        b" a='1' " + b"b" * 800000,
        b" type='" + b"&#1" * 300000 + b"'",
    ],
)
def test_hostile_meta_attributes_are_read_in_one_pass(attributes):
    import time

    meta = b"<meta " + attributes + b">Q</meta>"
    started = time.monotonic()
    out = nzb_indexer_meta.inject(_plain(b"<head>" + meta + b"</head>"), "NZBgeek")
    assert out == _plain(b"<head>" + meta + _TAGGED + b"</head>")
    assert time.monotonic() - started < 5


def test_force_rescue_names_the_indexer_of_the_body_it_sends(tmp_path):
    from types import SimpleNamespace

    from resources.lib import nzbget_resolver

    parked = tmp_path / "pick.nzb"
    parked.write_bytes(_nzb())
    ctx = SimpleNamespace(
        settings_getter=lambda _key, default="": default,
        dupe={"key": "k", "pick_score": 9},
        submitted_nzbids=[],
        pick_indexer="NZBgeek",
        pick_nzb_indexer="altHUB",
        pick_nzb_path=str(parked),
    )
    rescue = nzbget_resolver._pick_rescue_callable(ctx, "http://i/x.nzb", "T")
    with patch.object(
        nzbget_api, "active_group_by_name", return_value=False
    ), patch.object(nzbget_api, "append_nzb", return_value=(55, None)) as append:
        assert rescue() == 55
        # The parked body came from a mirror: it is named, not the pick's own.
        assert append.call_args.kwargs["nzb_bytes"] == _nzb()
        assert append.call_args.kwargs["indexer"] == "altHUB"
        # Nothing parked: the pick's own link is fetched again.
        ctx.pick_nzb_path = None
        assert rescue() == 55
        assert "nzb_bytes" not in append.call_args.kwargs
        assert append.call_args.kwargs["indexer"] == "NZBgeek"


# --- only the root's own head, and that head's own metas --------------------


def _plain(body):
    return b"<nzb>" + body + _FILE + b"</nzb>"


_TAGGED = b'<meta type="indexer">NZBgeek</meta>'


def test_head_nested_in_another_element_is_not_the_nzb_head():
    nested = b"<x><head><meta type='indexer'>Q</meta></head></x>"
    out = nzb_indexer_meta.inject(_plain(nested), "NZBgeek")
    assert out == _plain(b"<head>" + _TAGGED + b"</head>" + nested)
    root = safe_fromstring(out)
    assert [(m.get("type"), m.text) for m in root.findall("head/meta")] == [
        ("indexer", "NZBgeek")
    ]


def test_head_after_another_child_is_still_the_nzb_head():
    out = nzb_indexer_meta.inject(_plain(b"<x a='1'/><y>t</y><head></head>"), "NZBgeek")
    assert out == _plain(b"<x a='1'/><y>t</y><head>" + _TAGGED + b"</head>")


@pytest.mark.parametrize(
    "meta",
    [
        b'<meta TYPE="indexer">Q</meta>',
        b'<meta xtype="indexer">Q</meta>',
        b'<meta type="indexers">Q</meta>',
        b'<x><meta type="indexer">Q</meta></x>',
        b'<meta type="indexer">&#32;&#x20;&#9;&#xA;&#13;</meta>',
        b'<meta type="indexer"> <![CDATA[ ]]> <!-- Q --> </meta>',
        b'<meta type="indexer"> <?pi Q?> </meta>',
        b'<meta type="indexer"><!-- <![CDATA[ Q --> <?p <!-- Q ?></meta>',
        b'<meta type="indexer"><![CDATA[ ]]><![CDATA[\n]]></meta>',
        b"""<meta type="password" note=" type='indexer'">Q</meta>""",
        b"""<meta note=' type="indexer" ' type='password'>Q</meta>""",
        b'<meta note="a=b type=" type="x" other="indexer">Q</meta>',
        b'<meta type=" indexer">Q</meta>',
    ],
)
def test_metas_that_do_not_name_the_indexer_do_not_stop_the_tag(meta):
    out = nzb_indexer_meta.inject(_plain(b"<head>" + meta + b"</head>"), "NZBgeek")
    assert out == _plain(b"<head>" + meta + _TAGGED + b"</head>")


@pytest.mark.parametrize(
    "meta",
    [
        b'<meta type="INDEXER">Q</meta>',
        b'<meta a="1" type="indexer" b="2">Q</meta>',
        b'<meta type="indexer">&#81;</meta>',
        b'<meta type="indexer"><b>Q</b></meta>',
        b'<meta type="indexer"><![CDATA[<!-- Q -->]]></meta>',
        b'<meta type="indexer"><![CDATA[<?Q?>]]></meta>',
        b'<meta type="indexer"><![CDATA[&#32;]]></meta>',
        b'<meta type="indexer"><![CDATA[<!--]]></meta>',
        b'<meta type="indexer"><![CDATA[' + b"<!--" * 200000 + b"]]></meta>",
        b'<meta type="indexer"><![CDATA[' + b"<?" * 400000 + b"]]></meta>",
        b'<meta type="indexer"><![CDATA[' + b"<![CDATA[" * 100000 + b"]]></meta>",
        b"""<meta note=" type='password'" type = 'Indexer'>Q</meta>""",
        b'<meta type="&#105;ndexe&#x72;">Q</meta>',
    ],
)
def test_metas_that_name_the_indexer_are_kept(meta):
    import time

    body = _plain(b"<head>" + meta + b"</head>")
    started = time.monotonic()
    assert nzb_indexer_meta.inject(body, "NZBgeek") is body
    assert time.monotonic() - started < 5  # the long ones: one pass, not one each


@pytest.mark.parametrize(
    "doctype",
    [
        b'<!DOCTYPE nzb SYSTEM "a>b[c]><nzb><head>">',
        b"<!DOCTYPE nzb PUBLIC 'x' 'a><nzb><head></head><file>'>",
    ],
)
def test_quoted_text_in_the_doctype_is_not_taken_for_markup(doctype):
    out = nzb_indexer_meta.inject(doctype + _plain(b""), "NZBgeek")
    assert out == doctype + _plain(b"<head>" + _TAGGED + b"</head>")
    assert safe_fromstring(out).find("head/meta").text == "NZBgeek"


def test_head_closed_by_another_name_is_left_alone():
    body = b"<nzb><head><meta type='a'>b</meta></nzb>"
    assert nzb_indexer_meta.inject(body, "NZBgeek") is body


def _canonical(element):
    from xml.etree import ElementTree

    return ElementTree.tostring(element)


def test_every_shape_gains_exactly_one_tag_and_nothing_else_changes():
    """Each well-formed start: same document, plus the one meta (or no change)."""
    prologs = [
        b"",
        b"\xef\xbb\xbf",
        b'<?xml version="1.0" encoding="UTF-8"?>\n',
        b'<?xml version="1.0"?><!-- <nzb><head> --><?pi <head/> ?>\n',
        b'<?xml version="1.0"?>\n<!DOCTYPE nzb PUBLIC "-//x//DTD NZB 1.1//EN" "x.dtd">',
    ]
    roots = [
        b"<nzb>",
        b'<nzb xmlns="http://www.newzbin.com/DTD/2003/nzb">',
        b"<nzb\n  a='>' b=\"head> /head>\" >",
    ]
    heads = [
        (b"", True),
        (b"\n  ", True),
        (b"<!-- <head></head> -->", True),
        (b"<head/>", True),
        (b"<head />", True),
        (b"<head></head>", True),
        (b"<head\n a='/head> /> >'>\n</head>", True),
        (b'<head><meta type="password">p&amp;w</meta></head>', True),
        (b"<head><meta type='password'><![CDATA[</head><meta>]]></meta></head>", True),
        (b"<head><!-- <meta type='indexer'>Q</meta> --></head>", True),
        (b"<head><meta type='indexer'/><meta type='indexer'></meta></head>", True),
        (b"<head><x><meta type='indexer'>Q</meta></x></head>", True),
        (b"<x><head><meta type='indexer'>Q</meta></head></x>", True),
        (b"<x/><head></head>", True),
        (b"<head><meta type='indexer'>Q</meta></head>", False),
        (b"<head><meta type='x'>y</meta><meta type=\"indexer\">Q</meta></head>", False),
    ]
    checked = 0
    for prolog in prologs:
        for root_tag in roots:
            for head, tagged in heads:
                body = prolog + root_tag + head + _FILE * 2 + b"</nzb>"
                before = safe_fromstring(body)
                out = nzb_indexer_meta.inject(body, "A&B <x>")
                source = io.BytesIO(body)
                streamed = nzb_indexer_meta.read_start(source, "A&B <x>")
                assert streamed + source.read() == out
                if not tagged:
                    assert out is body
                    continue
                after = safe_fromstring(out)
                namespace = after.tag[: -len("nzb")]
                own = after.findall(namespace + "head")
                assert len(own) == 1
                added = own[0].findall(namespace + "meta")[-1]
                assert (added.get("type"), added.text) == ("indexer", "A&B <x>")
                own[0].remove(added)
                if not before.findall(namespace + "head"):
                    assert len(own[0]) == 0 and not (own[0].text or "").strip()
                    own[0].tail = None
                    lead_text = after.text
                    after.remove(own[0])
                    after.text = lead_text
                    before_text, before.text = before.text, None
                    after.text = None
                    assert not (before_text or "").strip()
                assert _canonical(after) == _canonical(before)
                checked += 1
    assert checked == len(prologs) * len(roots) * 14


@pytest.mark.parametrize(
    "subset",
    [
        b"<!DOCTYPE nzb [ <!-- ]> <nzb><head> --> ]>",
        b"<!DOCTYPE nzb [ <!ELEMENT nzb (head?, file*)> ]>",
        b'<!DOCTYPE nzb SYSTEM "x.dtd" [\n]>',
        b'<!DOCTYPE nzb [<!ATTLIST nzb a CDATA "x]> nzb>">]>',
    ],
)
def test_doctype_with_an_internal_subset_is_sent_unchanged(subset):
    body = subset + b"<nzb><head></head>" + _FILE + b"</nzb>"
    assert safe_fromstring(body).tag == "nzb"
    assert nzb_indexer_meta.inject(body, "NZBgeek") is body
    source = io.BytesIO(body)
    assert nzb_indexer_meta.read_start(source, "NZBgeek") + source.read() == body


def test_copy_label_never_holds_a_path_separator():
    row = {"title": "T", "indexer": "NZB/Finder\\VIP"}
    assert member_filename(row, 1) == "T [NZB-Finder-VIP copy 01].nzb"
    assert release_name(member_filename(row, 1)) == "T"
    # The name inside the NZB is the indexer's own.
    assert nzb_indexer_meta.supplier(row) == "NZB/Finder\\VIP"


_LATE_HEAD = b"<head><meta type='indexer'>Q</meta></head>"


@pytest.mark.parametrize(
    "padding",
    [0, 64 * 1024 - 20, 1024 * 1024 - 13, 1024 * 1024 - 10, 3 * 1024 * 1024 + 7],
)
def test_head_after_the_first_file_leaves_the_nzb_as_it_is(padding):
    # Not a valid NZB (the head comes first), but its own indexer name wins:
    # no second head is put in front of it, wherever the reads cut the text.
    body = b"<nzb><file/>" + b" " * padding + _LATE_HEAD + b"</nzb>"
    assert nzb_indexer_meta.inject(body, "NZBgeek") is body
    source = io.BytesIO(body)
    start = nzb_indexer_meta.read_start(source, "NZBgeek")
    assert start + source.read() == body


@pytest.mark.parametrize("padding", [0, 1024 * 1024 - 13, 2 * 1024 * 1024])
def test_header_after_the_first_file_is_not_a_head(padding):
    body = b"<nzb><file/>" + b" " * padding + b"<header/><heads/></nzb>"
    tagged = b"<nzb><head>" + _TAGGED + b"</head>" + body[5:]
    assert nzb_indexer_meta.inject(body, "NZBgeek") == tagged
    source = io.BytesIO(body)
    start = nzb_indexer_meta.read_start(source, "NZBgeek")
    assert start + source.read() == tagged
