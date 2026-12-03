# TODO / Analysis notes

Standing backlog for this repo: known gaps, platform conformance items, and feature ideas found by
review. Consult it before starting work — what you are about to investigate may already be written
up here with file:line references — and update it as items are resolved or discarded.

Last reviewed 2026-08-16. Everything in **Resolved** below has shipped or been deliberately
discarded; it is kept in condensed form so the same ground is not re-covered, not as work to do.

---

# Open

## Bugs / correctness

The bugs found in the 2026-08-08 review all shipped in `boinc` 3.8.0–3.9.0 — see Resolved.

## Security / permissions

`apparmor: false` is gone from all three add-ons: `boincui` 1.3.0, `boinctui` 2.5.0 and `boinc`
3.11.0 each ship a profile — see Resolved. What is left is turning them on.

- [ ] **Switch the AppArmor profiles from `complain` to enforcing — all three.** Every one of the
  three changelogs promises a later version that switches its profile on, so this is a commitment to
  a user rather than an idea. **The work is deleting `complain` from the flags line** — but there
  are **five** such lines, not three: `boinctui` and `boinc` are both nested profiles, and a nested
  profile carries its own mode, so the inner one has to be flipped too. In both cases the inner
  profile is the half that matters (`boinctui`'s terminal session; `boinc`'s downloaded science
  apps).

  **The gate:** `ha host logs -t kernel | grep 'apparmor="ALLOWED"'` comes back with nothing naming
  the profile, on a host that has been running the app normally for a while — ideally more than one,
  since the point of releasing in `complain` was to get evidence from machines that are not this
  repo's devcontainer. Every line it does return names an operation and an exact path, which is
  directly the rule to add.

  **The one gap that was known without waiting for a log is fixed** — `boincui` 1.3.1, see Resolved.
  Nothing else is known to be missing, which is exactly what the soak is for.

  **`boinc` needs the longest soak, and can be flipped separately.** Its profile is the only one
  making a claim about code nobody here has read: the client executes binaries downloaded from
  science projects, and the `science` sub-profile grants them a slot directory, their input files
  and a GPU, with no network, no capability, no `/config` and no Docker socket. Two things only a
  real installation can settle, both of which show up in that same log: whether any project the user
  runs ships a container-packaged app (those need the Docker socket the sub-profile withholds), and
  whether any science app reaches for a network socket (it should not — in BOINC's design the client
  does all the talking). Until at least one project has run work units through it for a while, its
  own `complain` flags should stay put even if the other two flip.

  **The rating changes for two of the three when it flips: not at all.** `boincui` and `boinctui`
  already report 8/8 today, because Supervisor rates an app on whether a profile of its name is
  registered and never looks at the mode. `boinc` reports 1/8 today and will keep reporting 1/8
  forever — `rating_security` (`supervisor/apps/utils.py`) ends with `if app.access_docker_api or
  app.with_full_access: rating = 1`, an assignment rather than an adjustment, and this add-on
  genuinely uses `docker_api` (the client probes it at startup with `docker run --rm hello-world`).
  Worth knowing so nobody reads an unchanged number as the release having done nothing.

## Conformance with the official HA apps docs

Reviewed against <https://developers.home-assistant.io/docs/apps/> (fetched 2026-08-08), plus
findings measured directly against the Supervisor in `.devcontainer`.

- [ ] **`map:` uses the legacy plain-string form.** `boinc/config.yaml` has `map: [addon_config]`,
  and Supervisor warns on every store scan: `App 'BOINC' uses legacy map type 'addon_config'; use
  'app_config' instead.` The validation regex accepts both spellings plus a permission suffix —
  `^(…|app_config|addon_config)(?::(rw|ro))?$` (`supervisor/apps/validate.py:137`) — with an
  explicit `ADDON_CONFIG → APP_CONFIG` migration and warning (`validate.py:263-270`). So the plain
  string `app_config` is enough; the structured `type:`/`read_only:` form is not required.

  **Blocked on the linter, tried and reverted 2026-08-10.** `frenck/action-addon-linter` accepts
  only the old spelling and fails the add-on with `['app_config'] is not valid under any of the
  given schemas`; v2.21.0 (Nov 2025) is the latest release and still does. Supervisor wants the new
  name, CI rejects it, and the two cannot be satisfied at once — so the warning stays until the
  linter catches up. Recheck when a newer linter release appears.

  The other half of the item is settled: the effective mount is already read-only (`docker inspect`
  on the running add-on reports `/config rw=false`), so the switch would not change access when it
  eventually happens.

- [ ] **`build.yaml` itself is deprecated.** Supervisor, on every store scan: `App local_boinc uses
  build.yaml which is deprecated. Move build parameters into the Dockerfile directly.` Both
  add-ons still ship one. This does **not** compose with simply deleting the file: Supervisor passes
  `--build-arg BUILD_FROM=<its default>` regardless, overriding the `ARG BUILD_FROM` default in the
  Dockerfile. Work out the supported replacement before removing anything — the `build_from` regex
  bug fixed in `boinc` 3.8.0 / `boinctui` 2.4.1 was found exactly here.

### Confirmed correct — checked, no action needed

- **Option types are right as they stand, and the old item about them was half stale (2026-08-15).**
  `account_manager_url` has been `url?` since 3.9.1, not the `str?` that item claimed. The other
  half is now measured against a running Supervisor rather than guessed: `remote_hosts` keeps
  `- "str?"`, because changing it to `- "str"` would demonstrate nothing. The element type is
  enforced either way (`[1234]` → `expected str`); the `?` does not make elements nullable
  (`[null]` is rejected, confusingly, as `Missing required option 'remote_hosts'` — Supervisor reads
  a null first element as the option being absent); and the option is optional regardless, since
  options posted with no `remote_hosts` key are accepted.
  **A list of *dicts* behaves the opposite way**, which is worth knowing before adding another one:
  options posted without `projects` are rejected with `Missing option 'projects' in root`, hence the
  mandatory `options: projects: []` in `config.yaml`. That does not break existing installs —
  verified by updating a real 3.9.1 install with five options and no `projects` key in place with
  `ha apps update`: it came up `started`, every option preserved, `projects: []` filled in from the
  schema default.
- **The Dockerfile labels already agree; that item was stale too (2026-08-15).** It described
  `image.vendor` disagreeing between add-ons, three spellings of the licence, and `image.url`
  pointing at the repo in one place and the docs site in another. None of it is true now: the three
  `LABEL` blocks are identical apart from the add-on's own name, every `licenses` is the SPDX
  `Apache-2.0` in both the Dockerfiles and the `build.yaml` files, `vendor` is "Hector Espert"
  everywhere and `url` is the docs site everywhere. The only place those old spellings survived was
  the TODO entry describing them.
  One real difference is left and it belongs to the `build.yaml` item above, not here: the
  `build.yaml` labels use their own title and description ("Boinc add-on") and hardcode `source`,
  where the Dockerfile uses `${BUILD_REPOSITORY}`. Worth settling *if* `build.yaml` survives; there
  is no point tidying a file slated for removal.

- **Every permission this repo requests is now explained to the user.** `host_pid`/`host_uts` by the
  Protection Mode warning, and `video`/`docker_api` by the *What else this app asks for* section
  added to `boinc/README.md` in `ad846b7` — graphics access for GPU-capable projects, Docker access
  for projects shipping their work as containers, said plainly to be the broadest permission
  requested and not separately switchable. This was an open item until re-checked 2026-08-11.
- **`icon.png` meets the 1x1 rule — fixed, not a false alarm.** The 256 x 245 recorded here was
  real; the icon was squared in `ad846b7` and shipped as `boinc` 3.9.1 / `boinctui` 2.4.2. Measured
  again 2026-08-11: all three are byte-identical and **256 x 256**. `logo.png` at 600x305 is fine
  either way — the docs explicitly allow other logo ratios. `docs/icon.png` is a symlink to
  `boinc/icon.png` and follows automatically.
- `boinctui/run.sh:17` uses `--auth-header X-Remote-User-Name`, matching the ingress identity
  headers the security docs specify. Correct use of the platform auth mechanism.
- `boinc/config.yaml` maps `31416/tcp: null` — null means "not published by default, user may opt
  in", the secure-by-default form.
- Neither add-on requests `hassio_api`, `homeassistant_api`, `auth_api`, `full_access` or
  `privileged`, matching "request only essential API permissions".
- CI signs published images with Cosign, matching the docs' recommendation; the old Codenotary path
  was already removed.
- `network:` **is** a supported top-level translations key (verified against a running Supervisor
  2026-08-09: it validates the key and rejects only bad values). Our `31416/tcp` value is a plain
  string, so no `ports_description:` is needed.
- `boinctui` has no `translations/` dir, but it declares no `schema:` either, so there is nothing
  to translate. Not a gap.
- **`boinctui`'s `panel_icon` is not dead config, and `ingress_panel` cannot be declared.** An
  earlier note here proposed adding `ingress_panel: true` because the installed add-on reports it as
  false. That is impossible: `ATTR_INGRESS_PANEL` lives in `SCHEMA_APP_USER`
  (`supervisor/apps/validate.py:623`) next to `watchdog` and `protected`, it is absent from the
  config schema, and that schema uses `extra=vol.REMOVE_EXTRA` — so the key is silently dropped.
  Verified end to end (2026-08-10): installing with the key present left Supervisor's persisted
  `system.ingress_panel: None` while `system.panel_icon: 'mdi:console'` was read correctly, and
  `POST /addons/local_boinctui/options` with `ingress_panel: true` flipped `user.ingress_panel`.
  It is the user's "show in sidebar" toggle, and `panel_icon` is the icon that toggle uses.

## Test coverage

