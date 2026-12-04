# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 nzbdav contributors
# pylint: disable=cyclic-import

"""RunScript-player (``_handle_script_play``) helpers split out of ``router``.

``_handle_script_play`` stays in ``router`` (the suite imports/patches it from
there) and drives the helpers here. Every router-resident or router-patched
name (``_search_all_providers``, ``_get_script_setting``, ``_tag_available``,
``_script_completed_job_for_selection``, ``_string``, the loading-dialog
helpers, …) is reached at call time through ``import resources.lib.router as
_router`` so the suite's ``@patch("resources.lib.router.<name>")`` decorators
keep resolving and no top-level import cycle is introduced.
"""

import xbmc

from resources.lib import search_progress


def _script_play_recover_episode_info(params, title, season, episode):
    """Backfill (title, season, episode) for a RunScript episode play.

    Recovers the missing season/episode from the focused Kodi ListItem, but
    trusts them only when that item is the same show being searched (focus may
    have moved by the time the player fires). On a same-show match, the
    recovered numbers are also threaded back into ``params`` so the downstream
    ``resolver_params = dict(params)`` carries them into
    ``_clear_kodi_playback_state``—otherwise the actual SxxExx TMDBHelper
    bookmark that triggered the widget play is left behind and the next replay
    can still hit the stale plugin-URL resume failure.
    """
    import resources.lib.router as _router

    li_show, li_season, li_episode = _router._episode_info_from_listitem(title)
    xbmc.log(
        (
            "NeNeTeePee-Stream-Kodi: Episode args missing "
            "season/episode; ListItem fallback show={!r} "
            "season={!r} episode={!r} (search title {!r})"
        ).format(li_show, li_season, li_episode, title),
        xbmc.LOGINFO,
    )
    same_show = bool(li_show) and (
        not title or li_show.strip().lower() == title.strip().lower()
    )
    if not same_show:
        return title, season, episode
    if not title:
        title = li_show
    season = season or li_season
    episode = episode or li_episode
    _write_back_episode_params(params, season, episode)
    return title, season, episode


def _remember_last_episode_pick(params):
    """Record the season/episode about to be resolved as "last picked".

    Feeds ``router_lastepisode.recall_next_episode``'s next-episode guess for
    a future blank-season/episode RunScript play of the same show. No-op for
    movies or when season/episode weren't resolved (nothing numeric to
    remember).
    """
    from resources.lib.router_lastepisode import remember_last_episode

    remember_last_episode(params, params.get("season"), params.get("episode"))


def _write_back_episode_params(params, season, episode):
    """Thread recovered season/episode back into ``params`` (skip blanks)."""
    if season:
        params["season"] = season
    if episode:
        params["episode"] = episode


# Player tokens that describe the episode TMDBHelper asked for. Once a play is
# retargeted at another episode they would label it with the wrong title and
# episode TMDB id (playback_context.metadata_from_params), and its air date
# would pick another night of a daily show, so they are dropped.
_EPISODE_SPECIFIC_PARAMS = (
    "episode_tmdb_id",
    "episode_title",
    "ep_season",
    "ep_episode",
    "premiered",
)


def _retarget_episode_params(params, season, episode):
    """Point ``params`` at another episode and drop the old episode's metadata."""
    for key in _EPISODE_SPECIFIC_PARAMS:
        params.pop(key, None)
    _write_back_episode_params(params, season, episode)


def _notify_next_episode(season, episode):
    """Show which episode a remembered-pick retarget is about to search."""
    from resources.lib.http_util import notify
    from resources.lib.i18n import addon_name, fmt

    notify(addon_name(), fmt(30372, int(season), int(episode)), 4000)


def _stale_premiere_guard_enabled():
    """Whether the season-premiere misfire guard is switched on (default on)."""
    import resources.lib.router as _router

    setting = _router._get_script_setting("next_episode_premiere_guard", "true")
    return str(setting).strip().lower() != "false"


