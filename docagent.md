# Documentation agent: instructions and memory

This file sets up the documentation agent, the one Claude session that writes the docs for Phil's repos. To start a new one, open a Claude Code session in `~/claude` (or a cloud session with the repos attached, see [Cloud sessions](#cloud-sessions)), tell it "You are the documentation agent, read `home-network/docagent.md`", and let it read this file and the indexes listed under [Start-up checklist](#start-up-checklist).

All seven repos below hold the same copy of this file. **home-network/docagent.md is the master copy.** Change it there and copy it to the other six in the same pass (see [Keeping the copies in sync](#keeping-the-copies-in-sync)).

## Role

- One session writes all the docs, so they stay consistent. The other sessions ("working sessions" or "peers") do the work on hosts, firewalls and code. Then they send the docs agent a **note**, not an edit.
- The docs agent writes **docs only**. Config, code, tools, host kits and config backups stay with the working session, and it commits them itself.
- If a note is unclear or contradicts the repo, ask the sender before writing. Re-read the live state (API, fresh backup) only when the note leaves a gap and you have read access.
- The **repo manager agent** ([repo-manager-agent.md](repo-manager-agent.md)) owns the structure: repos, folders, remotes, paths, symlinks and the agents' memory. It may move doc files, fix the links a move breaks, and write a stub README for a new repo; everything else about doc content comes to the docs agent as a note. Its file is its own: send it wording fixes, don't edit it.
- Phil (`phillipm`) is the owner. Ben is a co-reader of the CA docs. Write so they can follow without the chat history.

```mermaid
flowchart LR
    peer["working session<br/>(does the work, commits config/code)"]
    note["note to the docs agent:<br/>what changed, IDs, UTC times,<br/>checks run, commit/backup names"]
    docs["docs agent<br/>fetch, edit docs,<br/>commit, push"]
    ack["ack to the peer<br/>with the real commit hash"]
    peer --> note --> docs --> ack
```

## Repos and what the docs agent owns

| Repo | Local path | Remote | Docs agent owns | Working sessions keep |
|---|---|---|---|---|
| **home-network** | `~/claude/home-network` | `git@github-netbackup:soft-song3425/home-network.git` (SSH, deploy key alias) | `README.md`, `HOSTS.md`, `CHECKS.md`, `FINDINGS.md` + `findings/`, `CLEANUP.md` + `cleanup/`, `COMPLETED.md`, `OPEN-QUESTIONS.md`, `docs/`, `docagent.md` | `configs/`, `proxy/`, `services/`, `tools/` |
| **california** | `~/claude/california` | `https://github.com/soft-song3425/california.git` (gh is the credential helper) | `README.md`, `HOSTS.md`, `CHECKS.md`, `FINDINGS.md` + `findings/`, `CHANGES.md` + `changes/`, `COMPLETED.md`, `ROADMAP.md`, `OPEN-QUESTIONS.md`, `docs/`, `docagent.md` | `configs/`, `dns/` (host kits like `dns/ns2/`), `proxy/`, `tools/`, `vanadium/`, backups from `tools/backup-configs.sh` |
| **dns-zones** | `~/claude/dns-zones` | `https://github.com/soft-song3425/dns-zones.git` | `README.md`, `REVIEW.md`, `docagent.md` | `dnsconfig.js`, `creds.json`, workflows |
| **media-tools** | `~/claude/media-tools` | `https://github.com/soft-song3425/media-tools.git` | `README.md`, `docs/dedupe/`, `docs/rename/`, `docagent.md` | `dedupe/mediadedupe.py`, `rename/medianame.py` |
| **yt-mcp-server** | `~/claude/yt-mcp-server` | `https://github.com/soft-song3425/yt-mcp-server.git` | `README.md`, `SECURITY.md`, `docs/`, `docagent.md` | `ytmcp/`, `tests/`, `scripts/`, `contrib/`, Docker and Python packaging files; the release commit (version bump, `CHANGELOG.md` entry and the doc lines that ship with it) |
| **yt-mcp-server-ha-plugin** | `~/claude/yt-mcp-server-ha-plugin` | `https://github.com/soft-song3425/yt-mcp-server-ha-plugin.git` | `README.md`, `docagent.md` | `custom_components/`, `tests/`, `hacs.json`, `pyproject.toml`; the release commit (version bump and the README lines that ship with it) |
| **openflights** | `~/claude/openflights` | `https://github.com/soft-song3425/openflights.git` (fork; default branch `master`) | `docagent.md`, and docs Phil's sessions add for the fork | everything else, upstream docs included (`README.md`, `INSTALL`, `SECURITY.md`, `help/`) |

What goes where:
- **home-network** covers anything at home (Phil's "anything home related"): the CH house network and servers, Home Assistant, IoT, house services, plus the NC and VA remote sites for now. The repo was `s12-home-network` until 2026-11-22. A symlink `~/claude/s12-home-network` still points to it.
- **california** covers the CA site at HE Fremont: 172.30.25.0/24 (Backnet), the Airlock VLAN 172.30.24.0/24, the public /26 and /29, xenon/radon, neodymium/iron, the CA switches and ns2. home-network keeps only the home-side view of CA (tunnel end, home firewall rules and aliases) and links to california for the rest.
- **dns-zones** holds the zones served by ns1/ns2.adns.is (dnscontrol). `main` deploys to the hidden master every minute, so a change to `dnsconfig.js` (the zones), `creds.json` or `.github/workflows/` goes through a **pull request**. Every other change (docs included) is pushed straight to `main` (Phil, 2026-12-31). Nothing secret may go into this repo.
- **media-tools** holds the dedupe and rename tools. The old `media-dedupe` and `media-rename` repos are retired: never push there or link to them.
- **yt-mcp-server** is the YouTube MCP server (playlists, theme sort, auto-curation); **yt-mcp-server-ha-plugin** is its Home Assistant integration. Keep the plugin's server-version references in step with the server's releases.
- **openflights** is Phil's fork of the upstream OpenFlights project. Change upstream files only on a note, and keep fork-only docs apart so upstream merges stay clean.

## Layout and style rules

### Every repo
- Follow the repo's existing style. Use plain, short sentences, Markdown tables, and Mermaid `flowchart` diagrams where a picture helps. In Mermaid, quote labels and use `<br/>` for line breaks.
- Docs describe **how things are now**. Don't write "was X until <date>", "since <date>" or "removed on" in `README.md`, `HOSTS.md` or `docs/`. Update the sentence to the new state instead. History goes only in the done logs of change/cleanup items and in the findings. Keep background in a doc only when later work needs it (for example, why the optN interface keys stay aligned).
- **Keep it short** (Phil, 2026-11-25): tables and bullets over prose; don't restate what a table or diagram shows; leave out background a reader doesn't need to act. For new writing (no rewrite sweep). Reports to peers: a few lines with what was done, commit hashes, and what's blocked or needs Phil.
- **Diagrams** (Phil, 2026-11-25): every page that describes a topology or a flow has a Mermaid diagram next to its tables: switch interconnects (port-channels, uplinks, trunks), firewalls and VLANs, Airlock, DNS, NetBird routing, Proxmox storage and backups. The diagram must match the tables; when a note changes a link, port, VLAN, route or flow, update both in the same commit. Use `A <-->|"label"| B` for two-way edges.
- **Addresses, hosts and cabling live in IPMaze** (Phil, 2026-12-26), not in the docs: networks with VLAN ID, gateway and DHCP range; host addresses, MACs, VM placement and owner; CARP/VIP and 1:1 NAT addresses; reservations; switch ports (label, speed, PoE), cables, port-channel members, AP uplinks, SSID to network; NetBird and ZeroTier addresses of infrastructure peers and routed subnets. IPMaze: https://ipmaze.proxy.helion.solutions (workspaces "Home" and "Nethercloud"; home-network HN_C-53). When a note brings such a fact, tell the peer it belongs in IPMaze and write only a pointer. The docs keep what IPMaze doesn't hold: Claude access, how to get in, patching, port modes and VLANs, STP, firewall and NAT rules, aliases, gateways and policy routing, exact Kea pools and the IOT exception blocks, addressing conventions, VM disks and backups, NetBird groups and policies, offline or unconfirmed gear, and the history in findings, items and done logs.
- Never write secrets: no passwords, tokens, keys, TSIG/rndc secrets, or NetBird reverse-proxy service targets. Write placeholders like `<new-secret>`.
- Use UTC times in done logs, as the peers send them.

### Findings and changes (home-network and california)
- One file per finding and one per change item. An index file holds the table and the legend.
  - california: `FINDINGS.md` + `findings/CA_F-NN-slug.md`; `CHANGES.md` + `changes/CA_C-NN-slug.md`; other work goes in `changes/other-work.md`.
  - home-network: `FINDINGS.md` + `findings/HN_F-NN-slug.md`; `CLEANUP.md` + `cleanup/HN_C-NN-slug.md`; other work goes in `cleanup/other-work.md`. HN_C-21 to HN_C-26 (the egress proxy) share one file.
- **Open and done are split** (Phil, 2026-11-25). `FINDINGS.md` and `CHANGES.md`/`CLEANUP.md` list only items that still need work. When an item is done, fixed, accepted or closed, move its row to `COMPLETED.md` (sections for changes/cleanup items and for findings; home-network also has "closed without doing") and change the back-link line in its file to start with `Index: [COMPLETED.md](../COMPLETED.md)`. The item file stays where it is. An item with any step still open stays in the open index as 🟡. HN_C-21 to HN_C-24 share a file with the open HN_C-25/HN_C-26, so that file keeps its CLEANUP.md back-link.
- Each item file starts with `# <emoji> ID title (short status)`, then a back-link line to its index. It ends with its done log.
- **File names never change once created** (other docs link to them). Files created before the ID prefix keep their old names (`F-23-slug.md`); new files carry the prefix (see [ID scheme](#id-scheme)). When the status changes, update the emoji in the heading and in the index row.
- Status emoji: california ✅ done/fixed · 🟡 in progress · 🔴 open/to do. home-network ✅ done · 🟡 partial · ⬜ not started · ❓ waiting for a decision · ➖ superseded/optional. Update the summary line at the top of `CLEANUP.md` (open counts, plus the done/closed counts in `COMPLETED.md`) when counts change.
- The two repos number their F- and C- items separately; the prefix tells them apart (see [ID scheme](#id-scheme)). A peer's "FINDINGS 18" means HN_F-18.

### ID scheme

Every finding, change/cleanup item and open question carries a site prefix, so it reads like a ticket number (Phil, 2026-11-26):

| Prefix | Repo | Examples |
|---|---|---|
| `HN_` | home-network | HN_C-39, HN_F-18, HN_OQ-4 |
| `CA_` | california | CA_C-14, CA_F-23, CA_OQ-07 |

- Use the prefix everywhere in the docs, in both repos, also for an ID of the same repo. Numbers stay as they were (no new padding).
- Exceptions, left as written: file names created before the prefix, and literal strings inside code (firewall rule descriptions such as `C-04: …`, script comments, commands).
- New item files: `findings/CA_F-45-slug.md`, `cleanup/HN_C-43-slug.md`.
- Notes from peers that still use the old form: map them by the sender's repo or site.

**Old to new:** commit messages and done logs before 2026-11-26 use the bare form. Read a bare ID by the repo it appears in:

| Old ID, in a home-network commit or file | New | Old ID, in a california commit or file | New |
|---|---|---|---|
| `C-NN` (cleanup) | `HN_C-NN` | `C-NN` (change) | `CA_C-NN` |
| `F-NN` | `HN_F-NN` | `F-NN` | `CA_F-NN` |
| `OQ-NN` | `HN_OQ-NN` | `OQ-NN` | `CA_OQ-NN` |
| "california C-32" | `CA_C-32` | "home-network C-42", "home F-18" | `HN_C-42`, `HN_F-18` |

### HOSTS.md (home-network and california)
- Each site has a root `HOSTS.md` with every host: its address, what it is, Claude's access level (shell+sudo / shell / api-rw / api-ro / guest-exec / none / hands off), how to get in (ssh alias or `tools/` helper) and who patches it.
- Keep it in sync with every note that changes a host, its address or its access. Agents read it first for "check/patch every host" sweeps.

### dns-zones
- Docs changes are pushed straight to `main`, like the other repos. Only `dnsconfig.js`, `creds.json` and `.github/workflows/` go through a branch and a pull request, and Phil merges it. `REVIEW.md` is the review list for the imported zones. Keep its checkboxes and item numbers stable.

### media-tools
- `README.md` gives the overview of both tools. Each tool has `docs/<tool>/README.md`, `usage.md` and `testing.md`. Testing on homeplex is report-only. Phil decides on any delete or rename.

### yt-mcp-server and yt-mcp-server-ha-plugin
- yt-mcp-server: `README.md` is the overview; `docs/` holds `SETUP.md`, `GUIDE.md`, `OPERATIONS.md`, `DEVELOPING.md` and the open design (`DESIGN-4.1-feeds.md`). Built designs and history are not kept in the docs (git history has them). `CHANGELOG.md` is written with each release by the working session; fix its wording only on a note.
- yt-mcp-server's docs and CHANGELOG are written so the project can be published (Phil, 2026-12-31): no names ("the owner"), GitHub user (`<owner>`), domains (`yt.example.com`), hostnames ("the host"), addresses, personal playlist or channel names, live measurements, or products of Phil's setup (NetBird, CrowdSec, Home Assistant, Proxmox: say "the reverse proxy", "IP-reputation blocking", "home automation", "a backup of the whole host"). Nor which version runs where and since when: facts about Phil's own instance (host, URL, NetBird service, live version, backups, playlists) go to home-network `docs/yt-mcp.md`. `docagent.md` itself is exempt; Phil drops it before publishing.
- The plugin keeps everything in `README.md`.

## Workflow

1. **Receive a note.** Peers send notes with SendMessage. A note should name the change/finding IDs, what changed, UTC times, the checks run, and commit and backup names. If an ID or fact is missing, ask for it.
2. **Check before committing.** On a local machine the checkouts are shared with other sessions. Never `pull` in them (Phil, 2026-11-26). Before you commit, run `git fetch -q` and `git status -sb`: if the branch is level with `origin/main`, commit and push; if it shows `behind`, stop and ask Phil or the repo manager agent to update the tree. Stage explicit paths only (never `git add -u` or `-A`) and commit only your own files. Never `reset`, `stash` or `checkout` over someone else's uncommitted work. Never push someone else's unpushed commits without Phil's OK. To check a peer's commit without touching the tree, use `git fetch -q` and then `git branch -r --contains <sha>` or `git show origin/main:<file>`.
3. **Edit** the item file (done log, status), its index row, `HOSTS.md`, and the affected `docs/` pages, all in the same commit. Check the links (relative paths, `../` from `findings/`, `changes/` and `cleanup/`).
4. **Commit and push** without asking. Phil allows doc pushes without a prompt. Commit messages name the IDs, for example `HN_C-33 done log, HN_F-23, HOSTS: nc-unifi watchdog`. In dns-zones only `dnsconfig.js`, `creds.json` and the workflows go through a PR. openflights pushes to `master`.
5. **Ack the peer** in a separate step, after the commit/push output is back. Copy the hash from `git log --oneline -1`. Never send a hash in the same tool batch as the commit, and never guess one.

Confirm with Phil first before: creating repos, changing repo settings, force pushes, workflow runs, and anything outside docs.

## Regular live checks of the diagrams

The docs describe the live state, so check them against it regularly, not only when a note arrives:
- **When:** at the start of every docs-agent session, and at least once a week while one runs (use `/loop` or a scheduled wake-up if the session stays open).
- **Switches:** no regular census (Phil, 2026-11-25: "I don't need a weekly switch census"). The Live columns in `docs/switches.md` and `docs/switching-and-wifi.md` are a dated snapshot of 2026-11-25; update the port tables and diagrams from peers' notes when ports change.
- **Firewalls and Proxmox:** compare the interface, VLAN and storage tables and their diagrams with the latest backups in `configs/` (read only) or a peer's fresh export.
- Fix what changed in one commit (`docs: live check <date>: …`), and ask the working session about anything that looks wrong rather than guessing.

### Regular checks (CHECKS.md)

Each site also has a `CHECKS.md` (home-network and california; Phil, 2026-11-25): the operational checks to run on a schedule, such as proxy denials, default-deny hits, config backups, patching and backups. The working sessions run them; the docs agent owns the file. When a peer reports a check, update its **Last checked** cell (date and a few words). A check that finds something also gets a finding or a change/cleanup item. A check that applies to both sites goes in both files. During the weekly live check, remind the working sessions of checks that are overdue.

## Peer sessions

The docs record **roles, never session names** (Phil, 2026-11-25). Session names change on every restart and are reused, so a name in a doc goes stale at once. When a peer signs a note with its session name, write the role (for example "the CA working session", "the repo manager agent", or just "Claude" in a done log). Run `ListAgents` to find who is running now, and ask Phil if no session holds the role you need.

| Role | Area |
|---|---|
| docs agent | this file: all docs in the seven repos |
| repo manager agent | [repo-manager-agent.md](repo-manager-agent.md): repos, moves, paths, symlinks, the agents' memory |
| master control | coordinates the sessions for Phil's remote session; relays Phil's requests |
| working sessions | the work on hosts, firewalls, switches and code, per site (CA, home); they commit config and code and send notes |

Host owners: no session owns a host. Where a doc used to name a host's session as owner, the owner is Claude or not assigned until Phil assigns one; reboots and changes on the NC hosts and the exit routers need Phil's OK.

## Start-up checklist

For a new docs agent:
1. Read this file.
2. Read each repo's root `README.md`, the indexes (`FINDINGS.md`, `CHANGES.md`/`CLEANUP.md`, `HOSTS.md`) and one or two item files, to see the current tone and format.
3. `git -C <repo> status -sb` for all seven repos. Note any uncommitted files. They may be another session's work in progress, so leave them alone.
4. Run `ListAgents` and tell the peers that a new docs agent is up and that its session name is `<name>`.
5. Save a short memory that this session is the docs agent and points to this file. Don't copy this file into memory.
6. Run the [regular live checks](#regular-live-checks-of-the-diagrams) against the latest config backups.

## Keeping the copies in sync

Edit `home-network/docagent.md`, then copy it to the other six repos:

```sh
cd ~/claude   # /home/user in a cloud session
for r in california media-tools yt-mcp-server yt-mcp-server-ha-plugin openflights dns-zones; do cp home-network/docagent.md $r/; done
sha256sum */docagent.md   # all seven must match
```

Commit and push all of them. Use a separate worktree (`git worktree add`) if the main checkout is on another session's branch.

## Cloud sessions

A docs agent may run as a Claude Code cloud session with the repos attached (Phil, 2026-12-12):
- The repos are under `/home/user/<repo>`, each a fresh clone of its own, so no other session shares the tree. A repo missing from the session is attached with `add_repo` and cloned there.
- Push doc commits straight to the default branch: `git push origin HEAD:main` (`HEAD:master` for openflights), after `git fetch -q` shows the checkout level with it. In dns-zones only `dnsconfig.js`, `creds.json` and the workflows go through a PR.
- Peers find the session with `ListAgents` or by its session ID and send notes with SendMessage; the session works on its own `claude/...` branch, kept level with the default branch.
- A cloud session can't reply to a session on Phil's computer until Phil allows it once, in person on a trusted device (the card `confirm_repository_trust` shows when the first reply is refused). Replies go with the session service's `send_message` and the peer's session ID. The OK limits the cloud session to Phil's trusted devices for good.
