# AGENTS.md

Orientation for agents (Claude, Copilot, Codex, and others) working in this repo. A short install/setup summary lives in [README.md](README.md); the full user and technical documentation lives in `docs-site/` and is published to GitHub Pages at <https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/>. Outstanding work lives in [TODO.md](TODO.md).

## Summary

- Runtime addon code must stay Python 3.8 compatible and pure Python.
- Preserve `setResolvedUrl` (resolvable plugin routes), `waitForAbort`, and HTTP Range behavior.
- Follow existing Kodi mock, settings, HTTP helper, and player install patterns.
- Run `just lint` and `just test` before commit or push.
- For releases, bump only `repo/plugin.video.nzbdav/addon.xml`; the Release workflow builds the zip and the external Appz4Fun Kodi repository republishes it. The Pages workflow publishes documentation, not add-on metadata.

## Agent contract

Follow these rules before making code, release, or deployment changes:

- Run `just lint` and `just test` before any `git commit` or `git push`.
- If `just lint` reports formatting issues, run `just lint-fix`, then re-run `just lint`.
- Keep runtime addon code Python 3.8 compatible. No walrus operators, `match`, or `str.removeprefix`.
- Do not add compiled dependencies or C extensions. CoreELEC/ARM64 installs must stay pure Python.
- Do not edit vendored PTT under `repo/plugin.video.nzbdav/resources/lib/ptt/` unless fixing compatibility.
- Do not duplicate shared HTTP or notification helpers; use `http_util.py`.
- Only bump `repo/plugin.video.nzbdav/addon.xml` for add-on releases. This repo no longer contains a Kodi repository add-on.
- Do not hand-edit the generated docs site under `site/`. The documentation source lives in `docs-site/` and is published to GitHub Pages by the Docs workflow.
- Do not commit real API keys, WebDAV credentials, Kodi logs, copied crash logs, or local device artifacts.

## Critical invariants

These must stay true or Kodi playback, shutdown, or updates can break:

- Every resolvable plugin route (`/play`, `/direct_play`, and `resolver.resolve(handle, ...)`) must call `xbmcplugin.setResolvedUrl(...)` on every path: success with `True`, failure or cancellation with `False`.
- Handle-less playback paths have no plugin handle. They are the TMDBHelper `RunScript(addon.py,tmdb_play,...)` player, `/resolve`, `/resolve-v2`, `/search` (after `endOfDirectory`), and `resolve_and_play`.
- Handle-less paths start playback with `xbmc.Player().play(...)` instead of `setResolvedUrl`.
- On failure, handle-less paths notify the user.
- Handle-less failure cleanup closes open progress dialogs.
- Handle-less failure cleanup also stops background fallback workers.
- If a change deliberately revises that failure handling, update the tests to match.
- The RustyGet and NZBGet backends support both kinds of entry path.
- Kodi polling loops must use `xbmc.Monitor.waitForAbort()` instead of `time.sleep()` so Kodi can shut down cleanly.
- Settings must be defined in `resources/settings.xml`.
- Code that can run on a background thread reads settings through a `settings_getter`, or through `router._get_script_setting` when it has none. Concurrent `xbmcaddon.Addon().getSetting(...)` calls can crash Kodi, so use that API only on Kodi's own add-on thread.
- The stream proxy must preserve HTTP Range behavior; seeking depends on it.
- MP4 rewrite and ffmpeg remux paths must keep ffmpeg optional and degrade gracefully when it is missing.
- Non-MP4 pass-through is the default unless settings explicitly choose a force-remux path.
- Test imports depend on `tests/conftest.py` pre-mocking `xbmc*` modules before `resources.lib.*` imports.

## Code Review Rules

### Security

