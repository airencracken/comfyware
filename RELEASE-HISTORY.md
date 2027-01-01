# Release history

Notes from past overlay releases. Each app's own release notes are the full
record.

## Share links that let people join

In Tidings 0.38.0 and Imvault 0.40.0, whoever makes a share link can let people
ask to join. Once an admin turns it on, members who can invite people can also
let the first few who use a link join straight away. That switch starts off.

Tidings also sends pages from Wander to others in the household, leads from
names in the news to small sites, and sets up web search under Admin. Both
databases are upgraded on first start, after a verified backup.

## Wander in Tidings

Tidings 0.37.0 adds Wander, which shows small personal sites one page at a time
and follows the links between them. Muted topics and interests match
abbreviations, and a muted topic can also hide stories that only seem to be
about it. The owner can let Tidings check the small sites and find more, which
is off by default. The database is upgraded on first start, after a verified
backup.

## Worth a look in Tidings

Tidings 0.36.0 replaces Interest matches with a short list that mixes stories
about each member's interests with some from sources they don't follow. A small
neural network that runs on the server helps choose them, and makes the program
about 8 MiB larger.

This release changes the database. From now on, Tidings makes a verified backup
of its database before such a change. The backup is on the same disk, so keep a
copy on another machine too.

## Photo search in Imvault

Imvault 0.39.0 finds photos by what they show, with small neural networks that
run on the server. The program grows from about 10 to 32 MiB to download. Photo
search starts on, and admins can turn it off. Imvault also lists lookalike and
blurry photos.

This release changes the database. From now on, Imvault makes a verified backup
of its database before such a change. The backup is on the same disk, so keep a
copy on another machine too.

## Discover in Tidings

Tidings 0.35.0 suggests sources from what each member reads as well as what
they follow. Link radar no longer suggests following places everyone links to,
such as YouTube and GitHub. The database is unchanged.

## Following names in Tidings

Tidings 0.34.0 lets members follow a person, organization, place or thing. It
stacks more reports of the same news together, and members can take a story
that does not belong out of a stack.

It upgrades the database to schema 36. Stop Tidings and back up its data
directory first; older versions cannot open it afterward.

## Topics and names in Tidings

Tidings 0.33.0 works out what stories are about when their publisher does not
say, and shows who is in the news. Two small neural networks that come with the
program do this on your server; they use no AI service. Members can correct
both. It also checks sources and front pages more often.

It upgrades the database to schema 35. Stop Tidings and back up its data
directory first; older versions cannot open it afterward.

## Front pages in Tidings

Tidings 0.32.0 adds a shelf with a few stories a day from Hacker News, Lobsters
and five other front pages, and suggests sites that keep reaching them. It
is off until the owner turns it on under Admin, since your server then contacts
those sites. It uses Comfylib 0.22.1.

It upgrades the database to schema 33. Stop Tidings and back up its data
directory first; older versions cannot open it afterward.

## Backup warnings

Imvault 0.38.1, Tidings 0.31.0, Witmoot 0.35.0, Songstead 0.28.0 and Folkweave
0.22.0 warn owners when automatic backups have stopped, with the reason and the
setting to change. They use Comfylib 0.22.0. No database changes from the
releases before them.

Imvault now refuses a photo collection over the backup limit before copying it.
Earlier releases copied up to the limit, 5 GiB by default, and threw the copy
away every 15 minutes.

It also fixes the full-screen photo viewer in 0.37.0, which could go back two
pages when closed.

## Sunday paper and connected apps

Overlook 0.11.0 connects to the other apps with one approval each, opens on
Today, searches every connected app, and lays out a Sunday paper of what the
household shared and a family book of the year. Imvault 0.37.0 shows photos
full screen, and Tidings 0.30.0 saves any web page. Those releases, Witmoot
0.34.0, Songstead 0.27.0 and Folkweave 0.21.0 use Comfylib 0.21.0. Upgrade
them together so that Overlook can search and print from all of them.