def _script_play_guard_stale_premiere(params, title, season, episode):
    """Retarget a stale season-premiere play at the real next episode.

    Unlike the blank-season/episode recovery above, the numbers here arrive
    explicitly populated -- they are simply the wrong ones, chosen upstream by
    whatever auto-fired the play when the previous episode ended.
    ``recall_stale_premiere`` decides whether this play matches that signature;
    everything else passes through untouched.
    """
    if not _stale_premiere_guard_enabled():
        return title, season, episode

    from resources.lib.router_lastepisode import recall_stale_premiere

    guard_season, guard_episode = recall_stale_premiere(params, season, episode)
    if not (guard_season and guard_episode):
        return title, season, episode

    xbmc.log(
        "NeNeTeePee-Stream-Kodi: Season-premiere misfire for {!r}; "
        "targeting S{:02d}E{:02d} instead of S{:02d}E{:02d}".format(
            title,
            int(guard_season),
            int(guard_episode),
            int(season),
            int(episode),
        ),
        xbmc.LOGINFO,
    )
    # Tell the user we overrode what they clicked -- backing out and playing
    # the premiere again goes through, since the guard is one-shot.
    _notify_next_episode(guard_season, guard_episode)
    _retarget_episode_params(params, guard_season, guard_episode)
    return title, guard_season, guard_episode


def _script_play_resolve_episode_args(
    params, search_type, title, season, episode, imdb
):
    """Backfill (title, season, episode) for a RunScript episode play.

    First looks the show up from IMDB when only an IMDB id is present, then
    recovers a missing season/episode from the focused Kodi ListItem (trusted
    only when the focused item is the same show). Mirrors the prior inline
    behaviour exactly; no-op for non-episode searches.
    """
    import resources.lib.router as _router

    title, season, episode = _router._lookup_search_episode_args(
        params, search_type, title, season, episode, imdb
    )

    # TMDBHelper Next-Up / widget / home-screen plays often invoke the player
    # with only the series ids and empty season/episode, so an episode search
    # broadens to the whole show. When both are blank -- the actual Next-Up
    # signature -- prefer "one past whatever was last picked for this show"
    # over the focused-ListItem guess below: after an episode ends, Kodi's UI
    # focus can reset to the top of the season folder, which the ListItem
    # probe would misread as "episode 1" instead of "the next episode".
    if search_type == "episode" and not season and not episode:
        from resources.lib.router_lastepisode import recall_next_episode

        recalled_season, recalled_episode = recall_next_episode(params)
        if recalled_season and recalled_episode:
            season, episode = recalled_season, recalled_episode
            xbmc.log(
                "NeNeTeePee-Stream-Kodi: Next-Up play for {!r} without "
                "season/episode; targeting S{:02d}E{:02d} from the last "
                "pick".format(title, int(season), int(episode)),
                xbmc.LOGINFO,
            )
            _notify_next_episode(season, episode)
            _retarget_episode_params(params, season, episode)
            if not title:
                title, season, episode = _script_play_recover_episode_info(
                    params, title, season, episode
                )
            return title, season, episode

    # The other broken shape: season/episode arrive fully populated but point
    # at the season premiere, auto-fired right after a later episode of that
    # same season finished. Nothing in the params looks wrong -- only the pick
    # we remember for this show gives it away.
    if search_type == "episode" and season and episode:
        return _script_play_guard_stale_premiere(params, title, season, episode)

    # Recover the numbers from the focused ListItem, but trust them only when
    # that item is the same show we're about to search (the focus may have
    # moved by the time the player fires).
    if search_type == "episode" and not (season and episode):
        title, season, episode = _script_play_recover_episode_info(
            params, title, season, episode
        )
    return title, season, episode


def _script_play_log_route(params, search_type, title, imdb):
    """Emit the RunScript route entry log + stage line (verbatim split)."""
    import resources.lib.router as _router

    xbmc.log(
        "NeNeTeePee-Stream-Kodi: Script play route: type={!r} title={!r} imdb={!r} "
        "tmdb_id={!r}".format(search_type, title, imdb, params.get("tmdb_id", "")),
        xbmc.LOGINFO,
    )
    _router._script_play_stage(
        "route type={!r} title={!r} imdb={!r} tmdb_id={!r}".format(
            search_type, title, imdb, params.get("tmdb_id", "")
        )
    )


def _script_play_picker_and_resolve(
    params, filtered, all_rows, title, year, total_count, completed_jobs
):
    """Open the RunScript picker and resolve the selection (no-op on cancel)."""
    import resources.lib.router as _router
    from resources.lib.cache import current_dropper
    from resources.lib.results_dialog import show_results_dialog

    _router._script_play_stage("picker open")
    selected = show_results_dialog(
        filtered,
        title=title,
        year=year,
        total_count=total_count,
        all_results=all_rows,
        drop_cache=current_dropper(),
    )
    if not selected:
        _router._script_play_stage("picker cancelled")
        return
    _router._script_play_stage("picker selected")
    _script_play_resolve_selected(params, selected, filtered, completed_jobs)


