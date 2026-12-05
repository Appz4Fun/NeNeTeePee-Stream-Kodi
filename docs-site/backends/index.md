# Backend services

!!! note "Availability"
    The unified **Playback backend** section and StreamNZB support ship in
    Beta 2.0.0-beta.3. Stable 1.2.3 doesn't include them. It configures
    nzbdav and WebDAV under **Connection** and supports nzbdav only.

Beta 2.0.0-beta.3 and later use the Kodi menu name **NeNeTeePee-Stream-Kodi**. Stable 1.2.3 still uses **NZB-DAV**. In Stable, choose that name wherever these instructions show **NeNeTeePee-Stream-Kodi**.

Choose a playback backend in **Settings > Add-ons > My add-ons > Video add-ons > NeNeTeePee-Stream-Kodi > Configure > Playback backend**.

Install and configure your server using its project documentation before you connect the add-on. These guides cover the add-on settings.

| Backend | Playback | Search configuration | Setup guide |
| --- | --- | --- | --- |
| nzbdav / InfiniDysk | Streams through WebDAV and the local proxy. | Configure indexers in the add-on. | [Connect nzbdav or InfiniDysk](nzbdav.md) |
| RustyGet | Downloads and processes the file before playback. Every copy of the release goes to the server in one request, and the server starts the healthiest. | Configure indexers in the add-on. | [Connect RustyGet or NZBGet](nzbget.md) |
| NZBGet | Downloads and processes the file before playback, using only the stock NZBGet API: one NZB per request. | Configure indexers in the add-on. | [Connect RustyGet or NZBGet](nzbget.md) |
| StreamNZB | Plays the HTTP stream supplied by the server. | Configure indexers on StreamNZB. | [Connect StreamNZB](streamnzb.md) |

All four backends use the release picker with parsed filenames, local filters, and sorting. Recovery behavior depends on the backend. See the individual guides for details.

Use an address that Kodi can reach. On the Kodi device, `localhost` refers to that device.

## Backend projects

Use each project's documentation to install and configure its service. The guides on this site cover connecting Kodi to an existing service.

| Project | Role |
| --- | --- |
| [nzbdav](https://github.com/nzbdav-dev/nzbdav) | SABnzbd-compatible NZB submission and WebDAV streaming |
| [InfiniDysk](https://www.infinidysk.com/) | An alternative service using the same Kodi nzbdav / InfiniDysk backend selection |
| [StreamNZB](https://github.com/Gaisberg/streamnzb) | Server-managed search, archive streaming, and recovery |
| [RustyGet](https://github.com/Appz4Fun/RustyGet) | Download and unpack before Kodi reads the completed file; takes every copy of a release in one request and picks the healthiest |
| [NZBGet](https://github.com/nzbgetcom/nzbget) | Download and unpack before Kodi reads the completed file |

The **RustyGet** choice was called **NZBGet** in earlier builds. A saved choice carries over as RustyGet with nothing to change. The **NZBGet** choice uses only the stock NZBGet JSON-RPC API, so it suits NZBGet, nzbget-ng and compatible servers. Selecting a backend in Kodi does not install or configure a server.

[TMDBHelper](https://github.com/jurialmunkey/plugin.video.themoviedb.helper) is required for the documented title-browsing workflow. Connect it with the [player installation guide](../getting-started/tmdbhelper.md).

The [original NZBGet repository](https://github.com/nzbget/nzbget) is archived. Use the maintained nzbgetcom project for current installation instructions and packages.