Every database except Folkweave's is upgraded on first start: Tidings to schema
32, Witmoot to 36, Songstead to 19, Imvault with migration 045, and Overlook's
settings. Back up the stopped data directories before upgrading; earlier
releases cannot open them afterward. Automatic backups refuse a copy over
5 GiB by default, so check that a large photo collection has a recent one.

## Phone headers and trying sources

Tidings 0.29.0, Imvault 0.36.0, Witmoot 0.33.0, Folkweave 0.20.0 and
Songstead 0.26.0 fold their headers into two short rows on phones, using
Comfylib 0.20.0. Tidings can also try a source for two weeks, show who a
site reads, and leaves publishers' share buttons out of stories; shared
stories read like articles and preview in chat apps. Folkweave opens on
people's posts, with the form folded into one line. Songstead puts a
friend's note right under the song.

Tidings moves to schema 30: back up the stopped data directory before
upgrading; 0.28.0 cannot open the upgraded database. The other apps' schemas
are unchanged.

## Discover and whole stories

Tidings 0.28.0 ranks new sources on Discover by what each member reads,
with profiles each server keeps current by checking about one directory
feed a minute (the owner can turn this off under Admin). Feeds are checked
by how often they post, full stories split around ads arrive whole, embeds
and unshown pictures become links, feed parsing is more careful about
titles, keys, dates and encodings, JSON Feed is supported, and lookalike
headlines are no longer stacked. Schema 29: back up the stopped data
directory before upgrading; 0.27.0 cannot open the upgraded database.

## Whole stories and fetching

Tidings 0.27.0 says when a fetched story is only the opening a publisher
sends to readers who aren't signed in, links to the rest and drops the
subscription pitch, and labels sources whose full stories keep arriving cut
short. A new Fetching page shows how each source is being fetched and
whether stories may be missed between checks. Story grouping now matches
amounts written differently ("$2B", "$2 billion"). Schema 28: back up the
stopped data directory before upgrading; 0.26.1 cannot open the upgraded
database.

## Reading charts

Tidings 0.26.1 draws Your reading as charts: a bar splitting read, saved
and skipped, a calendar of stories read each day, and a two-sided bar for
each topic, source and tag, every one with a table view. Tidings now uses
American spelling throughout. No schema change: 0.25.0 still opens the
data directory.

## Finished stories and stacked groups

Tidings 0.25.0 marks a story read once a reader reaches its end and has
spent a few seconds on it, with Mark unread in place; each reader can turn
this off. Mark this page read is gone from the shelves. Grouped coverage
shows as a stacked card listing the other sources, and upgrading regroups
the newest 4,000 stories, which 0.24.0 did not. The story page now follows
the chosen page width. Tidings upgrades its database to schema 27; back up
service data before upgrading.

## Reading habits, story grouping, and widget layout

Tidings 0.24.0 adds Your reading, a private page of what each member reads,
saves and skips most by topic, source and tag over 7, 30 or 90 days or chosen
dates. The owner can turn it off, which deletes everyone's history. Story
grouping now finds coverage of the same story across publishers, muted topics
also match link sections and plurals, and share links show pictures Tidings
already cached. Tidings upgrades its database to schema 26.

Overlook 0.10.0 stacks widgets in columns so short ones leave no blank space,
and Arrange saves order and widths together, with Cancel, touch dragging and
a Wide toggle.

Both use Comfylib 0.19.0. Back up service data before upgrading.

## Connected menus, photo highlights and source discovery

Use Ctrl K or Command K in any of the six apps to open Jump to. With a
configured Apps menu, type `@` to see shortcuts or choose where to search.
ComfySSO can preview callbacks and produce the menu with `plan -apps-only`.

Imvault turns suggested photos into private albums. Tidings helps readers
compare sources and follow citations. Overlook brings tasks and appointments
together in Day view. Witmoot adds terminal snapshots, Folkweave keeps older
invitations accessible and Songstead makes playlists reachable across apps.