- [ ] **No project has ever been attached to a *real* BOINC project.** Everything verifying the
  `projects` option in 3.10.0 — unit tests, the end-to-end lifecycle, the Supervisor run — used
  `http://example.invalid/...` with invented account keys. That proves the operator issues the right
  calls and that the client persists them; it proves nothing about a real project **accepting** the
  key and sending work. Two things ride on it:
  1. **Whether an account key in this option actually authenticates.** A rejected key still leaves
     the project attached, so the failure is quiet: the client logs `Invalid or missing account key`
     and the app looks fine. Nothing in the operator notices.
  2. **`detach_when_done` draining real work**, which is the promise `DOCS.md` makes to the user —
     *"finish the work it has already downloaded and then leave"*. Our test projects had zero tasks,
     so that behaviour is asserted from BOINC's semantics, never measured.

  **Procedure, for whoever picks it up.** Work in a gitignored scratch directory; the account key is
  a secret and must not reach the repo or a transcript.
  1. Register on a project with a steady Linux x86_64 work supply — Einstein@Home. World Community
     Grid has had work droughts, which would waste the run.
  2. Copy the *account key* from the project's own account page (look for "account keys"). The
     alternative, `boinccmd --lookup_account`, is a GUI RPC so it needs a running client, and it
     wants the project password as well.
  3. Start the built image with that `options.json` and real network access.
  4. **The check that matters**: `--get_project_status` must show a real `name:` and `user_name:`.
     Those come from the scheduler's reply, so they stay empty when the key was rejected — which is
     exactly the distinction `example.invalid` cannot make.
  5. `--get_task_summary` should show work arriving.
  6. Remove the project from the options and restart: expect `don't request more work: yes`, the
     project **still attached**, and its tasks intact. That is the drain promise, on real work.
  7. Re-add and restart: expect `don't request more work: no`.
  8. Free extra: run at DEBUG and confirm `redact.py` masks a genuine key as `***`.

  A full drain takes hours or days, so step 6 verifies the mechanism, not the completion. Detach
  properly afterwards so the project is not left with an orphan host record.

- [ ] **Nothing exercises the Home Assistant surface in CI**, only the container. Everything under
  Conformance above is invisible to `docker build`/`docker run`: `config.yaml`/`build.yaml`
  validation, the option schema, translations, ingress, protection mode, watchdog. There is a local
  path — `.claude/skills/run-boinc-addons/supervisor.sh` boots the repo's `.devcontainer` with a
  real Supervisor and installs from the working tree — and it has repeatedly paid for itself: the
  `build_from` bug, the `app_config` correction, the `network:` verification, the `ingress_panel`
  finding, and the watchdog finding below. Putting it in CI is a different question: Supervisor in
  docker-in-docker needs `--privileged`, a TTY, a health-check override and a ~2GB pull, so it is
  slow and fragile. Realistic middle ground: keep it a documented manual step before releasing a
  change to `config.yaml`/`build.yaml`/`translations/`, and revisit a nightly (not per-PR) job.

## Config schema — breaking redesign, for a future major

- [ ] **Collapse `start_hour` + `end_hour` into a single `computing_window` option.** Breaking
  change to the option schema, so it belongs in `4.0.0`.

  **Why.** There are three tiers of configuration validation, and only the first is visible to a
  user who does not read logs: (1) the schema, enforced by Supervisor *before* the container starts,
  with the error shown in the UI; (2) a runtime hard failure (`sys.exit(1)`), which with the
  Watchdog toggle off — the default — just reports `state: stopped`, indistinguishable from a stop
  the user asked for; (3) degrade and warn, a log line and nothing more.

  The schedule bugs fixed in 3.8.3 can only be caught at tier 3 today, because HA's schema validates
  field by field and cannot express "these two go together". A single string makes the illegal state
  unrepresentable:

  ```yaml
  computing_window: "match(^(?:[01]\\d|2[0-3]):[0-5]\\d-(?:[01]\\d|2[0-3]):[0-5]\\d$)?"
  ```

  **What it does not fix:** `22:00-22:00` still matches, and BOINC reads an equal pair as no
  restriction at all, so the runtime check from 3.8.3 has to stay.

  **Migration is the hard part, and the obvious assumption is wrong.** Supervisor does *not* reject
  an option missing from the schema — it drops it and logs a warning nobody reads (verified by
  POSTing an unknown option: `Option 'computing_window' does not exist in the schema for BOINC`, and
  the add-on then started with `options.json` = `{}`). A straight rename would make every existing
  user's schedule silently vanish and BOINC would quietly compute 24/7 — the exact failure 3.8.3 was
  written to prevent. The transition needs: all three keys in the schema for a full minor release,
  `computing_window` preferred when set, a deprecation warning when the old pair is used, and the
  old keys dropped only in the major after that.

## Config schema — feature gaps vs. upstream BOINC preferences

`boinc/config.yaml` covers the account manager, remote RPC, a computing window, four CPU knobs and —
since 3.12.0, see Resolved — the three disk limits and the work buffer. Common BOINC global
preferences still not exposed, each roughly one key away in `global_prefs_override.py`:

- [ ] GPU usage toggle (`no_gpus` / `exclude_gpu`) — relevant given `video: true` is already granted.
- [ ] `run_on_batteries` — mostly N/A for typical HA hardware, but trivial to add.
- [ ] A `suspend`/`no_new_work` boolean, to pause computation from the add-on config without
  detaching.
- [ ] Check open GitHub issues before investing: are any of these actually being asked for?

## Feature ideas (not scoped, just candidates)

The entity surface — sensors, and a Prometheus endpoint — is **not this repo's job**; see Resolved.
Anything built here should target the *configure* half (project attach/detach, account manager,
preferences), which nothing else covers.

### `boincui` follow-ups

The "build a graphical web UI" item that used to dominate this file was answered by `boincui` 1.0.0 —
see Resolved for what was decided and why. What follows is what it did **not** settle, in rough order
of cost.

- [ ] **The task table scrolls sideways on a 360px phone, and did before 1.5.0.** Measured with
  Playwright on the same example rows: the page is 4px too wide at 360px before the time-left line
  and 10px with it; 390px fits either way, with 14px to spare. The floor is the columns' minimum
  widths — the project name's longest word, the progress bar's 8rem flex basis (`progress` wraps its
  percentage before it shrinks, see `boincui/DEVELOPMENT.md`) and the deadline, which is `nowrap` and
  reaches 97px at *in 59 minutes*, 33px more than the example's *in 3 days*, so a deadline that
  close most likely overflows a 390px phone too (inferred from the widths, not measured). Candidates:
  let `td.due` wrap between *in* and the rest, or shrink the bar's basis only below a container
  width. Measure at 360 and 390 with long project names and *in 59 minutes* before choosing.

- [ ] **Localise `boincui`'s page.** Only `translations/*.yaml` is translated today, and that covers
  configuration fields, not the page itself. If it is ever done, the activity control's wording
  should come from BOINC's own catalogue rather than a third phrasing — `locale/es/BOINC-Manager.po`
  has *Ejecutar siempre* / *Ejecutar según preferencias* / *Suspender* with their descriptions. See
  the UI/UX section of `boincui/DEVELOPMENT.md`.

- [ ] **Show how long a temporary activity mode has left.** `cc_status` already returns
  `task_mode_delay` alongside `task_mode_perm`, in the reply `boincui` fetches anyway, so a machine
  suspended for an hour from BOINC Manager could say so instead of just "paused". Needs a duration
  formatter; `format_due` only handles deadlines.

- [ ] **Discover the BOINC add-on's hostname through the Supervisor API**, instead of making the user
  copy it from the Info page into `boincui`'s configuration. It would remove the worst half of the
  cross-add-on setup friction, but requires granting `hassio_api`, i.e. widening this add-on's
  permissions. Needs its own analysis before anyone reaches for it.
  - **The permission is cheaper than this entry first assumed** (read from Supervisor `main`
    2026-11-20, not measured). `/addons/<slug>/info` is not in the token-only `api_bypass` list,
    which covers `/addons/self/...` only, so `hassio_api: true` is needed — but the `default` role
    already allows any `/.+/info` (`supervisor/api/middleware/security.py:124-128`), so no
    `hassio_role` is, and `rating_security` only subtracts for `manager` and `admin`
    (`supervisor/apps/utils.py:76-79`). The rating stays 8/8; the cost is one more permission
    listed on the app's page.

- [ ] **Cross-host aggregation — one table of every task across every machine**, sortable by
  deadline, with bulk actions. This is the one thing neither `boinctui` nor SpuelMett's integration
  offers, and `boincui` does not either: it renders a section per machine, deliberately (see the
  UI/UX section of `boincui/DEVELOPMENT.md`, which argues the per-machine view is the right default,
  not that an aggregate view is wrong). Needs a story for **partial failure** — one powered-off host
  must not empty or stall the table — which the current per-machine layout gets for free.

- [ ] **Act on individual tasks and projects.** `boincui` can set a machine's activity mode and
  nothing else. The next rungs, in BOINC's own vocabulary: per-project suspend / resume / update /
  no new work, and abort task. Each is one more `aioboinc` call and one more confirmation question —
  aborting a task destroys days of work, so it is not a bare button like the mode control is.

- [ ] **Version skew across BOINC clients: the policy is defensive reads, never tested against an old
  client.** Different client versions expose different RPC fields. Decided by how the code already
  works rather than declared (2026-11-21): no minimum version, and a missing field costs a line on
  the page, never the machine's section.
  - **What guarantees it.** `boinc.py` and `status.py` read every field with `.get()`, so a missing
    one is `None`, not a `KeyError`. Since `aioboinc` 0.12.0 a flag BOINC sends only when set
    (`ready_to_report`, `suspended_via_gui`…) is `False` when absent and an occasional value is
    `None`, and a `Project` always has every attribute, which is what `vars(project)` in
    `_read_state` relies on; so an old client that never sends a flag reads the same as a current
    one with it unset. A reply the library does not recognise raises (since 0.9.0), and `_safely`
    turns it into *Unexpected reply* for that machine alone.
  - **What it costs.** The blanks are still silent: a client too old to send something gets no
    processor or GPU line, or *Unknown* activity, with nothing saying the client is the reason.
  - **What is left.** Run the suite's scenarios against a real old client (an old BOINC `.deb` in a
    container is enough) to find the oldest version that works, and whether anything older fails
    outright — authentication or the reply framing — rather than just leaving blanks. Then decide
    whether the page should say when a client is too old.