def _script_play_search_results(
    search_type, title, search_kwargs, notify, allow_local_pack=False
):
    """Run the RunScript provider search, returning results or ``None`` to stop.

    Shows the provider-error dialog (or the no-results notify) and returns
    ``None`` so the caller stops, exactly as the prior inline block did.
    """
    import resources.lib.router as _router
    from resources.lib.cache import (
        cached_age_seconds,
        get_cached,
        keep_parsed,
        set_cached,
    )
    from resources.lib.filter import attach_metadata
    from resources.lib.search_planner import SearchQuery

    getter = _router._get_script_setting
    cache_kwargs = dict(search_kwargs, providers=_router._provider_cache_tag(getter))
    results = get_cached(search_type, title, settings_getter=getter, **cache_kwargs)
    if results is not None:
        _router._script_play_stage(
            "loaded {} results from cache for '{}'".format(len(results), title)
        )
        search_progress.search_cached(
            len(results), cached_age_seconds(search_type, title, **cache_kwargs)
        )
        # An entry stored without its rows' parsed details gets them now.
        keep_parsed(search_type, title, results, settings_getter=getter, **cache_kwargs)
        search_error = None
    else:
        _router._script_play_stage("provider search start for '{}'".format(title))
        query = SearchQuery(search_type=search_type, title=title, **search_kwargs)
        outcome = {}
        results, search_error = _router._search_all_providers(
            query, settings_getter=getter, outcome=outcome
        )
        _router._script_play_stage(
            "provider search done count={}".format(len(results or []))
        )
        # A provider that failed while others answered would be missing from
        # the cached rows for the whole window: cache complete searches only.
        if results and not search_error and outcome.get("complete", True):
            # Parsed here so the entry holds each name's details: the next
            # open of this search skips the parsing.
            attach_metadata(results)
            set_cached(
                search_type, title, results, settings_getter=getter, **cache_kwargs
            )
    search_progress.search_finished(results, search_error)
    if _script_play_cancelled():
        # The viewer already left: no error dialog or "no results" toast.
        return None
    if search_error:
        xbmc.log(
            ("NeNeTeePee-Stream-Kodi: Search stage: provider error - {}").format(
                search_error
            ),
            xbmc.LOGWARNING,
        )
        if not allow_local_pack:
            # The error dialog needs the screen: the progress window goes first.
            session = search_progress.active()
            search_progress.dismiss()
            if _router._cancelled_on_close(session):
                return None
            _router._show_error_dialog(search_error)
            return None
        return []

    if not results:
        xbmc.log(
            ("NeNeTeePee-Stream-Kodi: Search stage: no results found for '{}'").format(
                title
            ),
            xbmc.LOGINFO,
        )
        if not allow_local_pack:
            notify(_router._addon_name(), _router._fmt(30087, title), 3000)
            return None
        return []
    return results


def _script_play_search_filter_tag(  # pylint: disable=too-many-arguments
    params,
    search_type,
    title,
    year,
    search_kwargs,
    notify,
    pack_result=None,
    progress=None,
):
    """Search, filter, optionally auto-play, and tag for the RunScript flow.

    Runs the whole search-progress phase. Returns ``None`` when the caller
    should stop (provider error, no results, the viewer cancelled, or an
    auto-selected release was already played), otherwise the
    ``(filtered, all_rows, total_count, completed_jobs)`` payload for the picker.
    ``progress`` is the caller's open progress session; without one this
    opens its own.
    """
    import resources.lib.router as _router

    # The indexer search + filtering below can take several seconds; with no
    # on-screen indicator the player looks frozen/crashed. The search progress
    # window says what is happening (see _open_search_progress). It is shown,
    # never run modally, and the modal DialogProgress is not used: that one
    # native-crashes Kodi mid-search on CoreELEC/Arctic Fuse. The finally
    # guarantees it is closed before the picker opens and on every early
    # return / exception below.
    loading = progress if progress is not None else _router._open_search_progress()
    try:
        if _script_play_cancelled():
            return None
        results = _script_play_search_results(
            search_type,
            title,
            search_kwargs,
            notify,
            allow_local_pack=pack_result is not None,
        )
        if results is None or _script_play_cancelled():
            return None
        results = _router._requested_episode_rows(
            results,
            search_type,
            search_kwargs.get("season"),
            search_kwargs.get("episode"),
            air_date=params.get("premiered", ""),
            title=title,
        )
        results = _router._requested_movie_rows(results, search_type, year, title)
        return _script_play_filter_autoselect_tag(
            loading,
            params,
            results,
            title,
            notify,
            pack_result=pack_result,
            requested_series=title if search_type == "episode" else None,
        )
    finally:
        _router._close_loading_dialog(loading)