The apps and ComfySSO use Comfylib 0.19.0. ComfySSO keeps Dex 2.46.1 and
builds with Go 1.27.5 or newer. Back up service data before upgrading.

## Requests to join, share links, and trusted proxies

All six apps can let people without an invitation ask to join. A request
makes a pending account that can do nothing until an owner approves it, and
requests stay off after the upgrade until an owner turns them on. Invitations
still let people in at once.

Imvault replaces `IMVAULT_ALLOW_SIGNUP` and `IMVAULT_INVITE_ONLY` with
`IMVAULT_SIGNUP_MODE`: open, requests, invite-only, or closed. The old
switches still work, with a warning, while the new one is unset. Closed now
refuses invitations too, so an instance that was closed becomes invite-only;
choose closed again if you want invitations refused. Overlook adds
`OVERLOOK_TRUSTED_PROXIES` to its configuration files and OpenRC script; set
it to your reverse proxy's addresses so its rate limits count each visitor.
Merge the configuration updates before restarting.

Imvault 0.33.0 and Tidings 0.21.0 were not packaged separately, so this batch
also brings their changes: Imvault album share links gain a page listing every
link you made, administrators can revoke any link or turn links off, and
Tidings can share a story by link with someone who has no account. Both offer
Revoke all my links. Folkweave and Tidings create a signing key in their data
directory on first start.

The six apps use Comfylib 0.18.0. Back up each service’s data before upgrading.

## Album sharing, polls, and read-only API keys

Imvault adds album share links, slideshows, zip downloads, pinned covers, and
On this day. Folkweave adds short video clips, polls, and cards for shared
Imvault albums. Witmoot adds polls with who's coming events, mentions, saved
drafts, and an optional weekly digest. Songstead adds a monthly look back.
Tidings adds stories shared within a household, highlights and notes, podcast
playback, saved story search, and a morning edition. Overlook adds a shared
household page, an App health widget, and widgets for Imvault, Folkweave,
Songstead, and Witmoot.

Witmoot, Songstead, and Folkweave add read-only API keys, Imvault keys gain
Read, Upload, and Change permissions, and Tidings reading tokens hold scopes,
all through the same shared scope rules. Existing Imvault keys keep every
permission, and Overlook's new widgets ask for keys that can only read.
Folkweave posts with clips can reach 91 MiB, so raise a reverse proxy's
request body limit to match the installed examples, and enable the `ffmpeg`
USE flag for clip posters.

The six apps use Comfylib 0.15.1, and the new recipes require Go 1.26.12 or
newer; on the 1.27 series use 1.27.5 or newer for its standard library fixes. Back up each service’s data before upgrading.

## Story following, trip pages, and restore rehearsals

Tidings follows developing coverage and exports EPUB reading packs. Overlook
adds page locations, time zones, calendar connections, and a migration to
SQLite. Songstead adds playlists and alternate listening links. Folkweave
adds timeline events, Imvault adds album collages and photo stacks, and
Witmoot adds private thread notes.

ComfySSO adds local sign-in diagnostics. The seven apps use Comfylib 0.13.0,
which includes the restore rehearsal command for the five apps with supported
backup formats. Back up each service’s data before upgrading.

## Library, reading, and dashboard updates

Imvault adds contact sheets and duplicate review. Songstead adds queue
completion and moving a track to the top. Witmoot adds unread replies and
thread search. Folkweave adds On this day and saved discussion search.

Tidings adds source phrase mutes and a private reading shelf connector for
Overlook. Overlook adds the Tidings widget and local sunrise and sunset to
its forecast. Back up Tidings before upgrading its SQLite schema.

## Comfyware invitation controls

Overlook 0.4.0 adds invite-only registration, private member dashboards and
a calendar highlight in ANSI output. Tidings and Folkweave now offer custom
invitation expiry. All seven applications use Comfylib 0.12.0.