- [ ] **Confirm the Docker NAT behaviour on a real Home Assistant host.** Add-on ↔ add-on traffic
  stays on HA's Docker network and the target sees the container hostname; traffic to a LAN machine
  is masqueraded, so the remote host most likely sees **the Home Assistant host's IP** — meaning a
  remote PC's `remote_hosts.cfg` needs a *different* entry than a sibling add-on does. Strongly
  supported, not confirmed there: 2026-08-11 a BOINC client in a container reached through a
  published port logged `GUI RPC request from non-allowed address 192.168.65.1`, the Docker gateway
  rather than the caller — but that is Docker Desktop's NAT. Already documented in `boincui/DOCS.md`
  as the likely cause when a LAN machine refuses the connection, so the risk is a wrong hint, not a
  broken feature.

- [ ] **The GUI RPC password is still typed twice**, once in `boinc`'s options and again in
  `boincui`'s, because they are separate add-ons. Running the UI *inside* the `boinc` add-on would
  remove it — localhost RPC, `gui_rpc_auth.cfg` read straight from the data folder, no `remote_hosts`
  entry — at the cost of lifecycle independence: a crash-looping local client would take down the UI
  you were using to watch the *other* machines. Not a reversal to make lightly now that `boincui`
  ships; the cheaper half is the hostname discovery item above.

### `boinc` operator

- [ ] **Verify Supervisor discovery (3.15.0) end to end on a real Supervisor.** The network half is
  measured; the Supervisor half is only tested against a fake Supervisor on a Unix socket.
  - **Measured 2026-12-02, in the devcontainer's `hassio` network** (rootless podman, where Core and
    apps cannot start — see the podman gotcha in `SKILL.md` — so the image ran as a plain container
    on that network with Supervisor's DNS): `homeassistant` resolves to `172.30.32.1`; the client
    resolved it at startup and listened on `0.0.0.0:31416`; the route from the host netns, where
    Core lives, is `172.30.33.0 dev hassio src 172.30.32.1`; `boinccmd` from a `--network host`
    container got `get_host_info`, one on `hassio` got `non-allowed address 172.30.33.1`; and with
    the entry left out (empty password) the host-netns request was logged as `non-allowed address
    172.30.32.1`. So the address is settled; what was not observed is Core itself connecting.
  - **Still a claim:** the `/addons/self/info` + `/discovery` exchange against a real Supervisor,
    over the Unix socket (`SUPERVISOR_SOCKET`, 2026.11.1+) and the TCP fallback, with no
    `hassio_api`; `ha-boinc`'s `async_step_hassio` receiving it; and the AppArmor rule for
    `/run/supervisor/api/supervisor.sock`. Needs `supervisor.sh` on real Docker or rootful podman.
  - **A DNS hiccup at startup** would shut Core out until the next restart: the client resolves
    `remote_hosts.cfg` once and logs `Can't resolve hostname in remote_hosts.cfg`. Not seen; the IP
    would avoid it at the cost of hard-coding Supervisor's subnet.
- **What 3.15.0 widened, for the record.** Any `remote_hosts.cfg` entry makes the client bind
  `INADDR_ANY` instead of loopback (`client/gui_rpc_server.cpp`), so every install with a password
  now listens on its `hassio` address. Only `172.30.32.1` is let past the address check, but so is
  everything else that arrives from it: host-network apps and host processes, and LAN clients too if
  the user publishes 31416 and Docker's userland proxy rewrites the source. The password is what
  stands between those and the client, which is why an explicitly empty one keeps `homeassistant`
  out of the file and sends no announcement. Chosen by the maintainer over an opt-in option.

## Housekeeping

- The `boinc/apparmor.txt.disable` item is **closed**: the file was deleted in `boinc` 3.11.0, which
  also unblocked adding `apparmor.txt` to `monitored_files` — see Resolved.
- The Dockerfile labels item was **stale and is closed** — see *Confirmed correct* under
  Conformance. They already agree across all three add-ons.
- **A comment-only edit to a `config.yaml` cannot ship on its own, so two are parked in draft.**
  `config.yaml` is in `monitored_files`, so `find-changed-addons` marks the add-on as changed and
  `check-version` then rejects a version that already carries a tag (`check-version.yaml:54`) — a
  comment forces a release or waits for one. The `init: false` rationale was written for all three
  add-ons and split accordingly: `boinc`'s rode along with 3.12.0, and the other two wait for a
  release of their own. Delete this line once both have merged.
  The fix that would stop this recurring — and it will recur, all three `config.yaml` files carry
  long comments explaining decisions — is teaching `find-changed-addons.yaml` to ignore
  comment-only diffs. Not attempted, and not free: a bug in it would silently skip a real release.

---

# Resolved — kept so it is not re-litigated

## Discarded after investigation

- [x] **Showing the computer's model (`product_name`) in `boincui` — shelved, not rejected
  (decided 2026-11-19).** It is free to read: `get_host_info`, which the poll already makes, carries
  it. What stopped it is that almost nothing sends it (BOINC master, read from source, not measured):
  - **macOS** sends Apple's identifier (`Mac14,6`) from `sysctl hw.model`
    (`client/hostinfo_unix.cpp:1116`); **Linux ARM** sends the SoC (`BCM2835`), and only when the
    kernel prints a `Hardware` line in `/proc/cpuinfo` (`:546-558`), which arm64 kernels normally do
    not, so a Home Assistant on a 64-bit Pi most likely sends nothing; **Android** sends the device
    model through `set_host_info`; **Windows and Linux x86** never set it.
  - **Overriding it from the `boinc` app was looked at and left out of scope.** `boinccmd
    --set_host_info <name>` sets it, but outside Android the client does not restore it from
    `client_state.xml` (`#ifdef ANDROID`, `lib/hostinfo.cpp:120-124`), so the operator would have to
    re-apply it on every start; and it goes to every project in each scheduler request
    (`client/cs_scheduler.cpp:197`), which shows it on the host's public page. Auto-detecting it
    from `/proc/device-tree/model` probably fails in the container — that path resolves under
    `/sys/firmware`, which Docker masks — unmeasured. The x86 counterpart would be
    `/sys/devices/virtual/dmi/id/{sys_vendor,product_name}`, minus vendor filler such as
    `To Be Filled By O.E.M.`.
  - **The client has no command-line flag or `cc_config.xml` option for it.** `<device_name>` in
    `cc_config.xml` exists and does persist (`client/hostinfo_network.cpp:99`), but it overrides
    `domain_name`, the host's network name on project pages, not the model — a separate, cheap
    candidate for the `boinc` operator, which already writes `cc_config.xml`. A persistent override
    would be an upstream change: a `<product_name>` `cc_config.xml` option alongside `device_name`,
    applied after `get_host_info(true)` (`client/client_state.cpp:706`) so macOS and ARM detection
    do not overwrite it. A command-line flag alone would be lost on a runtime `--read_cc_config`,
    which resets `cc_config` (`client/log_flags.cpp:594`). Better still upstream: detect it on Linux
    from DMI / device tree, which helps every Linux host. It would reach this repo with the first
    BOINC release that has it, since `boinc/Dockerfile` installs BOINC's own `.deb`.
  - **What Home Assistant knows, and what it costs to ask.** HA does not read the hardware itself:
    Supervisor takes `board` from the OS's CPE name via systemd-hostnamed
    (`supervisor/os/manager.py:274`; `supervised` outside HAOS) and per-board integrations map it to
    a name (`raspberry_pi/hardware.py`: `rpi4-64` → "Raspberry Pi 4"); `generic-x86-64` maps to
    nothing. An app can get the same family of value **with no permission at all**: `/info` is in
    `api_bypass` and returns `machine` (`raspberrypi4-64`, `green`, `generic-x86-64`).
    `/os/info`'s `board` needs `hassio_api: true` at the `default` role, which leaves the rating
    alone. Either way it needs our own name table and says nothing useful on a PC, so it is a
    fallback behind DMI / device tree, not a replacement. `SUPERVISOR_TOKEN` reaches an app whether or not it
    declares `hassio_api` — it is gated only on `supervisor_api_tcp`, default true
    (`supervisor/docker/app.py`, read 2026-12-02); `boinc` 3.15.0 relies on that for discovery.
  - **The design, if it comes back:** prepend it to the existing processor line rather than add a
    line (`Mac14,6 · Apple M2 Pro · 12 cores`); omit it when absent, blank, or equal to the
    machine's configured name; show it verbatim, no identifier table; each part an `inline-block`
    so the line wraps at the separators, checked at 390px like the processor line was.