def _script_play_filter_autoselect_tag(
    loading, params, results, title, notify, pack_result=None, requested_series=None
):
    """Filter, optionally auto-play, and tag for the RunScript flow.

    Returns ``None`` when the caller should stop (nothing to show at all, or an
    auto-selected release was already played), otherwise the
    ``(filtered, all_rows, total_count, completed_jobs)`` payload. Zero-survivor
    filtering no longer prompts: the picker opens in show-all mode instead.
    ``requested_series`` demotes wrong-show rows on episode searches. An
    episode search matches the phrase anywhere in the release name, so
    another show's identically titled episode otherwise outranks the
    requested series and auto-select plays the wrong show.
    """
    import resources.lib.router as _router
    from resources.lib.filter import (
        filter_results,
        learn_nfo_audio,
        prefer_series_rows,
    )

    total_count = len(results)
    search_progress.ranking(total_count)
    _router._script_play_stage(
        "filter start count={} for '{}'".format(len(results), title)
    )
    filtered, all_parsed = filter_results(
        results, settings_getter=_router._get_script_setting
    )
    learned = learn_nfo_audio(filtered, _router._get_script_setting)
    search_progress.sorting(total_count)
    if learned:
        # An NFO named audio a release's name leaves out: rank again with it.
        _router._script_play_stage("nfo audio learned, filtering again")
        filtered, all_parsed = filter_results(
            results, settings_getter=_router._get_script_setting
        )
    _router._script_play_stage(
        "filter done filtered={} parsed={}".format(
            len(filtered or []), len(all_parsed or [])
        )
    )

    filtered = _script_play_available_rows(
        filtered, all_parsed, title, notify, pack_result
    )
    if filtered is None:
        return None
    if requested_series:
        filtered = prefer_series_rows(filtered, requested_series)
    provider_row_count = len(filtered)
    filtered = _router._prepend_pack(filtered, pack_result)
    all_rows = _router._prepend_pack(all_parsed, pack_result)
    total_count += len(filtered) - provider_row_count
    if _script_play_cancelled():
        return None

    if (
        _router._get_script_setting("auto_select_best", "false").lower() == "true"
        and filtered
    ):
        search_progress.auto_selected()
        # resolve_and_play blocks on the download; drop the indicator first.
        _router._close_loading_dialog(loading)
        if not _router._cancelled_on_close(loading):
            _script_play_auto_select(params, filtered[0], filtered)
        return None

    # Tag the all-rows superset so DL tags / completed-reuse stay valid for
    # rows revealed by the picker's show-all toggle.
    search_progress.checking_downloads()
    completed_jobs = _script_play_completed_jobs(_router, all_rows)
    if _script_play_cancelled():
        return None
    search_progress.ready(len(filtered), total_count)
    return filtered, all_rows, total_count, completed_jobs


def _script_play_cancelled():
    """True when the viewer cancelled in the search progress window.

    A request already on the wire is not interrupted; the play stops at the
    next step instead, quietly, the way backing out of the picker does.
    """
    if not search_progress.cancelled():
        return False
    import resources.lib.router as _router

    _router._script_play_stage("search cancelled by the viewer")
    return True


def _script_play_available_rows(filtered, all_parsed, title, notify, pack_result):
    """Return the filtered provider rows, or ``None`` when nothing exists at all.

    Zero-survivor filtering no longer prompts: with parsed-but-filtered
    rows the picker opens in show-all mode instead. ``None`` (stop, with
    the "no results" notify) only when nothing parsed AND no local pack
    row exists.
    """
    if filtered or all_parsed or pack_result is not None:
        return filtered
    import resources.lib.router as _router

    notify(_router._addon_name(), _router._fmt(30087, title), 3000)
    return None