Back up Overlook's stopped data directory and private users file before the
upgrade. The new registration database stores invitations and web accounts.

## Terminal manuals, credentials, and reading interests

Overlook 0.3.0 follows the dashboard layout and palette in ANSI and adds
local account recovery. Tidings 0.16.0 adds publisher tags, richer interest
matching, and private muted topics. Back up Tidings before its schema upgrade.
Witmoot 0.27.1 brings the new SSH packaging and help pages.

All three packages install man and Info pages. Their `ssh` USE flag controls
whether to build the optional SSH listener.

## Terminal access and coordinated app updates

Overlook 0.2.0 adds SSH, curl, individual widget endpoints, and the
`overlook once` command. The package installs `man overlook`.
Tidings 0.15.1 adds SSH reading and groups repeat coverage across publishers.
Witmoot 0.27.0 adds polls and supports posting and attachment previews over SSH.
Each SSH listener is optional and has its own service settings.

Folkweave 0.13.0 adds timeline pins. Songstead 0.20.0 adds direct entry into a
private listening queue. Imvault 0.29.2 improves account linking, and ComfySSO
0.1.1 aligns its library version. All seven packages use Comfylib 0.11.0.

Back up the data directories before upgrading Folkweave, Tidings, and Witmoot.
Their upgrades add database migrations.

## Witmoot reading progress

The `www-apps/witmoot-0.26.2-r1` package removes the bookmark button from
each post. Conversations track your reading position and show a single
resume link when you return. The database migration keeps existing bookmarks.

## Overlook and ComfySSO

The first Overlook and ComfySSO releases include OpenRC and systemd services.
The Gentoo packages build from source with verified offline dependency bundles.
ComfySSO builds Dex 2.46.1 from its pinned source and uses SQLite for issuer state.

## Reading data, account exports, and browse controls

Imvault 0.26.2, Witmoot 0.24.2, Songstead 0.17.3, Folkweave 0.7.3 and
Tidings 0.9.3 pin Comfylib 0.7.3. Its Go consumer validator checks the
shared dependency, and the maintenance tools preserve writable module caches.

- Tidings preserves restored full-text article copies when a feed refreshes.
  Large reading-data downloads contain separate, importable JSON files.
- Folkweave completes account archives before offering the download.
- Songstead preserves browse context and groups filters and display options.
- Witmoot's release checks run the Imvault integration in a real browser.

These patches add no database migrations.

## Palette typography and privacy fixes

Imvault 0.26.1, Witmoot 0.24.1, Songstead 0.17.1, Folkweave 0.7.2 and Tidings
0.9.1 pin Comfylib 0.7.2. Changing a color palette keeps each app's fonts and
heading weights.

- Imvault uploads share camera details and location only after an explicit
  choice, including without JavaScript. Reopening a confirmation dialog keeps
  the newly selected action.
- Witmoot calls forum entries posts throughout the interface and exports.
- Tidings preserves all 13 tags through export and restore, including entries
  migrated from a topic with 12 tags. Invalid imports fail before changing data.

These patches add no database migrations. Upgrading from an earlier release
still applies the migrations described below.

## Site health metrics, palettes and Comfylib 0.7.1