- [x] **An ingress panel is already admin-only, and `boincui` and `boinctui` already are
  (investigated 2026-11-17, from source, not yet on a live host).** The question was whether HA can
  keep non-admin users out of `boincui`, which gives total control of every configured machine.
  - **It is `panel_admin`, and it defaults to `true`** (`supervisor/apps/validate.py:492`, the
    add-on config schema, so it is set by the add-on author and not by the user). Neither add-on
    declares it, and the linter rejects redeclaring a default, so there is nothing to add.
  - **Before Supervisor 2026.10.2 it only hid the sidebar entry.** The proxy checked only that the
    session cookie was valid, so a non-admin could open any ingress app by URL. Supervisor PR
    [#7308](https://github.com/home-assistant/supervisor/pull/7308) (merged 2026-10-13, first
    shipped in **2026.10.2**, 2026-10-14) resolves the session's user and returns 403 for non-admins
    when `panel_admin` is set (`supervisor/api/ingress.py`, in `handler`). Core has sent the user ID
    on session creation since 2023.9.0, so the fix works with any Core version. Core 2026.11.0 adds a
    matching check before it hands out ingress info (`_async_check_ingress_access` in
    `hassio/websocket_api.py`).
  - **Who is still exposed:** installations running Supervisor older than 2026.10.2. Supervisor
    updates itself, so that is only installs where updates are blocked. Known limitation from the
    PR: a user demoted from admin keeps a live session until it expires, they open a new one, or
    Supervisor restarts.
  - **Consequence for "Act on individual tasks and projects":** the panel is reachable only by
    people who can already reach every app's configuration, including the GUI RPC passwords. Adding
    actions there does not hand anyone new power. Abort still needs a confirmation, but to protect
    against mistakes, not against an attacker.
  - Supervisor 2026.10.x also forwards the user's groups to the app as `X-Remote-User-*` headers
    (#7398), so per-user checks inside `boincui` are possible. They are not needed while
    `panel_admin` covers it.

- [x] **`init: false` is right in all three, for a reason the HA docs do not list (measured
  2026-08-16).** The item asked why it was set, since the documented justification — the image ships
  its own init (s6-overlay) — is false here: all three build from bare `debian:13.5-slim` and the
  `ENTRYPOINT` *is* the working process. Both halves are now settled and written into the three
  `config.yaml` files next to the flag, which is where someone about to flip it will be looking.
  - **`boinc` must keep it, and it is load-bearing.** The Protection Mode warning
    (`boinc/operator/main.py:39`) works by testing `os.getpid() == 1`: Supervisor grants `host_pid`
    only when Protection Mode is *off*, so PID 1 is exactly the confined case. `init: true` would put
    Docker's init at PID 1 and silently drop the warning the whole README leads with — no error, no
    failing test. `main.py:35-38` already carried a comment saying so; the gap was `config.yaml`
    saying nothing.
  - **The zombie worry was unfounded, and the process tree is not what the item assumed.** It
    predicted `ttyd → bash → boinctui` per session, accumulating unreaped grandchildren across
    ingress sessions. Measured against the built image: during a live session the table is `1 ttyd`
    and `65 boinctui` with **PPID 1** — no shell in between, because `run.sh:20` is
    `bash -c "… exec boinctui"` and the `exec` replaces it. A direct child is reaped by its parent,
    not by init. Ten sessions opened and abruptly closed (raw websocket client against `/ws`, which
    is what actually makes ttyd spawn — a TCP connect does not) left **zero processes in state `Z`**.
    `run.sh`'s own `mkdir`/`chown`/`id` leave nothing either: it `exec`s into ttyd, so bash is gone.
  - `boincui` never had a question: `main.py` is PID 1 and starts no child process at all.
  - Signal forwarding, the other thing an init would provide, is already handled by hand —
    `main.py` forwards `SIGHUP`/`SIGINT`/`SIGQUIT`/`SIGTERM` to the client (see `boinc` 3.8.5).
  - No behaviour changed, so no version bump: this was comments and backlog.

- [x] **The hardcoded `boinc` in `build-addons.yaml` stays as it is (decided 2026-08-16).** The
  post-build smoke test is guarded by `if: inputs.addon == 'boinc'`
  (`.github/workflows/build-addons.yaml:101-116`) — the only place in the pipeline that names an
  add-on, since everything else discovers them by globbing for `config.yaml`. Generalising it (a
  per-add-on `test.sh` the workflow runs when present, say) buys nothing today: the command is
  genuinely `boinc`-specific — `--pid=host`, `--uts=host`, the `/data` volume, the operator's
  `options.json` — so the abstraction would have exactly one implementation. Revisit only if a
  second add-on actually gets a post-build check in CI.
  **The arch `case` in the `manifest` job is the part with a real failure mode**, and it is left
  standing knowingly: it maps `amd64`/`aarch64` and treats anything else as
  `::warning:: … skipping check`, so adding `armv7`/`armhf`/`i386` to a `build.yaml` would let a
  missing platform pass the manifest verification in green. Nothing builds those today; extend the
  `case` in the same commit if that ever changes.

- [x] **A Home Assistant entity surface is not this repo's job (decided 2026-08-11).** Three items
  used to sit here — link SpuelMett's integration, build HA-native sensors, expose a Prometheus
  endpoint. Only the first survived, as work rather than backlog: the pairing is now documented in
  `boinc/DOCS.md`, and the maintainer runs that integration against this add-on.
  - **Sensors: dropped.** An add-on cannot create entities — it is not an integration and lives in
    another container. Publishing would mean MQTT discovery (forces a broker on the user), or Core's
    REST API with `homeassistant_api: true` (widens permissions this repo deliberately keeps narrow,
    see the `hassio_api` item), or shipping a custom integration alongside — which is precisely what
    <https://github.com/SpuelMett/Boinc-Home-Assistant-Integration> already is (MIT, config flow,
    multiple hosts; sensors for total/running tasks and average progress; services for start, hard
    stop, soft stop and GPU start/stop). Its README says it cannot run BOINC on the Home Assistant
    host and that a separate add-on is needed for that — which is this repo. Complements, not
    competitors. Maturity caveat, unchanged: single maintainer, v0.0.7, not in HACS. Linking is free;
    depending on it would be a risk decision, and the docs treat it as optional.
  - **Prometheus: dropped, and it was never parallel to sensors.** Home Assistant's own `prometheus`
    integration exports the entities it already has, so once the integration above provides them,
    scraping comes essentially free. A `/metrics` endpoint in an add-on gives no entity in return, so
    it would only serve someone wanting BOINC metrics *without* Home Assistant — not this repo's
    audience.
  - **The `boincui` data layer stays where it is.** `boincui/server/boinc.py` already reads running /
    queued / finished tasks, projects and activity mode from every configured machine each minute.
    That it could feed entities is true and irrelevant: the blocker was never the data.

- [x] **`backup_exclude` — no exclusion is free; nothing is excluded (decided 2026-08-10).**
  The idea was to keep `slots/` and `projects/` out of every Home Assistant backup. Reading the
  BOINC 8.x client source shows the cost is not "tasks restart" but "tasks fail":
  - **`slots/` absent → every in-progress task errors, and is reported as such.** `setup_slot_dir()`
    relinks the app-version files and `make_soft_link()` fails with `ENOENT`
    (`client/file_names.cpp:47-54`), surfacing as `"Can't link app version file"`
    (`client/app_start.cpp:571-575`) and ending in `report_result_error()` → `RESULT_COMPUTE_ERROR`
    (`client/client_state.cpp:2051-2064`), plus a project RPC backoff. Credit lost.
  - **This add-on lands exactly there.** `prepare_data_folders` (`boinc/operator/folders.py:9-16`)
    recreates `slots/` but not `slots/<N>`, and the client never recreates a slot for a restored
    task: `make_slot_dir()` is called only from `get_free_slot()` (`client/app.cpp:748`), itself
    called only when creating a new `ACTIVE_TASK` (`client/cpu_sched.cpp:1665-1680`).
  - **And the saving would be small**, because on Linux BOINC *links* rather than copies into slots.
    The volume is in `projects/`.
  - **`projects/` absent** recreates the dirs and re-queues downloadable files
    (`client/cs_files.cpp:385-391`), but nothing moves a result back from `RESULT_FILES_DOWNLOADED`
    to downloading, so the scheduler tries to start it first and `task_files_present()` errors it
    anyway (`client/app_start.cpp:538-548`). For anonymous-platform projects the loss of
    `app_info.xml` is **silent and unrecoverable**: tasks are discarded without ever being reported
    (`client/cs_statefile.cpp:385-393`). `app_config.xml` is silently lost too.
  - **`locale/` is safe to exclude** — the client never reads it; `_()` is a marker macro
    (`client/client_msgs.h:77`) and the Manager does the translating — but it is irrelevant by size.
  - **The real lever on backup size is the work buffer**, not the exclusion list — see
    `work_buf_min_days` under feature gaps.
  - **`backup: cold` stays**, and now for a concrete reason: the state file is rotated
    `client_state_next.xml` → `client_state.xml` → `client_state_prev.xml`, and a half-written
    `client_state_next.xml` **wins** over the good one at startup. A hot backup could capture that.
  - Mechanics, if this is ever revisited: patterns are matched against the **absolute** path
    (`supervisor/apps/app.py:1477`, a documented legacy quirk) using `PurePath.match`, which matches
    **from the right** and in which **`**` is not recursive** — `boinc/slots/**` matches
    `…/slots/0` but not `…/slots/0/ckpt`. The filter is applied to directories too and prunes the
    whole subtree (`securetar/__init__.py:1876`), so matching the directory is sufficient. Note the
    add-on's `/data` contains `options.json` *and* a `boinc/` subdirectory, so patterns need that
    prefix.

- [x] **`watchdog:` — cannot work for `boinc`; not added (decided 2026-08-10).** Supervisor's
  application watchdog is a bare TCP connect to the **container's** IP
  (`check_port`, 0.5s timeout, no read or write). Measured in the devcontainer: the BOINC client
  listens on **`127.0.0.1:31416` only** unless the user enables `allow_remote_gui_rpc` or populates
  `remote_hosts`, so a connect from `hassio_supervisor` to `172.30.33.0:31416` is refused. Declaring
  `watchdog: "tcp://[HOST]:[PORT:31416]"` would therefore fail permanently and, with the Watchdog
  toggle on, restart the add-on repeatedly. `config.yaml` is static and cannot depend on an option,
  so there is no way to declare it conditionally.
  **Partly changed by 3.15.0:** `homeassistant` is now always in `remote_hosts.cfg`, so the client
  listens on its container address and a bare connect from Supervisor would complete. It still fails
  for a user who sets an empty password, which keeps that entry out, and the "hung but alive" point
  below still applies, so the decision stands.
  Also worth separating, because the original write-up conflated them: **the container watchdog
  already covers a dead client** — `watchdog_container` (`supervisor/apps/app.py:1844-1858`) reacts
  to `FAILED`/`STOPPED`/`UNHEALTHY` with no `watchdog:` key at all, and since 3.8.0 a client that
  dies produces a non-zero exit. What the key would have added is detection of a client that is
  *hung but alive*, and a plain TCP connect would not catch that anyway: a listening socket whose
  owner is stopped still completes handshakes from the kernel backlog.
  `boinctui` **is** reachable (`172.30.33.1:7681` accepts), so a watchdog there would work — but it
  was dropped with the rest: `ttyd` hanging is rare, and shipping half the item was not worth a
  release. If `boinc` ever needs a real one, the shape is a small health listener in the operator,
  bound to all interfaces, answering only when `boinccmd --get_state` succeeds — which checks that
  BOINC actually responds rather than that a socket is open.
  Restart behaviour, for whoever picks this up: `_restart_after_problem` is rate-limited to
  10 calls per 30 minutes (`supervisor/apps/const.py:41-44`), the probe is skipped while the add-on
  is starting (`supervisor/misc/tasks.py:344`), and the Watchdog toggle is off by default.