def _script_play_completed_jobs(router_module, filtered):
    """Tag ordinary provider rows while leaving a pack-only picker untouched."""
    providers = router_module._provider_rows(filtered)
    return _script_play_tag_available(providers) if providers else None


def _script_play_tag_available(filtered):
    """Tag already-downloaded results for the RunScript flow (fail-soft)."""
    import resources.lib.router as _router

    try:
        completed_jobs = _router._tag_available(
            filtered, settings_getter=_router._get_script_setting
        )
        _router._script_play_stage("tag available done")
        return completed_jobs
    except Exception as error:  # pylint: disable=broad-except
        from resources.lib.http_util import redact_text

        xbmc.log(
            (
                "NeNeTeePee-Stream-Kodi: Script completed-history tagging failed: {}"
            ).format(redact_text(str(error))),
            xbmc.LOGDEBUG,
        )
        _router._script_play_stage("tag available failed")
        return None


def _script_play_auto_select(params, best, filtered):
    """Build resolver params for the auto-selected best release and play it."""
    import resources.lib.router as _router
    from resources.lib.resolver import resolve_and_play

    target, provider_rows = _router._selection_target(best, filtered)
    resolver_params = dict(params)
    resolver_params["_fallback_candidates"] = []
    resolver_params["_fallback_candidate_loader"] = _router._selection_fallback_loader(
        target, provider_rows, settings_getter=_router._get_script_setting
    )
    completed_job = None
    if not best.get("_season_pack") and not _router._nzbget_mode_enabled(
        _router._get_script_setting
    ):
        # In NZBGet mode the nzbdav completed-history hint is dead weight
        # (resolve_and_play delegates to NZBGet before reading it)—skip the
        # lookup instead of stalling on a stale nzbdav config.
        completed_job = _router._script_completed_job_for_selection(target)
    if completed_job:
        resolver_params["_completed_job"] = completed_job
    else:
        resolver_params["_completed_job_lookup_done"] = True
    resolver_params["_settings_getter"] = _router._get_script_setting
    _router._attach_nzbget_dupe(
        resolver_params,
        target,
        provider_rows,
        _router._identity_from_params(params),
    )
    _router._ensure_nzbget_completed_hint(target, _router._get_script_setting)
    _router._attach_selected_result_metadata(resolver_params, target)
    if best.get("_season_pack"):
        resolver_params["_season_pack"] = best["_season_pack"]
    _remember_last_episode_pick(params)
    _router._script_play_stage("resolve start '{}'".format(target.get("title", "")))
    resolve_and_play(target["link"], target["title"], params=resolver_params)
    _router._script_play_stage("resolve returned")


def _script_play_resolve_selected(params, selected, filtered, completed_jobs):
    """Build resolver params for the picker selection and play it."""
    import resources.lib.router as _router
    from resources.lib.resolver import resolve_and_play

    target, provider_rows = _router._selection_target(selected, filtered)
    resolver_params = dict(params)
    resolver_params["_fallback_candidates"] = []
    resolver_params["_fallback_candidate_loader"] = _router._selection_fallback_loader(
        target, provider_rows, settings_getter=_router._get_script_setting
    )
    resolver_params["_settings_getter"] = _router._get_script_setting
    completed_job = target.get("_completed_job")
    if (
        not selected.get("_season_pack")
        and not completed_job
        and not _router._completed_lookup_was_done(completed_jobs)
    ):
        completed_job = _router._script_completed_job_for_selection(target)
    if completed_job:
        resolver_params["_completed_job"] = completed_job
    elif _router._completed_lookup_was_done(completed_jobs):
        resolver_params["_completed_job_lookup_done"] = True
    _router._attach_nzbget_dupe(
        resolver_params,
        target,
        provider_rows,
        _router._identity_from_params(params),
    )
    _router._attach_selected_result_metadata(resolver_params, target)
    if selected.get("_season_pack"):
        resolver_params["_season_pack"] = selected["_season_pack"]
    _remember_last_episode_pick(params)
    _router._script_play_stage("resolve start '{}'".format(target.get("title", "")))
    resolve_and_play(target["link"], target["title"], params=resolver_params)
    _router._script_play_stage("resolve returned")