[SECURITY.md](SECURITY.md#security-invariants) has the full rules. Flag changes that break either of these:

- Parse XML only through `safe_fromstring` in `xml_safety.py`, to block XXE and Billion Laughs attacks.
- Fail closed when a secret is missing: return `False` first, then compare. `if expected and not compare_digest(...)` authorizes requests when the secret is empty.

## Fast commands

```bash
just test          # Run all tests
just lint          # ruff + black + pylint + vermin
just lint-fix      # Auto-fix lint/format issues, then re-run just lint
just ci            # Same checks as GitHub CI: lint + test + Python 3.8 compileall gate
just release       # Build plugin.video.nzbdav-<version>.zip
just ship          # test + release
just deploy-addon  # Push the addon tree to the CoreELEC box and restart Kodi
just version       # Print the current addon version from addon.xml
just changelog     # Show the Kodi-visible addon changelog
just docs          # Build the MkDocs docs site into ./site (strict)
just docs-serve    # Serve the docs site locally with live reload
just extreme-tests # Run the extreme end-to-end fault-recovery test
just clean         # Remove __pycache__, .pytest_cache, zip
just dist-clean    # clean + remove the generated docs site
```

## PR review helper scripts

For agent PR review workflows:

- `python3 scripts/pr_agent_context.py --json` -- preferred unified agent context packet.
- `python3 scripts/pr_review_context.py --json` -- local branch, PR, check, and file context.
- `python3 scripts/fetch_comments.py --json` -- unresolved GitHub review threads and PR comments.

Use `fetch_comments.py` directly when a skill or workflow expects that helper by name.
Use `pr_agent_context.py` when starting a PR review or addressing comments from scratch.

## Repository map

- `repo/plugin.video.nzbdav/` -- Kodi addon installed via zip
- `repo/plugin.video.nzbdav/resources/lib/` -- addon runtime Python modules
- `repo/plugin.video.nzbdav/resources/lib/ptt/` -- vendored PTT library
- `repo/plugin.video.nzbdav/resources/settings.xml` -- Kodi settings schema
- `docs-site/` -- MkDocs (Material) documentation source published to GitHub Pages
- `mkdocs.yml` / `requirements-docs.txt` -- docs site config and build toolchain
- `docs/` -- contributor deep-dives (proxy internals, Dolby Vision (DV) and HTTP Live Streaming (HLS) notes) and images
- `scripts/` -- addon zip build and PR-review helper scripts
- `tests/` -- pytest suite with Kodi module mocks in `conftest.py`
- `.github/workflows/` -- CI, release, and docs (Pages) workflows

## Where to start

- Entry routing: `repo/plugin.video.nzbdav/addon.py` -> `resources/lib/router.py` (plugin:// routes, table in `router_dispatch.py`) or `resources/lib/script_player.py` -> `router._handle_script_play` (TMDBHelper `tmdb_play`)
- NZBHydra2 search: `repo/plugin.video.nzbdav/resources/lib/hydra.py`
- Prowlarr search: `repo/plugin.video.nzbdav/resources/lib/prowlarr.py`
- Direct Newznab indexers: `repo/plugin.video.nzbdav/resources/lib/direct_indexers.py`
- Filtering and result ranking: `repo/plugin.video.nzbdav/resources/lib/filter.py`
- Submit, poll, and resolve (nzbdav/InfiniDysk): `repo/plugin.video.nzbdav/resources/lib/resolver.py` and its `resolver_*.py` helpers
- RustyGet and NZBGet backends (one code path; `playback_backend.py` tells them apart): `repo/plugin.video.nzbdav/resources/lib/nzbget_resolver.py` and `nzbget_api.py`
- WebDAV checks: `repo/plugin.video.nzbdav/resources/lib/webdav.py`
- Local playback proxy: `repo/plugin.video.nzbdav/resources/lib/stream_proxy.py`
- TMDBHelper player install: `repo/plugin.video.nzbdav/resources/lib/player_installer.py`
- Kodi test mocks: `tests/conftest.py`

## Architecture snapshot

An NZB (Usenet download manifest) file lists the posts that make up a release.

The add-on, `plugin.video.nzbdav`, is a player and resolver for Kodi 21. It:

- searches NZBHydra2, Prowlarr, or direct Newznab indexers for NZB files;
- submits the chosen NZB to a backend;
- plays the file once it's ready;
- registers as a TMDBHelper player.

External services:

- **NZBHydra2 / Prowlarr / direct Newznab indexers**: NZB search
- **nzbdav or InfiniDysk** (default streaming backend): SABnzbd-compatible API for NZB submission plus WebDAV streaming
- **RustyGet** or **NZBGet** (optional download-first backends): JSON-RPC (remote procedure call) API; the finished file is played from an SMB (Windows/Samba file sharing) share or a local/mounted folder. RustyGet gets every copy of a release in one `appendfleet` call. The NZBGet choice must use only upstream NZBGet methods (`append`, one NZB per call) and sends the NZB as downloaded
- **This addon**: TMDBHelper -> search -> filter -> submit -> poll -> proxy -> Kodi playback

Flow (TMDBHelper player, the default path):

```text
TMDBHelper RunScript(addon.py,tmdb_play,...)
-> script_player.run_tmdb_play -> router._handle_script_play
-> hydra.py / prowlarr.py / direct_indexers.py
-> filter.py with PTT parsing
-> user selects result (results_dialog.py)
-> streaming backend (nzbdav/InfiniDysk):
     resolver.py submits and polls
     -> webdav.py checks availability
     -> stream_proxy.py serves or remuxes the stream
   RustyGet or NZBGet backend:
     nzbget_resolver.py submits over JSON-RPC and waits for SUCCESS
     -> the finished file is played straight from the SMB or local completed folder (no WebDAV, no proxy)
-> xbmc.Player().play(...) starts playback   (no plugin handle on this path)
```

The resolvable `plugin://` `/play` route runs the same pipeline. It finishes with `xbmcplugin.setResolvedUrl(...)` instead.

`/direct_play` is a separate diagnostic entry path. It validates a `primary_url` (plus optional fallback URLs) and hands Kodi the proxy URL. It shares only the `setResolvedUrl` completion with `/play`.

The background service (`service.py`) runs `StreamProxy`. MP4 sources may be rewritten or remuxed to avoid Kodi/CoreELEC cache and moov-atom issues. MKV and other formats are proxied directly with Range request support unless the user enables force-remux settings.

## Key patterns

- Module-level Kodi imports are normal. Tests work because `tests/conftest.py` installs MagicMocks into `sys.modules["xbmc"]`, `sys.modules["xbmcgui"]`, etc. before addon modules import them.
- Individual tests usually patch module-bound Kodi imports, for example `@patch("resources.lib.<mod>.xbmc")`.
- Lazy Kodi imports inside functions are exceptions, usually for Kodi-runtime-only paths or slow imports.
- `http_util.py` owns shared `http_get()` and `notify()` helpers.
- PTT is vendored with `regex` replaced by `re` and `arrow` replaced by `datetime`.
- Some PTT regular expression patterns can trigger `FutureWarning` on newer Python. Escape `[` inside character classes when fixing them.
- Test and lint tooling runs on Python 3.14 via uv, with exact pins in `requirements-dev.txt` (pytest, pytest-cov, pylint, ruff, black, vermin). Addon runtime code still targets Python 3.8; see [Agent contract](#agent-contract).

## When in doubt

- Prefer existing local patterns over new abstractions.
- Add focused tests near the behavior being changed.
- Preserve Kodi shutdown behavior, playback failure paths, and proxy seeking.
- Read `TODO.md` before changing stream proxy, fallback, or release architecture.

## Visuals in PRs and docs

The maintainer reads visually, so a good picture is part of the change. For any user-visible change (a dialog, the picker, a setting, a flow):

- Show it. Attach a screenshot, or better an animated GIF of the flow, to the PR, and add it to the matching `docs-site/` page (which GitHub Pages publishes). Put images in `docs-site/images/`; keep a GIF short (about 10-20 s) and under about 2 MB. Look at every image before you attach it.
- Draw flows and decisions as Mermaid charts in the docs and PR bodies; the docs site renders `mermaid` code fences. Prefer `flowchart TD` so the chart stays readable on a narrow page. Other charts and graphs are welcome wherever they explain something faster than prose.
- Follow the design system: the docs site, README and Mermaid `classDef`s use Oxide with this add-on's bismuth accent (see [Design system (Oxide)](#design-system-oxide)). Pictures of the add-on itself use its own skin palette (panels `#151520` / `#1E1E2E`, accent blue `#4A9EFF`, green `#34D399`, amber `#FBBF24`, red `#F87171`) until the skin moves to Oxide.
- Capture in a throwaway test Kodi, such as a VM with fake backends. Never show copyrighted content playing; use a public-domain film such as *Metropolis* (1927) or a test pattern.
- Never show anything sensitive: no absolute paths from a development machine, usernames, hostnames, IP addresses, API keys, or the names of private indexers or servers. Use generic names (for example a user named "Viewer"), the CoreELEC layout (`/storage/.kodi/...`), and public indexer names, or black the detail out of the image.

## Change recipes

### Adding settings

1. Add the setting to `repo/plugin.video.nzbdav/resources/settings.xml`.
2. Read it via `xbmcaddon.Addon().getSetting("setting_id")` on Kodi's add-on thread, or via `router._get_script_setting("setting_id")` on any path a background thread can reach.
3. Add tests that mock the setting value.
4. Run `just test` and `just lint`.

### Player installation

`player_installer.py` installs the `nzbdav.json` TMDBHelper player file. Two routes exist:

- `install_player` targets the `players/` directory of TMDBHelper and of each installed fork in `TMDBHELPER_FORKS` (a skin's own TMDBHelper), turns on `only_resolve_strm` there, and sets the helper's default player where it is empty.
- `install_player_other` calls `discover_other_player_targets()`, which scans `special://profile/addon_data/*/players/` at runtime and offers any existing player folder in a select dialog. There is no static `PLAYER_TARGETS` map and no per-target boolean setting.

`upgrade_installed_tmdbhelper_player` runs at service start and on every add-on invocation. It must stay silent and must not build an `xbmcaddon.Addon`. It upgrades an installed player in each helper and copies the stock player to an installed helper that has none when another installed helper has it.

When changing player behavior, keep the profile-containment guard (writes stay under `addon_data`) and the schema-version preserve/backup logic, unless a change deliberately revises them. In that case, update the tests to match.

### Playback / resolver changes

- On resolvable plugin routes, preserve `setResolvedUrl` on every success, cancellation, timeout, and failure path. On handle-less paths (TMDBHelper `tmdb_play`, `/resolve`, `/resolve-v2`, and `/search`), keep the user notification and cleanup on every failure path.
- Use `xbmc.Monitor.waitForAbort()` for polling loops.
- Check fallback behavior when changing submit, poll, WebDAV discovery, or proxy handoff logic.
- Keep settings reads safe for Kodi's threading constraints; avoid unsafe service-thread Kodi setting reads.
- Add focused tests around success, failure, cancellation, and timeout paths.

### Stream proxy changes

- Preserve HTTP Range support and status handling.
- Preserve pass-through as the default for MKV and other non-MP4 containers.
- Keep ffmpeg optional. If ffmpeg is absent or fails to start, playback should fall back gracefully where possible.
- Be careful with MP4 faststart/moov rewrite behavior, large-file offsets, subtitle conversion, and seeking.
- When touching fallback streams, preserve strict validation before switching sources.

### Search / filter changes

- Keep NZBHydra2, Prowlarr, and direct-indexer behavior aligned where practical.
- Preserve PTT parsing compatibility and avoid adding non-stdlib dependencies.
- Add tests for ranking, filtering, and edge-case titles.

## Live CoreELEC / Kodi debugging

Agents may SSH to `root@coreelec.local` and restart Kodi when Kodi is crashed, hung, wedged in a core dump, or a deployment/debugging change needs a fresh Kodi process. Preserve useful log/crash evidence first when practical, then restart without waiting for separate approval.

Useful commands:

```bash
ssh root@coreelec.local 'tail -200 /storage/.kodi/temp/kodi.log'
ssh root@coreelec.local 'ls -lh /storage/.kodi/temp/kodi_crashlog* 2>/dev/null || true'
scp root@coreelec.local:/storage/.kodi/temp/kodi.log ./kodi.log
ssh root@coreelec.local 'systemctl restart kodi'
```

Prefer evidence first, restart second. If Kodi is actively wedged and logs are already captured or inaccessible, restart directly.

## CI/CD

- CI runs on every push to `main` and PRs: `just lint` (ruff + black + pylint + vermin) and `just test` on Python 3.14, plus a `compat-3-8` job that `compileall`s the addon on Python 3.8.
- Release workflow triggers on `v*` tags: runs tests, verifies `addon.xml` version matches the tag, builds the zip, creates a GitHub Release, and pings the external Appz4Fun Kodi repository to rebuild.
- Add-on distribution lives in the external multi-channel Kodi repository at `https://github.com/Appz4Fun/Appz4Fun-Kodi-Repo` (served from its own Pages site). This repo no longer self-hosts a Kodi repository.
- The Docs workflow (`pages.yml`) builds the MkDocs site from `docs-site/` and deploys it to GitHub Pages at `https://appz4fun.github.io/NeNeTeePee-Stream-Kodi/`.

## Release checklist

Before cutting a new versioned release:

1. Update `README.md` with user-visible changes.
2. Update repo-level `CHANGELOG.md` with full version notes.
3. Update `repo/plugin.video.nzbdav/changelog.txt` with only a short Kodi-visible summary under 80 characters.
4. Bump the addon version in `repo/plugin.video.nzbdav/addon.xml` and its `<news>` line.
5. Run `just lint` and `just test`, and check `python3 scripts/release_notes.py X.Y.Z` prints the new section.
6. Commit and push to `main`.
7. Confirm the Kodi repository's build workflow is active: `gh workflow list --repo Appz4Fun/Appz4Fun-Kodi-Repo`. GitHub turns it off after 60 days without activity, and a turned-off workflow silently ignores the release dispatch. Re-enable it with `gh workflow enable sync.yml --repo Appz4Fun/Appz4Fun-Kodi-Repo`.
8. Tag with the new semver and push the tag: `git tag vX.Y.Z && git push origin main vX.Y.Z`.
9. After the Release run, confirm a `repository_dispatch` run in `Appz4Fun/Appz4Fun-Kodi-Repo` succeeded and that `https://appz4fun.github.io/Appz4Fun-Kodi-Repo/beta/addons.xml` (or `stable/` for a final release) lists the new version.

The Release workflow builds the zip and creates the GitHub Release. The release
body is the version's `CHANGELOG.md` section, extracted by `scripts/release_notes.py`;
a tag whose section is missing or empty fails before any release exists. The external
Appz4Fun Kodi repository then rebuilds and republishes NeNeTeePee-Stream-Kodi to its users.
Tags containing a hyphen (for example `v2.0.0-beta.3`) are marked pre-release and
go to the Beta channel only.

Version ordering caveat: Kodi's `CAddonVersion` splits a version at the first
`-` and ranks any suffix higher than none, so Kodi considers `2.0.0-beta.2` newer than
`2.0.0`. Kodi doesn't auto-update Beta-channel users from a `X.Y.Z-beta.N` build
to a final `X.Y.Z`; they only auto-update to a higher base version (for example
`X.Y.Z+1`). Git tags cannot contain `~`, so Kodi's `X.Y.Z~beta` pre-release form
is not usable with the tag == `addon.xml` version check.

<!-- oxide:start -->
## Design system (Oxide)

This project is part of [Appz4Fun](https://github.com/Appz4Fun) and follows its shared design system,
**[Oxide](https://appz4fun.github.io/design-system.html)**. Every docs site, README, web UI, picture and diagram here uses it.
This section is generated by `tools/agents_section.py` in
[Appz4Fun/appz4fun.github.io](https://github.com/Appz4Fun/appz4fun.github.io), so change it there, not here.

- **Identity:** product id `neneteepee`, metal **Bismuth**. The accent is `#7438a8` in the light theme
  and `#cfa6f2` in the dark theme. Use it only for links, the primary action and this product's mark.
- **Base palette:** paper `#f7f4ef` / `#12100e`, surface `#ffffff` / `#1b1714`, ink `#1c1916` / `#f1eae2`,
  muted `#5c534b` / `#b3a79b`, lines `#e4dcd2` / `#352e28` (light / dark).
- **State colors mean the same in every product:** patina `#1d6f60` / `#6cc9b4` healthy or done, steel
  `#3d5a73` / `#9ab8d1` note or reference, amber `#8a5a00` / `#e3b45a` needs attention, ember `#b02a1f` /
  `#f2867a` failure or danger. Don't use the product accent for state, and don't add other accent colors.
- **Contrast:** every text color must pass WCAG AA (4.5:1) on its background in both light and dark themes.
- **Web pages and docs sites:** link `https://appz4fun.github.io/oxide/oxide.css` and set `data-product="neneteepee"` on `<html>`.
  Use `var(--accent)`, `var(--accent-soft)` and the semantic tokens instead of hard-coded hex values. On MkDocs
  Material or VitePress, set the theme's primary/brand color to the accent pair above instead of a stock palette.
- **Type and shape:** the system font stack for text and `ui-monospace` for labels, eyebrows, tags and code.
  Radius 10 px for panels and 6 px for controls, 1 px borders, and shadows only on hover or floating panels.
- **Mark:** the hexagon glyph at `https://appz4fun.github.io/assets/glyphs/neneteepee.svg` (`neneteepee-dark.svg` on dark backgrounds).
  Use it as the favicon and masthead logo. Don't redraw it or invent a new logo.
- **README:** the product card is `https://appz4fun.github.io/assets/cards/neneteepee-light.svg` and `-dark.svg` (large (flagship)). Embed it with
  `<picture>` and `width="100%"` as shown in the design-system docs. Color shields with the light accent,
  for example `https://img.shields.io/badge/docs-site-7438a8`.
- **Diagrams:** Mermaid `classDef`s and charts use the accent for the main path, the state colors for outcomes
  and muted ink for everything else.
- **Writing:** plain and functional, using GitHub alert syntax (`> [!NOTE]`, `> [!WARNING]`) for callouts.
- **Changing the name, tagline, metal or card:** edit `oxide/products.json` in Appz4Fun/appz4fun.github.io and
  run `python3 tools/build.py`. It regenerates the cards, CSS and org READMEs, and fails on AA contrast.
<!-- oxide:end -->