Imvault 0.26.0, Witmoot 0.24.0, Songstead 0.17.0, Folkweave 0.7.1 and Tidings
0.9.0 all pin the published
[Comfylib v0.7.1](https://github.com/airencracken/comfylib/releases/tag/v0.7.1).
Sizes are shown in binary units (MiB), and each app offers System, Light and
Dark themes with color palettes that owners can set for the site. None of the
apps records who signs in or what anyone opens any more; admin metrics show site
health and security counts instead, and the upgrade deletes the stored sign-in
and view history.

Each upgrade migrates the database and cannot be undone, so back up the stopped
data directory first and keep that copy for a downgrade:

- Imvault 0.26.0 adds migrations 035 and 036. File sharing becomes two
  per-file switches for camera details and location; nothing becomes more
  visible. New passwords need at least 12 characters; existing passwords keep
  working. Pages now refuse inline scripts, so a proxy that injects them stops
  working. Alpine.js is gone from the web assets; the package licenses are
  unchanged.
- Witmoot 0.24.0 adds migrations 021 and 022. The binary's own default address
  is now `127.0.0.1:8082`. The packaged OpenRC service, `/etc/conf.d/witmoot`,
  the systemd unit and `/etc/witmoot/witmoot.env` already set that address, so
  packaged installs keep listening where they did.
- Songstead 0.17.0 applies schema 12.
- Tidings 0.9.0 applies schema 7, replacing topics with ordered tags and adding
  **Skip**. New passwords need at least 12 characters.
- Folkweave 0.7.1 includes the 0.7.0 changes, which this overlay skipped: new
  site health tables and a site palette setting, and JSON error bodies from the
  API. Photo uploads accept up to 5 MiB again.

## Shared Comfylib foundation

Imvault 0.20.6, Witmoot 0.18.4 and Songstead 0.11.3 pin the published
[Comfylib v0.1.7](https://github.com/airencracken/comfylib/releases/tag/v0.1.7)
module for shared invitation/account styles, invitation status calculation and
browser assertions. Its exact source is included in each verified dependency
bundle and linked into the app binary; it needs no separate runtime package.
Witmoot and Songstead also wrap long backup paths on mobile settings pages.

## Invitation and account screens

Imvault 0.20.6, Witmoot 0.18.4 and Songstead 0.11.3 align invitation management,
sign-in and joining forms across the apps. Compact creation forms sit beside
readable invitation records on desktop and stack on mobile. Decorative eyebrow
labels are removed. Songstead also shows invitation availability and keeps form
drafts after validation errors.

These patches add no database migrations. They retain Imvault schema 034,
Witmoot schema 020 and Songstead schema 10. Existing service configuration and
package paths continue to apply.

## Witmoot reply refresh

Witmoot 0.18.4 refreshes the conversation after replying from a message
permalink and drops repeated submissions while a reply is pending. It adds no
database migrations; the current schema remains 020. Sync this overlay, upgrade
the package, then restart Witmoot to apply the fix.

## Create albums while organizing photos

Imvault 0.20.6 adds “Create a new album” to the gallery’s bulk album picker,
including before the first album exists. The new album and all selected
memberships are saved atomically. Albums start private, and existing photo
sharing stays unchanged. No database migration is added; schema 034 remains
current. Upgrade the package and restart Imvault to use the new picker.

## Witmoot recent posts

Witmoot 0.18.0 shows individual posts and replies in Recent, newest first, with
message text, shared images, author and conversation context. Each page has twenty
posts and links to the exact message in its conversation. Existing board, group
and conversation permissions apply before pagination; removed messages and archived
boards stay out. Edits retain their original position.

Migration 020 adds an index without rewriting messages. Keep a verified pre-upgrade
backup; older binaries require the matching pre-upgrade database. Read the
[Witmoot 0.18.0 release notes](https://github.com/airencracken/witmoot/blob/v0.23.0/docs/release-notes/0.18.0.md)
before upgrading.

## Songstead and discussion links

Songstead 0.11.3 is available as a versioned package and a live build. Authors can
edit their post's music details and note, or delete it after confirmation. Edits
preserve the audience and leave other recommendations unchanged. YouTube album
playlists support automatic titles and artwork. Schema 10 stores corrections per
post and retries missing previews, including older playlist links. Like songs
privately and find them with Liked songs. Matching URLs share one song card by
default in Recent, keeping each recommendation's sender, date, note and conversation.
Cross-provider music stays separate. Schema 9 preserves existing listening
feedback and carries the latest private rating into each initial song like.
Account export format 6 includes your private song likes. Back up the stopped
data directory before upgrading; downgrades require that database backup. Posting a
recommendation marks the music as listened for its sender across all audiences.
Other members keep their own listening status; ratings and personal notes stay
unchanged. Its native service binds `127.0.0.1:8083`; configure your hostname, secure cookies and a
reverse proxy in `/etc/conf.d/songstead` or `/etc/songstead/songstead.env`.
Provision an owner with `songstead create-owner --username NAME --password-prompt`.
Use `create-user` with the same flags for members, and `list-users` to inspect roles.
For scripts, use `--password-stdin` with protected standard input instead. Account
commands discover the installed service configuration and root invocations run
as the configured service user. Restart the updated server before provisioning
on an existing instance. Back up `/var/lib/songstead` before upgrades; startup applies
forward migrations. Follow the [installation guide](https://github.com/airencracken/songstead/blob/v0.16.0/docs/releases.md)
and [Gentoo deployment](https://github.com/airencracken/songstead/blob/v0.16.0/docs/deployment.md)
for accounts, service settings and Caddy.

Witmoot 0.18.0 accepts explicit discussion drafts from Songstead recommendations
and Imvault albums. Imvault 0.20.0 includes album discussion links and previews that
check current public visibility. Each app keeps its own accounts and data.
Opening a draft creates no thread; choose a board or existing topic, review its
audience, then post. Private albums retain plain links without metadata previews.
Configure the optional connections using the deployment guides before enabling
them. Songstead 0.11.0 and Witmoot 0.18.0 pin published Comfylib 0.1.6;
Imvault 0.20.0 pins Comfylib 0.1.6.

The installation checks stage files without creating accounts or starting
services. They verify executable paths, private data/configuration permissions,
proxy examples, logrotate and journald output. Portage performs the full build
and account ownership checks. Songstead and companion recipe tests continue
checking release/live parity, version stamps and exact Manifest entries.

Songstead also supports the optional `bubblewrap` USE flag. Enable its launcher
with `SONGSTEAD_SANDBOX="true"` in OpenRC, or install the systemd drop-in from
`examples/systemd/songstead-sandbox.conf`. Run `songstead sandbox --check` as the
service user before restarting. See [Songstead sandbox setup](https://github.com/airencracken/songstead/blob/v0.16.0/docs/sandbox.md).

Songstead includes browser administration, invitations and account recovery.
After upgrading and restarting, sign in as an owner and open Admin. For a
previously provisioned member, `songstead set-role --username NAME --role owner`
explicitly enables administration. Configure the public Songstead and Witmoot
addresses in Instance settings; changes apply immediately. Owners keep the same
private music access rules as members. Imvault 0.20.0 and Witmoot 0.18.0 use
Comfylib's shared password confirmation and branding image normalization. Each
application retains its own account and invitation policies.

Songstead 0.11.0 includes freeform genre and tags, private discovery preferences,
compact List thumbnails, optional artwork tiles and supported-link previews before
sharing. View and discovery switches apply immediately; genre/tag pickers sit
beneath them, with additional dropdowns under More filters.
Your settings exposes spoiler settings, exclusions/favorites and profile pictures with
a viewer setting for GIF animation. Listening feedback shows a saved confirmation.
Labels follow each recommendation's audience; preferences and listening feedback
remain private. Public sharing cards show instance branding.

Startup applies schema 9 and retries existing missing artwork while retaining
cached images; back up before upgrading. Comfylib 0.1.6 supplies bounded profile
images and the shared artwork normalization. Witmoot uses the same profile image
handling for the avatar upgrade below.

Owners choose Songstead, Witmoot or Both under Admin's Discussion location.
Songstead and Both allow local participation without a Witmoot account. Witmoot
requires each person's separate account; no API key is needed for the browser
draft handoff. Existing comments remain readable, and configured connections
retain Both on upgrade. The current release uses schema 10 and Comfylib 0.1.8.

Witmoot 0.18.0 retains animated GIF avatars through Comfylib 0.1.6. Members
can upload or remove an avatar under Your account and save whether they see
animation. Device reduced-motion preferences and visitors receive still images.
Stop the service and back up its data directory before the schema 19 upgrade.

Songstead 0.11.0 includes Recent → Comments: a chronological feed of conversations
on music shared with everyone on the instance. Private sends and personal
listening feedback stay out, and timestamped comments follow each viewer's
annotation preferences and indicated positions before pagination. The current release
uses schema 10 and Comfylib 0.1.6.

All three applications now have members-only profiles with optional names,
plain-text bios and up to five labeled web links. Profiles are linked from
conversation, recommendation, file or album authors. Songstead uses Your settings;
Witmoot uses Your account → Edit your profile; Imvault uses Settings → Account →
Profile. Private content, account email and credentials stay off profile pages.
Personal exports include only the exporting member’s profile. New profile storage
uses Songstead schema 9, Witmoot schema 19 and Imvault migration 032. Back up each
stopped application’s complete data directory before upgrading.

Songstead 0.11.0 adds signed-in search for music titles, artists, genres, tags,
shared messages and visible comments. Private sends and groups retain their
audience rules, and spoiler-hidden comments cannot affect result pages.
Personal listening notes and ratings are never searched. Schema 8 is unchanged.

Imvault 0.20.0 includes optional avatars under Settings → Account → Profile, using
Comfylib 0.1.6's shared image normalizer. GIFs retain still renditions; animation
is a private viewer preference and respects device reduced motion. Avatars are
visible only to signed-in members and included in the owner's export. Stop and
back up Imvault before migration 032, then upgrade and restart.

## Display timezones

All five current applications offer **Times and dates** in account settings.
UTC is the default. Choose a city timezone and save it for your account across
sessions and devices. Device detection fills the field without saving; manual
selection and local date rendering work without JavaScript. Admin reporting days
remain UTC. Comfylib 0.6.0 supplies the shared control and formatting; see the
[display timezone integration guide](https://github.com/airencracken/comfylib/blob/v0.6.0/docs/display-time.md).

## Tidings fetching and formatting

Tidings 0.3.1 also shows live fetch progress, fetches newly followed feeds
immediately, and offers optional locally cached feed images in the owner's account
settings. Its database migrates to schema 4 with images disabled initially.

Tidings 0.5.0 preserves article formatting, can fetch full stories, removes known
tracking fields from article links, and adapts each feed's polling schedule.
Keyboard shortcuts are a personal setting and default to off, including upgrades.
The saved theme now applies before page content appears. Schema 5 adds private
article copies and schedules; the first refresh requests full feed bodies to
populate formatting while keeping everyone's reading state.

Tidings 0.4.1 fixes publisher TLS and content-negotiation compatibility for full
stories, including OpenAI pages, and reports specific fetch failures. TLS
certificate checks and the public-network restriction remain enabled. No database
migration is needed for this patch.

## Upgrade notes from earlier releases

Imvault 0.20.0 adds migrations 033 and 034 for private 30-day Trash and
camera-date browsing. Back up with the installed binary before upgrading; an
older binary needs its matching pre-upgrade database. Owner API deletion moves
files to Trash, which counts against quota until permanent deletion. See the
[Imvault 0.20.0 release notes](https://github.com/airencracken/imvault/blob/v0.25.0/docs/release-notes/0.20.0.md).

Witmoot schema upgrades cannot be undone, so back up the stopped data directory
first.

Folkweave 0.1.1 and Tidings 0.2.0 were the first packaged releases of those apps.

Songstead builds its schema 11 search index at startup; allow time for large
libraries. Shared sign-in adds an identity-binding table when enabled.

The shared-maintenance releases moved to published Comfylib 0.3.0 and its
separately versioned OIDC adapter 0.1.0.
