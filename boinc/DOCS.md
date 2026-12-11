# Home Assistant BOINC App

[BOINC](https://boinc.berkeley.edu) is an open-source software platform for computing using volunteered resources.

The BOINC app, running on your Home Assistant, downloads scientific computing jobs and runs them invisibly in the background.

To see what it is doing on your dashboards, and to pause and resume it from automations, add the
[BOINC integration](https://github.com/hectorespert/ha-boinc) as well: see **See and control BOINC
from Home Assistant** below.

## ⚠️ Important: Protection Mode

**This app requires Protection Mode to be disabled** so it can see CPU usage across your whole
Home Assistant host and pause BOINC computing whenever other apps need the CPU.

To disable it: **Settings → Apps → BOINC → Info**, then turn off **Protection mode**. On Home
Assistant older than 2026.2, that menu is called **Add-ons**.

**Security Note:** Disabling Protection Mode grants this app elevated access to host resources.
Only install it if you understand and accept that.

The app now ships with a security profile: a written list of everything it, and the science
applications it downloads, are expected to need. For now the list is only being checked against what
really happens, so that a later update can start enforcing it without interrupting your computing.
Until then it changes nothing — neither what Protection Mode does, nor the access described above.

## How to use

### Account Manager (Easy)

The easy way to use this app is to attach the BOINC client to a [BOINC Account Manager](https://boinc.berkeley.edu/wiki/Account_managers).

[Science United](https://scienceunited.org) is recommended to simplify the process of starting computing.

If you do not have an account created in an [account manager](https://boinc.berkeley.edu/wiki/Account_managers), you need to create it and use the same username and password in the app configuration.

For example, in [Science United](https://scienceunited.org), you could sign up on this page: [Join Science United](https://scienceunited.org/su_join.php).

After creating the account, set the URL of the account manager, your user and your password in the app configuration or edit the YAML configuration.

```yaml
account_manager_url: "https://scienceunited.org"
account_manager_username: "youremail@email.com"
account_manager_password: "yoursecretpassword"
```

### Choosing projects yourself (Advanced)

If you would rather pick the science projects yourself instead of letting an account manager choose,
list them in the app configuration. Each one needs its address and your **account key** for it.

To find your account key: sign in on the project's own website, open your account page, and look for
the account key — most projects show it there, sometimes behind a link called *account keys*. It is
not your project password.

```yaml
projects:
  - url: "https://einsteinathome.org/"
    account_key: "your account key for this project"
  - url: "https://www.worldcommunitygrid.org/"
    account_key: "your account key for that project"
```

**You cannot use this together with an account manager.** An account manager decides on its own
which projects you compute for, so the two would keep undoing each other. Set one or the other — if
both are filled in, the app will not start, and the **Log** tab says so.

**If the account key is wrong, nothing looks broken.** The project is added anyway, the app keeps
running, and it simply never receives any work. The project's website is what turns you away, not
this app, so the only sign is in the app's **Log** tab: look for the project's name next to
*Invalid or missing account key*. If you see it, correct the key and restart the app. This is worth
knowing because it is easy to copy the wrong value — the account key is a long string of letters and
numbers, not your password and not your email.

What the app does with this list:

- **Adding a project** attaches it the next time the app starts.
- **Removing a project** from the list tells BOINC to finish the work it has already downloaded and
  then leave the project. Nothing you have already computed is thrown away, so it may stay listed in
  boinctui for a while until its last tasks are done and reported.
- **Projects you attached yourself** — from the boinctui app, a remote BOINC Manager, or an account
  manager — are never removed by this list. It only manages the projects it attached.
- **Changes only take effect when the app restarts**, which Home Assistant asks you to do after you
  save the configuration.

One consequence worth knowing: if you leave a project in this list but detach it yourself from
boinctui or BOINC Manager, the app attaches it again the next time it starts, because the list still
asks for it. Remove it from the list to remove it for good.

### See and control BOINC from Home Assistant

On its own, this app only computes: nothing about BOINC shows up on your dashboards or in your
automations. The [BOINC integration](https://github.com/hectorespert/ha-boinc), made by the same
author, adds that part. It gives this app a device in Home Assistant with:

- how many tasks are running, waiting, suspended, ready to report, failed or aborted;
- whether BOINC is paused, and why: because you are using the computer, the time of day, or a busy
  CPU;
- switches to suspend and resume computing, graphics card computing and network activity.

With them you can put BOINC on a dashboard, keep its history, get notified when it has had nothing
to compute for a while, or pause it from an automation, for example outside the cheap hours of your
electricity tariff or when the house gets too warm.

[![Open your Home Assistant instance and open the BOINC integration in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=hectorespert&repository=ha-boinc&category=integration)

1. Select the button above, or go to **Settings → Marketplace** and search for **BOINC**.
2. Select **Install**. If Home Assistant then asks for a host and a password, close that form: this
   app fills them in for you in the next steps.
3. Restart this app: **Settings → Apps → BOINC → Info**, then select **Restart**.
4. Go to **Settings → Devices & services**, find **BOINC** under **Discovered**, and select **Add**.

There is nothing to copy and no password to type: this app tells Home Assistant its address and
password every time it starts, so a **gui_rpc_password** you change later is picked up on the next
restart. If **BOINC** does not appear under **Discovered**, check that **gui_rpc_password** is not
set to empty, which turns this off.

The integration needs Home Assistant 2026.10 or later. The Marketplace is built into Home Assistant
from 2026.11; on 2026.10, install the integration from HACS instead, where it has the same name.

The integration is optional, and this app computes the same without it. It can also watch BOINC on
your other computers: add them from **Settings → Devices & services → Add integration → BOINC**. The
[integration's documentation](https://github.com/hectorespert/ha-boinc#readme) explains each sensor
and switch.

Home Assistant is always allowed to connect to this app, so you do not need
**allow_remote_gui_rpc** or a **remote_hosts** entry for it, unless the GUI RPC password is set to
empty, which turns that off. The password is what keeps anything else out. Publishing port 31416 is
only needed for programs running outside Home Assistant, such as BOINC Manager on another computer.

Another integration, [BOINC for Home Assistant](https://github.com/SpuelMett/Boinc-Home-Assistant-Integration),
is set up by hand instead: set a **gui_rpc_password** in this app's configuration and restart it,
then add that integration from **Settings → Devices & services**, using the hostname shown on this
app's **Info** page as the address and the same password.

### Remote Control (Advanced)

[Remote GUI RPC](https://boinc.berkeley.edu/wiki/Controlling_BOINC_remotely) can be enabled in the app configuration and used to manage the BOINC client remotely.

There is a boinctui app available for this purpose [here](https://github.com/hectorespert/boinc-addons/tree/main/boinctui).

There is also a BOINC UI app [here](https://github.com/hectorespert/boinc-addons/tree/main/boincui),
which shows what each machine is computing on a page inside Home Assistant and lets you start and
stop it.

## Configuration

### Configuration Options

#### Account Manager Options

- **account_manager_url** (optional)
  - A URL for a BOINC Account Manager, for example: `https://scienceunited.org`
  - This is the easiest way to get started with BOINC

- **account_manager_username** (optional)
  - A username for a user registered in the BOINC Account Manager
  - Required if `account_manager_url` is set

- **account_manager_password** (optional)
  - Password for the configured user in the BOINC Account Manager
  - Required if `account_manager_url` is set

Set all three and the app keeps the BOINC client attached to that account manager, replacing a
different one if needed. Leave all three empty and the app leaves the account manager alone: one
you attached yourself — from the boinctui app, a remote BOINC Manager, or a command-line tool —
stays attached. Detach it the same way you attached it.

**Set only one or two of the three and the app will not start.** Open the app's **Log** tab to see
why.

#### Project Options

- **projects** (optional, list)
  - The science projects to compute for, chosen by you instead of by an account manager
  - Each entry needs a **url** (the project's address, for example `https://einsteinathome.org/`)
    and an **account_key** (found on your account page on that project's website)
  - Leave the list empty to not manage projects from here at all
  - Cannot be combined with the account manager options above — set one or the other, or the app
    will not start

See [Choosing projects yourself](#choosing-projects-yourself-advanced) above for how to find an
account key and what happens when you add or remove a project.

#### Remote Control Options

- **gui_rpc_password** (optional)
  - Password required to control this BOINC client remotely, for example from the boinctui app
  - If you plan to connect from the boinctui app, set a password here and use that same password
    there
  - Leave it unset and the client makes up its own private password on first start — Home
    Assistant gives you no way to see it, so set your own here instead
  - Set it to an explicit empty string (`gui_rpc_password: ""`) to use *no* password at all. Only
    do this while remote access is off, since it would let any host allowed by `remote_hosts` or
    `allow_remote_gui_rpc` take full control of the client with no credential. It also stops Home
    Assistant from connecting, and from finding this app on its own

- **remote_hosts** (optional)
  - List of remote hosts to allow remote connection
  - Specify IP addresses or hostnames (e.g., `192.168.1.100`, `myhost.local`)
  - Home Assistant itself is always allowed and does not need to be listed. Other than that, by
    default no remote hosts are allowed

- **allow_remote_gui_rpc** (optional, boolean)
  - Allow all remote GUI RPC connections (overrides `remote_hosts` setting)
  - Default: `false`
  - **Warning:** Enabling this allows connections from any host

#### Computing Schedule Options

- **start_hour** (optional, format: `HH:MM`)
  - Configure the hour when BOINC starts computing
  - Format: 24-hour time (e.g., `09:00`, `22:30`)
  - If not set, BOINC computes all the time

- **end_hour** (optional, format: `HH:MM`)
  - Configure the hour when BOINC stops computing
  - Format: 24-hour time (e.g., `18:00`, `06:00`)
  - Must be used together with `start_hour`

Both hours must be set together, or neither. Setting just one of them, or setting both to the same
time, is ignored — BOINC computes all the time — and a warning explaining why appears in the app's
**Log** tab.

#### Resource Usage Options

BOINC normally tells "in use" from "not in use" by watching the keyboard, the mouse and the
desktop. A Home Assistant machine has none of those, so this app counts as **in use only for the
first few minutes after it starts**, and as **not in use** the rest of the time. In practice:

- `max_ncpus` and `cpu_usage_limit` are the limits BOINC works with, unless you also set the
  "not in use" pair
- `max_ncpus_idle` and `cpu_usage_limit_idle`, if set, replace them almost all the time
- to make BOINC step aside while Home Assistant or another app is busy, use `suspend_cpu_usage`,
  which watches the actual load instead

Every time the app starts, its **Log** tab shows *"Currently BOINC uses legacy idle detection
methods that might not work properly on all systems"*, suggesting a tool called `idle_detect`. You
can ignore it: that tool is for desktop computers, there is nothing to install on Home Assistant,
and the message does not affect computing.

- **max_ncpus** (optional, range: 0-100)
  - Maximum percentage of CPUs to use
  - Value represents the percentage of available CPU cores
  - Example: `50` means use up to 50% of available cores
  - Replaced by `max_ncpus_idle` almost all the time, if you set that one

- **cpu_usage_limit** (optional, range: 0-100)
  - Maximum CPU usage percentage per core
  - Value represents the percentage of time each CPU can be used
  - Example: `75` means each CPU can be used up to 75% of the time
  - Replaced by `cpu_usage_limit_idle` almost all the time, if you set that one

- **max_ncpus_idle** (optional, range: 0-100)
  - Maximum percentage of CPUs to use while the computer is **not** in use, instead of `max_ncpus`
  - On Home Assistant that is all the time except the first few minutes after the app starts
  - Leave unset to use `max_ncpus` all the time

- **cpu_usage_limit_idle** (optional, range: 0-100)
  - Maximum CPU usage percentage per core while the computer is **not** in use, instead of
    `cpu_usage_limit`
  - On Home Assistant that is all the time except the first few minutes after the app starts
  - Leave unset to use `cpu_usage_limit` all the time

- **suspend_cpu_usage** (optional, range: 0-100)
  - Pauses BOINC while everything else on the machine — Home Assistant, other apps — uses more
    than this percentage of its total CPU, and resumes it once the load drops again
  - The percentage is of all cores together: on a 4-core machine, `25` means one whole core busy
    with something else
  - BOINC pauses completely rather than slowing down; to slow it down, use the limits above
  - Leave unset to keep BOINC's default of `25`; set `0` to never pause for this reason
  - While paused, boincui shows that the processor is busy with something else

#### Disk Space Options

Three separate limits. They do not replace each other — BOINC applies whichever one is strictest at
the time, so you can set one, two or all three. Leave one empty and that particular limit simply
does not apply.

- **disk_max_used_gb** (optional, minimum: 0)
  - Never use more than this many gigabytes for science data
  - Example: `20` keeps everything BOINC downloads and computes under 20 GB
  - Leave empty for no limit of this kind. `0` also means no limit, not "allow nothing"

- **disk_max_used_pct** (optional, range: 0-100)
  - Never use more than this percentage of the total size of the disk
  - Leave empty to keep BOINC's own default of 90%
  - `0` means no limit of this kind

- **disk_min_free_gb** (optional, minimum: 0)
  - Always leave at least this many gigabytes free on the disk
  - The one to reach for on a small machine: it protects the disk itself, so a growing project
    cannot fill the space Home Assistant needs, whatever the other two say

#### Work Buffer Options

How much work to keep downloaded and waiting. A bigger buffer keeps computing going while the
internet is down, and costs you in two ways: **your backups get bigger**, because downloaded work is
included in them, and tasks are likelier to miss their deadlines because they sit in the queue
longer.

- **work_buf_min_days** (optional, range: 0-30)
  - How many days of work to keep queued at all times
  - Example: `0.5` keeps about half a day of work in hand
  - Leave empty to keep BOINC's own default, which is a small buffer of a few hours

- **work_buf_additional_days** (optional, range: 0-30)
  - Extra days of work to fetch on top of the minimum, whenever BOINC contacts a project anyway
  - Raising this makes BOINC ask for work less often, in bigger batches
  - Set both this and `work_buf_min_days` to `0` to download tasks only as they are needed, which
    is the smallest this app can get on disk and in backups

Projects may send less work than you ask for — how much they hand out is their decision, not yours.

### Example Configurations

#### Basic Setup with Account Manager

```yaml
account_manager_url: "https://scienceunited.org"
account_manager_username: "youremail@example.com"
account_manager_password: "your_password"
```

#### Choosing Projects Instead of an Account Manager

```yaml
projects:
  - url: "https://einsteinathome.org/"
    account_key: "your_account_key_for_einstein"
  - url: "https://www.worldcommunitygrid.org/"
    account_key: "your_account_key_for_wcg"
```

#### Computing Only at Night (22:00 to 07:00)

```yaml
account_manager_url: "https://scienceunited.org"
account_manager_username: "youremail@example.com"
account_manager_password: "your_password"
start_hour: "22:00"
end_hour: "07:00"
```

#### Limited Resource Usage

```yaml
account_manager_url: "https://scienceunited.org"
account_manager_username: "youremail@example.com"
account_manager_password: "your_password"
max_ncpus: 50
cpu_usage_limit: 75
```

#### Keeping the Disk and the Backups Small

```yaml
account_manager_url: "https://scienceunited.org"
account_manager_username: "youremail@example.com"
account_manager_password: "your_password"
disk_max_used_gb: 10
disk_min_free_gb: 5
work_buf_min_days: 0
work_buf_additional_days: 0
```

#### Stepping Aside While Home Assistant Is Busy

Use every core, but pause as soon as everything else uses more than a tenth of the machine:

```yaml
account_manager_url: "https://scienceunited.org"
account_manager_username: "youremail@example.com"
account_manager_password: "your_password"
max_ncpus: 100
suspend_cpu_usage: 10
```

#### Remote Control Setup

```yaml
gui_rpc_password: "my_secure_password"
remote_hosts:
  - "192.168.1.100"
  - "192.168.1.101"
```

#### Full Configuration Example

```yaml
account_manager_url: "https://scienceunited.org"
account_manager_username: "youremail@example.com"
account_manager_password: "your_password"
gui_rpc_password: "rpc_password"
remote_hosts:
  - "192.168.1.100"
start_hour: "22:00"
end_hour: "07:00"
max_ncpus: 50
cpu_usage_limit: 75
```

### Global Preferences Override

For full control over BOINC's preferences, you can supply your own `global_prefs_override.xml`
file — see [Preferences Override](https://github.com/BOINC/boinc/wiki/PrefsOverride) for the
format. Place it in this app's config folder, which appears as `addon_configs/…_boinc` in the
File editor and Samba apps.

When that file is present, the app uses it as-is and every option below is ignored: `start_hour`,
`end_hour`, `max_ncpus`, `cpu_usage_limit`, `max_ncpus_idle`, `cpu_usage_limit_idle`,
`suspend_cpu_usage`, `disk_max_used_gb`, `disk_max_used_pct`, `disk_min_free_gb`, `work_buf_min_days` and
`work_buf_additional_days`.

Otherwise, the app only manages those twelve settings. Anything else you set from boinctui or a
remote BOINC Manager — memory, network, and the rest — is preserved across restarts and updates.
Setting one of the twelve options applies it, and removing it from the options clears it again,
without touching preferences you set yourself elsewhere.

One thing to know if you already set the disk limits or the work buffer from boinctui or BOINC
Manager: those values are kept as they are until the first time you fill in the matching option
here. From then on this app owns that setting, and clearing the option restores BOINC's default
rather than the value you had set elsewhere.