## Shipped in `boinc` 3.8.0

- [x] **A user-supplied `global_prefs_override.xml` was overwritten on every start** — the symlink
  branch fell through to the generation code, writing *through* the symlink it had just created.
  Fixed with an early `return`, plus a test asserting the file's content, not just the symlink.
- [x] **An account manager attached from `boinctui` was silently detached on the next restart.**
  Unset options now mean "not a field the operator owns": it logs and leaves it alone. Follow-up
  still open: **there is no way to express "detach it" through the options** — `boinc/DOCS.md`
  documents `boinccmd --acct_mgr detach` as the manual route, but an explicit gate (empty string, or
  `manage_account_manager: bool`) would be better.
- [x] **The operator always exited 0, even when startup failed.** Now `sys.exit(1)` when
  `configure_boinc_projects` fails, and the client's own exit code is propagated when positive (a
  negative code means it was signaled, which is how both a Supervisor stop and `--exit-immediately`
  end — still 0).
- [x] **Secrets were logged in plaintext at DEBUG.** New `operator/redact.py` replaces
  `gui_rpc_password` and `account_manager_password` with `***` before the dump. CI runs the image at
  DEBUG, so every build's public log used to contain the sample password.
- [x] **`boinc/translations/es.yaml` was entirely non-functional** — the *structural* keys were
  translated too (`configuración:`/`nombre:`/`descripción:`/`red:`), so Supervisor found no
  `configuration:` block and silently fell back to English. Only values are translatable.
- [x] **`build.yaml`'s `build_from` was rejected by Supervisor**, which fell back to its Alpine base
  and broke building from source. The bare `debian:13.x-slim` form fails Supervisor's `owner/name`
  regex; all add-ons now pin `docker.io/library/debian:...`.

## Shipped in `boinc` 3.8.1

- [x] **Generated `global_prefs_override.xml` was a full overwrite, wiping preferences set from
  `boinctui`.** Replaced with a three-way merge against the operator's own last-applied state
  (`.managed_global_prefs.json`, the `kubectl apply` pattern). Per managed key: option set → write;
  option unset **and the operator wrote it last run** → remove; option unset and never written by
  the operator → leave alone.
  **Provenance cannot live in the XML**, verified in BOINC's source: `GLOBAL_PREFS::write_subset`
  (`lib/prefs.cpp`) serializes only masked known fields with no "unparsed" buffer, and
  `handle_set_global_prefs_override` (`client/gui_rpc_server_ops.cpp`) writes the GUI's blob
  verbatim, deleting the file when the blob is empty. Any marker the operator embedded would be
  destroyed by the first edit from `boinctui`. The module also moved from `dict2xml` to
  `xml.etree.ElementTree` so element order and unknown structure survive editing (`cc_config.py`
  still uses `dict2xml`, so the dependency stays).
- [x] **A stale symlink made the operator recreate the file it was meant to read.** `os.path.exists`
  follows symlinks, so a broken one read as missing: the operator then wrote *through* it,
  recreating the user's deleted `/config` file and freezing their preferences forever. Fixed with
  `os.path.lexists` plus an explicit branch dropping a symlink whose target is gone.

## Shipped in `boinc` 3.8.2

- [x] **An unset `gui_rpc_password` wrote an *empty* `gui_rpc_auth.cfg`, disabling BOINC's own
  secure default.** An empty file is not "no authentication", it is *the empty password*. Verified
  end to end against the real image with `allow_remote_gui_rpc: true` from a second container: with
  an empty file, `boinccmd --host <ip> --passwd "" --set_run_mode never` succeeded and the target
  reported `current mode: never`. Run with no operator against an empty data dir, BOINC creates the
  file itself, 0600, with a random 32-character password — so the operator was **removing** a
  protection by creating the file first.
  Now three states: unset → do not create the file, and delete an empty one left by an older version
  (while keeping a password BOINC generated itself, so it does not rotate); explicitly empty → an
  empty file, opting in on purpose; set → written, 0600. Verified against a real Supervisor that the
  states are distinguishable: an unset option arrives as `{}` while `gui_rpc_password: ""` reaches
  `options.json` as an empty string.
  **Two false positives to avoid when re-checking this:** `--get_cc_status` is answered without
  authentication by design, so it "succeeds" against a protected client and proves nothing; and
  `boinccmd` exits 0 on an auth failure, whose message is `Operation failed: authentication error`,
  not the `Authorization failure: -155` that a *wrong* password produces.
  Scope, for context: with the defaults only localhost can connect. The dangerous combination is no
  password *plus* remote RPC — which is exactly the path `boinctui/DOCS.md` walks users through.
- [x] **`gui_rpc_auth.py` imported `logger` from the stdlib `venv` module.** Gone with the rewrite.

## Shipped in `boinc` 3.8.3

- [x] **`start_hour`/`end_hour` were documented as a pair but nothing enforced it**, and setting one
  alone silently created a different schedule: BOINC fills the missing one with its default of
  midnight, so `start_hour: 22:00` alone means "compute 22:00 → 00:00". Verified against a live
  client. Now written as a pair or not at all, matching BOINC Manager
  (`clientgui/DlgAdvPreferences.cpp` sets `mask.start_hour = mask.end_hour = true`, so a half window
  is unreachable from its UI).
  **An equal pair is also ignored**, found while asking what BOINC Manager does: BOINC reads
  `start_hour == end_hour` as *no restriction at all* (`TIME_SPAN::suspended` returns false), so
  `22:00`–`22:00` is the opposite of a schedule, and BOINC Manager rejects it outright with an error
  dialog. Deliberately a warning rather than a startup failure: a soft config mistake should not
  crash-loop the app now that exit codes propagate.
  (BOINC's own time format is `hours + minutes/100`, not decimal — see `convert_time_to_boinc_format`.)

## Shipped in `boinc` 3.8.4

- [x] **A partially configured account manager was silently accepted forever.** Now an error and
  `sys.exit(1)`. This is the one place the official hard-fail pattern fits: the closest precedent in
  `home-assistant/addons` is `zwave_js`, which refuses to start when two keys disagree — *"we are
  unsure which one to use"*. Half an account manager is the same shape: no safe reading, and
  continuing leaves the app looking healthy while contributing to nothing. Contrast 3.8.3, which
  degrades because it *does* have a documented safe reading.
  **Caveat, measured on a running Supervisor: a hard failure is not loud.** The container runs with
  Docker restart policy `no`, so with the Watchdog toggle off — the default — the app just reports
  `state: stopped`, indistinguishable from a stop the user asked for; the only trace is the log line.

## Shipped in `boinc` 3.8.5

- [x] **`--exit-immediately` was parsed with `type=bool`, so any non-empty string was truthy** —
  `--exit-immediately false` evaluated to `True`. Now `action='store_true'`, which removes the
  possibility entirely rather than guarding against it. No live incident; this closed a landmine.
- [x] **`SIGINT` was caught but neither forwarded nor acted on.** All four signals are now forwarded
  identically, verified against BOINC's own source (`client/main.cpp:157-175`): the client treats
  `SIGINT` exactly like `SIGTERM`, a clean checkpointed shutdown, so forwarding is correct and
  idempotent even if something else already delivered it to the process group.
  **The originally recorded symptom was backwards**, measured against a container built before the
  fix: interactive Ctrl-C already worked *by accident*, because the terminal delivers `SIGINT` to the
  whole foreground process group. The real failure was any `SIGINT` reaching *only* the operator —
  `docker kill -s INT`, an orchestrator signalling PID 1 with no pty — where the operator logged the
  signal and did nothing, and the container ran forever.
- [x] **Only the account-manager *host* was compared**, so same-host URL changes were missed. Rather
  than inventing a normalisation, the fix mirrors BOINC's own `canonicalize_master_url`
  (`lib/url.cpp`), which the client already applies before storing (`client/acct_mgr.cpp`) — so what
  `boinccmd --acct_mgr info` reports is already in that form. New module `boinc/operator/url.py`
  (not a private helper, because the `projects:` item needs it). Rules: no scheme, or any scheme
  other than `https`, becomes `http`; repeated slashes collapse; a trailing slash is always
  appended; only the host is lower-cased. Deliberate behaviour changes: same host different path now
  detaches and re-attaches, and correcting `http` → `https` now re-attaches instead of silently
  staying on the old one.
- [x] **A stop during initialization produced a misleading exit 1.** `configure_boinc_projects` now
  runs only if the operator is not stopping and the client is still alive.
- [x] **`main.py` had no test coverage.** New `test/test_main.py`, subprocess-based with fake
  `boinc`/`boinccmd` executables on `PATH`, covering `--exit-immediately`, `SIGINT`/`SIGTERM`
  forwarding, the client exiting non-zero on its own, and a `SIGTERM` during initialization.

## Shipped in `boinc` 3.9.0

- [x] **The operator only ever wrote the `niu_` ("not in use") CPU limits**, so no limit applied
  while the computer was in use, though `DOCS.md` documented both as unconditional. Confirmed
  against a running client: with `max_ncpus: 75.0`, BOINC reported *"When computer is in use … Use
  at most 100% of the CPU time"*. On a headless HA host "not in use" is the normal state, which is
  why nobody noticed.
  `max_ncpus`/`cpu_usage_limit` now write the unprefixed keys, and two new options
  `max_ncpus_idle`/`cpu_usage_limit_idle` write the `niu_` ones. BOINC itself falls back to the
  in-use pair when the `niu_` ones are unset (`lib/prefs.cpp:398-406`), so an upgrading user who only
  had the two original options keeps the same effective limit in both states. **Migration needed no
  new code**: the `niu_` keys stayed in `MANAGED_PREFERENCES`, so a stale value the operator wrote
  itself falls into the removal branch that has existed since 3.8.1, while one set by the user from
  `boinctui` is untouched.

## Shipped in `boinc` 3.14.0, and its documentation

- [x] **"Computer is in use" means "the first few minutes after the app starts" in this container
  (measured 2026-11-16).** The client logs, once per start, *"Currently BOINC uses legacy idle
  detection methods … <https://github.com/jamescowens/idle_detect>"*, and `DOCS.md` described the
  in-use / not-in-use CPU pairs as if a Home Assistant host had a user at a keyboard.

  Measured against client 8.2.15 in the `boinc` 3.13.0 image under rootless Podman, with
  `run_if_user_active=0` and `idle_time_to_run=1` so the state shows up in `--get_cc_status`. On
  Linux, `user_idle_time()` has only two legacy sources left: the atime of `/dev/tty*`, `/dev/pty*`
  and `/dev/pts/*`, plus XScreenSaver, which this build does not link (`ldd` shows no
  libX11/libXss), so the container's own TTYs are the only signal. The atime of `/dev/pts/ptmx` is
  the container's start time, so the client reports **in use for `idle_time_to_run` minutes after
  every start** (default 3), then **not in use** permanently. Only `podman exec -t`, which creates
  `/dev/pts/0`, flipped it back; on a HA host that means a user running `docker exec -it` into the
  app. So `max_ncpus` / `cpu_usage_limit` govern that start-up window and, through BOINC's fallback,
  everything else unless the `niu_` pair is set. Not verified under Docker on a real HA host, where
  `/dev/tty` is created by runc rather than bind-mounted, though no process in the container opens
  it either way.

  What shipped: 3.14.0 exposes the one check that does work headless, the non-BOINC load threshold,
  as `suspend_cpu_usage` (written to both states, since the in-use one is unobservable). Note that
  8.2.15 counts only user+nice time in that check, so kernel-heavy load such as `yes > /dev/null`
  or a backup's disk writes does not trigger it. `DOCS.md` and both translations now say which
  pair applies in practice, replace the "Full Speed Only When the Computer Is Not in Use" example,
  which described a mode that runs at full speed almost all the time, and tell the user the
  `idle_detect` line is harmless — `idle_detect` is an X11/Wayland helper and nothing can be
  installed on a Home Assistant OS host.

  Still open as an idea, not a bug: tying "in use" to a Home Assistant entity by publishing
  `/dev/shm/idle_detect_shmem` from the operator (two `int64`s: update time, last input time; the
  client trusts it while the update is under 60 s old). Needs `homeassistant_api` and an AppArmor
  write rule.

## Shipped in `boinc` 3.12.0

- [x] **The three disk limits and the work buffer are now options** — `disk_max_used_gb`,
  `disk_max_used_pct`, `disk_min_free_gb`, `work_buf_min_days`, `work_buf_additional_days`. Five
  entries in `MANAGED_PREFERENCES` and five blocks in `build_managed_preferences`; the three-way
  merge from 3.8.1 carried the rest unchanged. What the work turned up:
  - **All three disk limits are exposed, not the pair the old item proposed.** They are independent
    and the client applies the *least* of the three (`CLIENT_STATE::allowed_disk_usage`,
    `client/cs_prefs.cpp`), so shipping two of three would have made the third's absence look like a
    limit that does not exist. `disk_min_free_gb` is also the most useful of them on an HA host: it
    protects the disk rather than capping science data.
  - **Zero is meaningful and is not the same as unset.** The client skips a limit whose value is
    falsy, so `disk_max_used_gb: 0` means *no limit*, while leaving the option out removes the tag
    and restores BOINC's default. Both paths are covered by tests; the docs say so explicitly,
    because "0 = unlimited" reads as "0 = allow nothing" to everyone who has not read the source.
  - **Verified against a running client, since parsing proves nothing** — the client silently drops
    tags it does not know. `boinccmd` cannot dump effective preferences, so the check went over the
    GUI RPC (`get_global_prefs_working`, the reply BOINC Manager reads): all five arrived, and after
    removing four of the five options they came back as exactly the defaults `lib/prefs.cpp` declares
    (`0`, `90`, `0.1`, `0.5`), while the one still set stayed put.
  - **Three existing tests had quietly stopped testing what they were named for.** They used
    `disk_max_used_gb` as the stand-in for "a preference set outside the add-on", which this change
    made managed — they kept passing while asserting something else. Switched to
    `ram_max_used_busy_pct`, with a comment naming the trap for whoever exposes that one next.
  - **Schema note:** `float(0,)` with no upper bound is valid (`RE_SCHEMA_ELEMENT` makes both ends
    optional) and is used for the two GB limits, because a host can have any amount of storage and
    an invented ceiling would only ever be wrong.

## Shipped in `boinc` 3.10.0

- [x] **`projects:` — declare the projects to attach in the add-on options.** New
  `boinc/operator/projects.py` reconciling three sets on every start: `desired` (the option,
  canonicalized through `url.py`), `actual` (`--get_project_status`), and `managed`
  (`.managed_projects.json`, the `kubectl apply` pattern already used for preferences). The
  ownership file has **two** lists, `attached` and `detaching`. Five of the seven constraints
  written up here survived contact; the design notes below are what measurement changed, so the
  same ground is not re-covered:
  - **Credentials: an `account_key` per project, not email + password.** That removes
    `--lookup_account` entirely, and with it two traps found in BOINC 8.2.15: it takes its exit
    code from the *initial* RPC rather than the poll, so a failed lookup prints
    `poll status: can't resolve hostname` and still **exits 0**; and its poll loop has no sleep and
    no break when the poll RPC itself errors, i.e. an infinite busy loop upstream. Success is only
    detectable as `account key: <auth>` on stdout.
  - **Removal is `detach_when_done`, not `nomorework` and not a bare `detach`.** It drains first and
    detaches after, so no completed work is destroyed. Its flag is **not** among the fields
    `--get_project_status` prints, which is the whole reason the state file needs a second list: a
    pending detach is invisible from outside, so a project removed and then re-added would otherwise
    have a detach fire silently days later. Re-adding sends `dont_detach_when_done` **and**
    `allowmorework`; BOINC's source pairs the two, but that pairing was the one thing not verified
    live, so it is asserted explicitly instead of assumed.
  - **There is no retry at all, which took two goes to see.** `--project_attach` is a *local* RPC
    that returns instantly and persists even against an unresolvable host — the client then retries
    the project's own scheduler by itself, indefinitely. So "the project is down" was never the
    operator's problem, which left only "the client is not answering yet" — and *that* window is
    already closed by the initialization loop, since `configure_projects` runs only after
    `boinccmd --get_state` has succeeded. A bounded backoff was written first and then deleted: it
    guarded a case that cannot arise. A failed attach is now a warning naming the projects, retried
    when the app restarts, which is when an options change takes effect anyway.
  - **No background thread either, and nothing polls after startup.** A thread only earns its place
    if the attach can block on the network, and it cannot. The wait loop is now a bare
    `boinc_process.wait()`: in CPython 3.13, `wait()` with no timeout is a blocking `waitpid()`,
    while `wait(timeout=...)` is an explicit busy loop sleeping up to 50 ms — *worse* than the
    `sleep(0.5)` it replaced, and the trap waiting for anyone who reintroduces a periodic wake-up
    here. Measured: the operator sits at `Threads: 1`, `State: S (sleeping)`. The one remaining
    `sleep` is the initialization loop, which stays — see below.
  - **The initialization loop is now bounded, which was the real defect in it.** It had no deadline:
    a client that starts but never answers RPCs left the operator spawning `boinccmd` twice a second
    *forever* while Home Assistant reported the app as started — more polling than the retry loop
    above ever did. Now it gives up after `--initialization-timeout` (300 s by default, generous
    because taking a while normally means a slow host reading a large `client_state.xml`, and
    stopping an app that was merely slow is the worse mistake), stops the client and exits 1 with a
    message about the client rather than about the configuration. The probe also moved *before* the
    first sleep, so a normal start no longer pays the interval for nothing.
  - **Removing that last `sleep` with inotify was evaluated and rejected on price, not on
    impossibility** — which corrects an earlier claim here that no blocking primitive existed. One
    does: BOINC creates a Unix domain socket (`GUI_RPC_FILE`) and `bind()`s + `listen()`s on it
    *before* setting up the TCP socket (`client/gui_rpc_server.cpp`), so there is a filesystem event
    at the exact moment it starts accepting RPCs. What makes it a bad trade: the watch has to be
    armed *before* `Popen` or the file can appear in the gap and block forever; BOINC `unlink()`s a
    stale socket before binding, so a leftover from the previous start would fool a plain existence
    check; a deadline and a confirming `--get_state` would still be needed; and all of that plus a
    new Dockerfile dependency (`python3-watchdog`, or ~40 lines of `ctypes`) buys about three fewer
    `boinccmd` spawns, once per container start.
  - **Reconciliation runs at startup only.** Home Assistant cannot apply an options change without
    restarting the app, so there is nothing new to read afterwards. A periodic check was rejected
    for a second reason: combined with the re-attach behaviour below it would make BOINC Manager's
    detach button useless for any listed project.
  - **A project detached outside the options comes back on the next start**, deliberately and with
    no special-cased log line — it is simply `desired − actual`. Consistent with the operator
    re-asserting its own preference keys on every start. Documented in `DOCS.md`.
  - **The account manager is refused, not merged**: `projects` plus any `account_manager_url` is a
    startup failure, before the client is even launched. Separately, a project reported as
    `attached via Account Manager: yes` is excluded from the diff entirely, which covers a manager
    attached outside the options.
  - **Verified end to end against a real client**, not only in unit tests: attach with URL
    canonicalization, removal → `detach_when_done`, a project attached by hand left untouched, the
    state file self-healing once the client lets a project go, re-add re-attaching, and the account
    manager conflict exiting 1 without starting BOINC.
  - **And against a real Supervisor** (`supervisor.sh`, 2026-08-15), which is the half CI cannot
    see. Supervisor parses the option as `type: schema`, `multiple: true`, with `url` carrying
    `format: url` and `account_key` `format: password`; both translations render; the
    `options: projects: []` default lets a fresh install validate; and **the schema rejects at
    tier 1**, before the container starts, with the message shown in the UI — `expected a URL` for a
    malformed address and `Missing option 'account_key' in projects` for a half-filled entry. The
    runtime conflict then reports **`state: error`**, not the `stopped` the 3.8.4 note predicted;
    that note describes a failure minutes into a run, while this one exits within a second of start,
    so the two are not necessarily in conflict — but a fast hard failure is visibly an error.

- [x] **`boinccmd.py`'s vestigial `while not current_account_manager_read:` loop — removed.** It
  always ran exactly once, since its body either returned or set the flag; probably a retry loop
  that lost its retry. Found next to the `sleep(10)` below.

- [x] **`sleep(10)` between detaching and attaching an account manager — deleted, not shortened.**
  BOINC's `--acct_mgr detach` is `rpc.acct_mgr_rpc("", "", "")`, a single synchronous RPC
  (`client/boinc_cmd.cpp`); only `attach` and `sync` poll, and they do it inside `boinccmd`. So the
  wait was for something that had already happened. It also mattered because of what it exposed:
  `time.sleep()` is *resumed* after a signal handler runs rather than cut short (PEP 475, measured —
  handler at 0.31 s, `sleep(3)` still returning at 3.01 s), so a stop during that window ended in an
  attach against a dead client and a **misleading `exit 1`**. `main.py` now re-checks for a stop
  *after* `configure_boinc_projects` returns, not only before calling it — the same distinction
  3.8.5 drew for a stop during initialization.

## Shipped alongside `boinc` 3.10.0 — repo tooling, not an add-on

- [x] **`supervisor.sh` could not be run twice (2026-08-15).** Three failures, all hit while
  validating the `projects` schema against a real Supervisor:
  - `install <addon>` refused with `App … is already installed`, so every iteration needed a manual
    uninstall. It uninstalls first now — which is also the only way to make Supervisor re-read
    `config.yaml` and `translations/`, since it snapshots them into `apps.json` at install time.
    **That discards the app's `/data`**, so an *upgrade* still has to be tested by bumping the
    version and running `ha apps update` by hand, which is how the 3.9.1 → 3.10.0 check above ran.
  - `up` treated an existing-but-stopped container as running, because `docker inspect` succeeds for
    a stopped one, and then died on the first `docker exec`.
  - After an unclean stop, `supervisor_run` reads a stale `/var/run/docker.pid`, concludes dockerd
    is up, fails to connect and gives up — leaving only `Cannot connect to the Docker daemon` and a
    `SIGTERM` aimed at a pid from the previous boot. `up` now clears that pidfile and starts dockerd
    itself.

  Between them, the recovery that gotcha 6 in `SKILL.md` documents actually works unattended now.

## Shipped in `boinctui` 2.5.0

- [x] **An AppArmor profile for `boinctui`, 6/8 → 8/8, nested and in `complain` like `boincui`'s.**
  - **The old entry here was wrong, and measuring it is what corrected it.** It claimed this add-on
    "is confining an interactive shell … the set of executables reachable is whatever the user
    types", and used that to file it as the harder job. Neither half holds. `ttyd` runs
    `bash -c "HOME=… exec boinctui"`, and that `exec` replaces the shell, so no prompt is ever
    reachable; and the `boinctui` binary contains no `system`, `popen`, `exec*` or `fork` and no
    reference to a shell or `$EDITOR` — checked with a method verified against the same binary,
    which does find `socket`, `connect` and `curses` in it. A traced session confirms it: the set of
    programs ever executed is closed and is six — `bash`, `mkdir`, `chown`, `id`, `ttyd`, `boinctui`.
  - **Nested, unlike `boincui`'s flat profile, because there really are two privilege domains.**
    `run.sh` runs as root and needs exactly three capabilities — `chown` for `chown -R` on the data
    directory (measured: `fchownat(… , 1000, 1000)`), and `setuid`/`setgid` for ttyd's `-u`/`-g`. The
    session ttyd then spawns runs as uid 1000 and needs none, and it is the only part exposed to
    what a BOINC client sends and to what the user does in the browser. It gets a `cx -> session`
    sub-profile with no capability rule at all.
  - **The transition is on `boinctui`, not on `bash`**, because `run.sh` and the session shell are
    the same binary and no rule can tell them apart. Harmless: the shell only ever execs `boinctui`,
    and ttyd has already dropped privileges by then, so the window is one exec long and unprivileged
    anyway — the kernel drops the capabilities at `setuid` regardless of what the profile grants.
  - **`/usr/bin/env` needs its own `x` rule** and omitting it would stop the app before a line of
    `run.sh` ran: the script starts `#!/usr/bin/env bash`, so the kernel execs `env` as the
    interpreter and AppArmor mediates that exec too. Found by reading the trace.
  - **`/usr/share/terminfo/**` is not covered by `abstractions/base`** and ncurses needs it. The pty
    (`/dev/ptmx`, `/dev/pts/*`, `/dev/tty`) needs rules as well.
  - **No rule may name either profile.** `adjust_profile` rewrites only the first line matching
    `^profile `, so a `peer=boinctui` would survive the rename and then point at a profile that does
    not exist. The signal rules are therefore written without a `peer=`. Verified on a running
    Supervisor: the outer profile is stored as `local_boinctui` while the indented `profile session`
    keeps its own name, and both carry the `complain` flag.

## Shipped in `boincui` 1.3.0

- [x] **An AppArmor profile for `boincui`, taking it from 6/8 to 8/8** (measured on a running
  Supervisor before and after: `rating` 6 → 8, `apparmor` `disable` → `profile`). This is the
  tractable third of the three-add-on item still open above, and it was picked first for a reason:
  `boincui` executes no downloaded code and has no shell in its path, so the profile can say
  something strong instead of having to permit everything.
  - **Enabling it is a deletion.** `ATTR_APPARMOR` defaults to true and Supervisor uses
    `apparmor.txt` as the profile whenever the file is present, so `config.yaml` declares neither —
    the add-on linter rejects redeclaring a default.
  - **The profile's own name does not matter.** `install_apparmor` runs `adjust_profile(self.slug,
    …)`, which rewrites the `^profile <name>` line to the slug before `validate_profile` compares
    them; the stored copy reads `profile local_boincui`. Note `get_profile_name` rejects a file with
    two lines matching `^profile `, so a nested sub-profile must stay indented.
  - **Every rule was measured, not guessed.** A `strace -f -e trace=file,network` run of the real
    image against a real BOINC client — startup, a rendered page, an activity change, a clean stop —
    showed **exactly one `execve`** (the interpreter at startup), **not one file opened for
    writing**, and three socket families: AF_INET stream, AF_INET dgram (DNS) and AF_UNIX stream
    (asyncio's self-pipe socketpair). The trace file list is what the rules were written against.
  - **`abstractions/base` covers more than expected**, which is why the profile is short:
    `signal (receive) peer=unconfined` (so Docker's SIGTERM still reaches it and the clean shutdown
    survives), `unix (create)` and `unix peer=(label=@{profile_name})` (asyncio), and
    `/{usr/,}lib{,32,64}/** r` — which is the whole Python stdlib plus flask and waitress. It does
    **not** grant any `network` rule; those come from `abstractions/nameservice`, which is also the
    only reason DNS works. Both abstractions are safe to rely on: the profile is parsed by the
    *host*, and the official `dnsmasq` add-on profile uses `nameservice`, so HA OS ships it.
  - **`/` is stat'd by Python at startup and no abstraction grants it**, so the profile does. Found
    by reading the trace, not by it failing — which is the point, since nothing here could fail.
  - **Music Assistant's profile is an anti-example worth knowing about**: it declares `capability,`
    and `file,`, which grant everything, so it earns the +1 rating while confining nothing. The
    `dnsmasq` one is the honest idiom — permissive outer profile for the s6/bashio layer, real
    confinement in a nested profile around the binary. `boincui` needs neither, because `python3` is
    PID 1 and the outer profile *is* the confinement.
  - **What is verified, and what is not.** Verified: the profile parses under a real
    `apparmor_parser`; Supervisor reads, renames, validates, stores and registers it; the app starts
    and works with it declared. **Not verified: that it confines anything.** The devcontainer reports
    `unsupported: ["apparmor"]`, so `AppArmorControl.available` is false and `docker/app.py` launches
    the container with `apparmor=unconfined` — confirmed on the running container's `SecurityOpt`.
    Docker Desktop's VM has no AppArmor either, and no Linux VM tooling is installed on the dev
    machine. **Enforcement is therefore exercised for the first time on a real HA OS host**, and the
    strace evidence above is what stands in for a `complain`-mode run. If a user ever reports the app
    failing to start after this, that is the first place to look.
  - **1.3.0 ships in `complain` mode and enforces nothing — a deliberate decision, taken knowing the
    cost.** In that mode AppArmor blocks nothing and logs every access that would have been blocked,
    so the rules meet a real kernel for the first time on users' hosts instead of on one developer
    machine, and a rule missing from the profile costs a log line rather than an app that will not
    start. Given that enforcement could not be tested at all locally (see above), that buys far
    broader evidence than any pre-release pass on a single host would have.
    **The cost, measured rather than assumed:** installed in the devcontainer with `complain` set,
    Supervisor still reported **`rating: 8`** and `apparmor: profile`, because the `apparmor` property
    (`apps/model.py`) only asks whether a profile of that name is registered and never looks at its
    mode. So this release shows the maximum security rating while confining nothing — structurally
    the same gap as the Music Assistant profile above, and the `CHANGELOG.md` entry says so in plain
    words rather than letting the shield speak for itself. The flag survives `adjust_profile`, which
    rewrites only the profile name.
    Also worth knowing for the local-testing route, which still works: copy `boincui/` to the
    `addons` share and **comment out `image:`**, or Supervisor pulls the published image and 404s on
    an unreleased version (gotcha 4 in `SKILL.md`).
  - **`apparmor.txt` is deliberately absent from CI's `monitored_files`**, so a change to the profile
    alone triggers no build or version check. The pattern list is matched as an *unanchored bash
    regex* against the whole changed-file string, so adding `apparmor.txt` would also match
    `boinc/apparmor.txt.disable` and demand a `boinc` version bump on release — the exact over-match
    CLAUDE.md warns about. There is no anchor that fixes it (`$` matches the end of the entire
    string, not of one path). Add it once that dead file is deleted; see Housekeeping.

## Shipped in `boinc` 3.11.0

- [x] **`boinc` ships an AppArmor profile, watching before it enforces** — the last of the three, and
  the only one where the rating cannot reward it. `apparmor: false` is gone (replaced by a comment,
  since the linter rejects redeclaring the `true` default), `boinc/apparmor.txt` is loaded by
  Supervisor under the app's slug, and the whole argument lives in that file's comment header rather
  than here.
  - **Nested, and the inner profile is the entire point.** Confirmed from BOINC 8.2.15 source
    (`client/app_start.cpp:1071-1150`): the client chdirs into `slots/N` and calls
    `execv("../../projects/<project>/<binary>")`. The account-based sandbox branch beside it needs a
    `switcher` helper to change user first; this image has none (`find / -name 'switcher*'` finds
    nothing) and lacks the `boinc_master`/`boinc_project` users it wants, and the trace showed no
    setuid, setgid or capset at all. So before this, a binary a project sent us ran as root in the
    container with the Docker socket in reach. The `science` sub-profile now gets a slot directory, its input files and
    a GPU, and grants **no capability, no network, no `/config` and no Docker socket**.
  - **What the trace found** (`strace -ff -e trace=file,network,process,signal`, real image, real
    client, `--pid=host --uts=host`): the set of programs executed is closed — python3, boinc,
    `boinc --detect_gpus` (it re-execs itself so a bad driver cannot take it down), boinccmd,
    `/bin/sh` ×6, docker ×3, stat. **4117 reads of `/proc/<pid>/stat`** and of nothing else under
    `/proc/<pid>/` — that is `host_pid: true` earning its keep, and it grants no view of what host
    processes are actually running. **Every write landed under `/data/boinc`**, not one anywhere
    else. No setuid, setgid, chown, capset, mount or unshare, which is why the profile declares no
    capability at all.
  - **`docker_api` is real, not vestigial.** The client runs `docker --version`,
    `docker compose version` and **`docker run --rm hello-world`** at startup to decide whether it
    can take container-packaged work. The socket is granted to the client and withheld from
    `science`, which turns "does any project actually ship such an app?" into a log line instead of
    a guess.
  - **The rating does not move and never will**, unlike the other two: `docker_api` pins it at 1/8.
    The changelog says so rather than letting an unchanged number read as nothing having happened.
  - **`boinc/apparmor.txt.disable` deleted.** It was s6-overlay template boilerplate for an image
    this add-on is not, doubly inert, and a starting point for nothing.
  - **`apparmor.txt` added to CI's `monitored_files`** (`pr.yaml`, `release.yaml`), which the
    deletion above unblocked: the list is matched as an unanchored regex, so while the `.disable`
    file existed the pattern matched it too and a profile-only change to *any* add-on would have
    dragged `boinc` into the release gate. A profile change now releases its own add-on and only its
    own. `CLAUDE.md`'s over-match example was rewritten around this, since it used to cite the
    deleted path.

## Shipped in `boincui` 1.3.1

- [x] **The 1.3.0 profile could not have been enforced: it granted nothing for the Python
  interpreter's own tree.** Found while writing `boinc/apparmor.txt`, not by a log line, and the
  profile's own comment asserted the opposite — that `abstractions/base` already covered the standard
  library and flask/waitress. It does not: base grants `/{usr/,}lib{,32,64}/**.so*  mr,`, the
  extension modules and nothing else. **Counted on a traced run: of the 326 paths `boincui` opens
  under `/usr/lib`, 9 match that rule and 317 do not** — the standard library's `.pyc` files being
  most of them. Enforced as written, Python could not have imported its own standard library and the
  app would not have started.
  - Fixed with two rules, `/usr/lib/python3*/{,**} mr,` and `/usr/lib/python3/dist-packages/{,**} mr,`
    — the same lines `boinc/apparmor.txt` carries, and the false comment above them is now the
    measurement instead.
  - Nothing changed for a user: the profile is in `complain` mode, so a missing rule blocked nothing.
    That is precisely the risk `complain` exists to absorb, and this is the first time it paid.
  - `boinctui` is unaffected — no Python in it. `boinc` had the rules from the start.
  - Kept out of `boinc` 3.11.0 on purpose: `apparmor.txt` had just joined `monitored_files`, so
    touching that file releases its add-on, and one release should do one thing.

## Shipped in `boincui` 1.4.1

- [x] **`pyboinc` is published as a maintained fork, `aioboinc`, and `boincui` depends on it instead
  of vendoring it.** [`aioboinc` 0.1.0](https://pypi.org/project/aioboinc/) is upstream at its last
  commit (`f8a31de`, 2022-10-16) renamed to its install name, with both of `boincui`'s local patches
  (`close()`, and the `set_*_mode()` duration fix) plus the reply check no longer being an `assert`
  that `python -O` would drop. Licence metadata (`License-Expression: MIT`) is what a future Home
  Assistant core integration needs, since core only accepts `<package>==<version>` from PyPI.
  - **Diffed against the vendored copy before switching**: apart from the rename, typing and style,
    the only behavioural changes are the two patches already carried, the `assert` (it raised the
    same `ConnectionError` before, so `boinc.py`'s error mapping is unchanged) and a `__hash__` on
    `Project`, which `boincui` does not use. The 71 tests pass against it, inside the built image too.
  - **Installed into a venv, not with `--break-system-packages`.** `python3 -m venv
    --system-site-packages --without-pip /opt/boincui/venv` keeps flask/waitress from apt and needs
    no `python3-venv`; Debian's pip installs into it with `--python` and is purged in the same `RUN`
    as the apt packages, so the image still has 5 filesystem layers and grows by ~3 MB. No pip is
    left in the image, and the system `python3` cannot import `aioboinc`.
  - **AppArmor needed no new rule, measured with `strace`** on a `--exit-immediately` run of the
    new image against the same on `main`: one `execve` (the venv's `bin/python3`, a symlink AppArmor
    resolves to `/usr/bin/python3*`), everything new under `/opt/boincui/**`, and no path outside
    `/opt` that `main` did not already touch. Only the comments changed.
  - Dependabot now watches `boincui/server/requirements.txt`, and the CI test job installs from it,
    so the tests run against the pinned version rather than whatever pip picks.
  - The original item listed offering upstream to take over maintenance as a courtesy; whether that
    happened is not recorded here. `aioboinc`'s `Upstream` project URL points at `nielstron/pyboinc`.
  - Not verified on this change: an activity change against a real BOINC client. The wire format is
    asserted by `test_should_send_exactly_the_request_the_client_expects`, and the library code
    that builds it is unchanged from the vendored copy, which was verified that way.

## Shipped as `boincui`, 0.1.0 → 1.0.0

- [x] **"Graphical web UI" — built, and most of its design questions are now answered rather than
  open.** The item used to be the largest in this file; what it planned, `boincui` does. Kept
  condensed because the reasoning still guides the remaining items above, and the full argument with
  its evidence lives in `boincui/DEVELOPMENT.md`:
  - **Ingress compatibility decided build-over-wrap.** Served under `/api/hassio_ingress/<token>/`
    with a token generated at install time and never passed on, so every emitted URL — `href`,
    `action` *and* `Location` — must be relative. Server-rendered Flask, no SPA, no `url_for`;
    `test_app.py` and `smoke.sh` both assert it. The "evaluate an existing web UI first" experiment
    was never run: writing the page cost less than auditing a third-party SPA for baked-in absolute
    asset paths.
  - **`boinccmd` was rejected as a backend, as predicted** — one process spawn per call against
    human-readable text. `boincui` speaks GUI RPC over TCP 31416 through `nielstron/pyboinc`, which
    also settles the separate "pick a library rather than writing one" item: `boinc-client`
    (synchronous, no licence metadata) lost to it (MIT, asyncio, already used by SpuelMett's
    integration). Vendored at first because it was never published to PyPI; replaced in `boincui`
    1.4.1 by our published fork `aioboinc` — see "Shipped in `boincui` 1.4.1".
  - **Host + credential storage went to add-on options**, the declarative fork: visible, backed up,
    validated by Supervisor, and one writer instead of two. A list of dicts cannot be optional, hence
    `options: clients: []`.
  - **Partial failure is handled by construction**, not by a retry policy: a background refresher
    polls on its own thread and views only read its snapshot, so a machine that is switched off costs
    a log line and a per-machine error state instead of a stalled page.
  - **"Query" and "configure" remain two products.** `boincui` is the configure half through ingress;
    the query half — HA entities, history, automations — is still unbuilt and still best served by
    linking SpuelMett's integration.

- [x] **`boincui`'s deprecated single-client options removed — in 1.0.0, not 0.6.0.** Held back from
  0.5.0 because they had been deprecated for a single released version and Supervisor **silently
  discards options that disappear from the schema**. Brought forward to 1.0.0 rather than pushed
  further out, because that release also drops `stage: experimental`: once an add-on is stable,
  removing an option from its schema is a breaking change that would call for a 2.0, so 1.0 was the
  last cheap moment. The landing is soft — an unmigrated install starts with no machines and the page
  says exactly that — and the `CHANGELOG.md` entry warns before the update. Both paths were exercised
  against a real Supervisor: a migrated install is untouched, and Supervisor keeps the removed keys
  in its own `apps.json` rather than destroying them.
