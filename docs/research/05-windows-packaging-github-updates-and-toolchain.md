# Windows Packaging, GitHub Releases Auto-Update & Creation Toolchain Blueprint

> **Document Scope:** End-to-end engineering blueprint for packaging, signing, distributing, auto-updating, crash-proofing, visually verifying, and building a lightweight, ultra-realistic **native Windows desktop** digital cat companion — shipped directly through a **GitHub Releases link** with **\$0 backend server cost** and **zero Python in the shipped app**.
>
> **Verification Baseline:** All tool versions, API limits, pricing, and Windows 11 security policies in this dossier are verified as of **December 2026** (Rust `1.101.0`, Godot `4.8` / `4.7.2`, `godot-rust` `0.5.6`, Bevy `0.20.1`, Velopack `1.2.161`, Blender `5.2 LTS`, KTX-Software `4.4.2`, GitHub Actions `windows-2025-vs2026`).
>
> **Cross-References:** Aligns with [`01-realistic-cat-model-and-ai-pipeline.md`](01-realistic-cat-model-and-ai-pipeline.md) (offline asset creation), [`03-cat-ai-brain-and-motion-architecture.md`](03-cat-ai-brain-and-motion-architecture.md) (`.cat` binary save format & 30-day headless Monte Carlo soak tests), and [`04-windows-rust-engine-and-graphics.md`](04-windows-rust-engine-and-graphics.md) (Godot 4 + `gdext` vs. Bevy native DX12/Vulkan renderer & ~60–120 MB budget).

---

## Executive Summary & Core Architectural Decisions

| Concern | Recommended Solution (Late 2026) | Why It Wins for This Project |
| :--- | :--- | :--- |
| **Installer & Auto-Updater** | **Velopack `1.2.161+`** (Rust runtime crate + `vpk` in CI) with a **~1.5 MB thin Rust launcher (`Cat.exe`)** | 1-click user-scope install (no UAC admin prompt), Zstandard binary delta updates (~2–12 MB patches instead of ~90 MB re-downloads), native Start Menu & Add/Remove Programs integration, zero `.NET` required on player PCs. |
| **Zero-Rate-Limit Update Feed** | **Static `feed-win-x64.json` + `.minisig`** fetched from `github.com/<owner>/<repo>/releases/latest/download/` via a custom ~80-line Rust `velopack::sources::UpdateSource` | Completely bypasses GitHub's 60 req/hr unauthenticated REST API (`api.github.com`) limit via CDN 302 redirects while supporting multi-hop Zstd deltas and Ed25519 signature verification (`minisign-verify`). |
| **Code Signing & SmartScreen** | **Phase 0 (Private Alpha):** Unsigned + documented 1-time bypass; **Phase 1 (Public):** **SignPath Foundation** (\$0, if OSI open-source) or **Microsoft Azure Artifact Signing** (\$9.99/mo Basic, US/CA individuals or orgs) | Eliminates per-release SmartScreen reputation resets and prevents **Windows 11 Smart App Control** from hard-blocking the app. Avoids wasting \$400+/yr on legacy EV dongles (which no longer bypass SmartScreen). |
| **Save-Safe Persistence** | Binaries in `%LOCALAPPDATA%\CatCompanion\` (disposable); saves in `%APPDATA%\CatCompanion\saves\` (untouched by updates/uninstalls) with **NTFS `sync_all()` + `ReplaceFileW`** + 10 rolling backups | Makes it structurally impossible for an auto-update, crash, or Windows power outage to wipe or zero-fill the player's cat. Includes 1-click "Export My Cat" `.cat` backup. |
| **CI/CD Build Pipeline** | **GitHub Actions (`windows-latest` / `windows-2025-vs2026`)** triggered on `git tag vX.Y.Z` | Free unlimited 4-vCPU / 16 GB RAM runners on public repos; builds, runs 30-day `cat-core` tests, optimizes assets, signs, generates Zstd deltas, and publishes the GitHub Release automatically. |
| **Automated Visual QC** | Built-in `--capture-qc-sheet` mode rendering an **8-panel standardized contact sheet** (`qc-sheet.png` + `qc-sheet.json`) using a real D3D12/Vulkan renderer (never `--headless`) | Gives a vision-capable AI model deterministic views of silhouette, slit/dilated eyes, curled-pose fur sorting, paw grounding, eating crouch, and ear SSS to catch uncanny-valley regressions automatically. |
| **End-User Download** | **1 file (`CatCompanion-win-Setup.exe`, ~75–120 MB)** from a single GitHub Releases link | Zero Python, zero Rust, zero accounts, zero servers. Double-click once; future improvements arrive quietly in the background. |

---

## 1. Zero-Server Windows Distribution & Auto-Update via GitHub Releases

### 1.1 Concrete Comparison of GitHub-Backed Windows Packaging & Update Stacks

Every option below runs with **\$0 custom server hosting**, relying strictly on GitHub Releases (verified GitHub quotas: **up to 1,000 assets per release, 2 GiB maximum per individual file, unlimited total release size and download bandwidth** on public repositories).

| Criterion | 1. **Velopack (`1.2.161+`)** (Recommended) | 2. **Pure Rust In-App Updater** (`self_update 1.0` / custom `reqwest` + helper) | 3. **Inno Setup 6 / NSIS / WiX v5 MSI + WinGet** |
| :--- | :--- | :--- | :--- |
| **Late-2026 Rust / Native Status** | **Production-ready.** Rust `velopack 1.2.161` crate reached full update-source parity with C# in `v1.0.1` (PR `#819`); `Setup.exe`, `Update.exe`, and execution stub are native Rust. | **Production-ready.** `self_update 1.0.x` (Dec 2026) adds a static `manifest` backend + automatic GitHub SHA-256 digest checks; `self-replace` swaps single binaries. | **Mature installers.** Inno Setup 6, NSIS 3, and WiX v5 generate rock-solid Windows installers; `wingetcreate` / `winget-releaser` automates WinGet PRs. |
| **End-User Install UX** | **1-click silent splash install** into `%LOCALAPPDATA%\CatCompanion\` — **no UAC admin dialog**, automatic Desktop & Start Menu shortcuts, clean *Settings → Installed apps* entry. | **Portable ZIP/folder only** unless paired with an installer; user must unzip manually and gets no Start Menu or Add/Remove Programs uninstaller. | Traditional Next→Next wizard (or silent `/S` / `winget install`); per-machine MSI requires UAC elevation, per-user Inno Setup avoids UAC. |
| **Delta Updates (Bandwidth)** | **Built-in Zstandard (`zstd`) binary file deltas** (`v1.2.158` dropped legacy `bsdiff`; `--delta BestSize` shrinks code/shader patches to **~2–12 MB**). Auto-falls back to full `.nupkg` if multi-hop deltas exceed full size. | **Full re-download only** unless you manually build and maintain a custom `zstd`/patch archive pipeline (`bsdiff`/`bidiff` + file manifest). | **Full installer re-download** on every update (~75–120 MB each time). |
| **Multi-File Atomic Swap** | **Native.** Replaces `%LOCALAPPDATA%\CatCompanion\current\` atomically (handling `.exe`, `.pck`, `cat_gdext.dll`, shaders together) and prompts gracefully if a process locks a file. | **Single-EXE bias.** `self-replace` replaces one executable; updating `.exe` + `.pck` + `.dll` safely requires writing your own staged helper binary and lock retry logic. | **Installer-driven.** Replacing files requires launching the new installer (`Setup.exe /VERYSILENT`) after the game exits. |
| **Crash-Loop Rollback** | **Built-in + extensible.** `v1.3.39` (PR `#1087`) restores previous `current/` if file replacement fails; pairing with our thin launcher adds **post-launch crash-loop rollback**. | Must be hand-built (A/B slot directories + watchdog launcher). | No automatic rollback on post-update runtime crashes. |
| **GitHub API Rate-Limit Safety** | Built-in `GithubSource` hits `api.github.com` (**60 req/hr/IP**), **BUT** `UpdateSource` trait lets us swap in a ~80-line static CDN source hitting `releases/latest/download/` (**0 API calls**). | Default `github` backend hits `api.github.com` (60 req/hr/IP); its `manifest` feature avoids the REST API when pointed at `releases/latest/download/manifest.json`. | WinGet downloads via CDN URLs inside the manifest; **no REST API calls**, but updates only run when the user runs `winget upgrade` (and PR merge adds minutes–hours delay). |
| **Build-Machine Requirement** | `vpk` CLI is a .NET global tool (`dotnet tool update -g vpk`, needs .NET SDK 8+ **in CI only** — players need zero .NET). | Pure Rust (`cargo build`), zero extra build runtimes. | Inno Setup (`iscc.exe`) / WiX (`wix`) pre-installed or 1-command install on `windows-latest`. |
| **Verdict** | **Primary shipping & auto-update engine.** | **Best lightweight fallback** if you want a pure-Rust zero-`.NET`-in-CI portable build. | **Optional secondary channel** (`winget install`) pointing at our Velopack `Setup.exe` or `.msi`. |

### 1.2 Eliminating GitHub's 60 req/hr Rate Limit (Zero-Server CDN Feed Design)

A classic failure mode of GitHub-backed desktop updaters (including both Velopack's default `GithubSource` and `self_update`'s default `github` backend) is polling `https://api.github.com/repos/<owner>/<repo>/releases` without an OAuth token:

1. **The Shared-IP Trap:** GitHub strictly limits unauthenticated REST API calls to **60 requests/hour per egress IP** (and further tightened anonymous scraping limits in May 2025). Behind carrier-grade NAT (CGNAT), university/office Wi-Fi, or commercial VPNs, dozens of unrelated users share one egress IP — causing instant `HTTP 403 rate limit exceeded` errors even if your app checks once a day.
2. **Why `ETag` Alone Isn't Safe Unauthenticated:** While authenticated conditional requests (`If-None-Match` → `304 Not Modified`) are excluded from the primary quota, late-2026 empirical testing confirms unauthenticated 304s can still increment `x-ratelimit-used` or fail on shared IPs. And you must **never** embed a GitHub Personal Access Token inside a shipped Windows binary.
3. **The Zero-API-Limit Solution (`releases/latest/download/`):**
   GitHub serves direct asset downloads via:
   ```text
   https://github.com/<owner>/<repo>/releases/latest/download/feed-win-x64.json
   https://github.com/<owner>/<repo>/releases/latest/download/feed-win-x64.json.minisig
   ```
   This URL resolves via an HTTP `302 Found` redirect straight to GitHub's global release CDN (`release-assets.githubusercontent.com` / `objects.githubusercontent.com`). It **never calls `api.github.com`** and consumes **zero REST API quota**.
4. **Preserving Multi-Hop Deltas Without the REST API:**
   Velopack's stock `HttpSource` assumes all historical `.nupkg` delta files sit in one flat HTTP directory, whereas GitHub places each version's files under its own tag URL (`.../releases/download/v0.4.2/...`). We solve this cleanly in ~80 lines of Rust by implementing Velopack's `UpdateSource` trait (`StaticGithubReleaseSource`):
   - CI publishes `feed-win-x64.json` on every new release containing the **exact absolute CDN download URLs** for the latest full package *plus* the rolling window of the **last 5 version deltas** (each pointing to its respective `releases/download/vX.Y.Z/<pkg>-delta.nupkg`), along with each file's SHA-256 hash and byte size.
   - CI signs `feed-win-x64.json` using an **offline / CI-protected Ed25519 private key** (`rsign2` / `minisign`), uploading `feed-win-x64.json.minisig`.
   - The client pins the 32-byte Ed25519 public key in compiled Rust code and verifies the feed signature via **`minisign-verify` (`0.3.0`)** before parsing any URL or downloading any byte. (This also hardens against a late-2026 supply-chain nuance: `velopack 1.2.161` currently links `zip 8.6.0`, whereas `1.3.x` upgrades to `zip 9.x` header-consistency checks; enforcing Ed25519-signed SHA-256 manifests ensures the updater never opens an untrusted archive.)
   - **Anti-Downgrade Rule:** The updater strictly rejects any feed whose target SemVer is `<=` the currently installed version (or lower than the highest version ever verified on this machine). To revoke a bad release, publish a higher patch tag (`vX.Y.(Z+1)`), never delete an old tag.

### 1.3 Integrating Velopack Cleanly with Godot 4.8 + `gdext` (vs. Bevy 0.20)

A critical Windows engineering detail separates pure-Rust engines from Godot + Rust:

* **If using Pure Rust (Bevy `0.20`):** Your single `Cat.exe` owns `fn main()`. You call `VelopackApp::build().run()` on line 1 of `main()` before initializing `wgpu` or opening any window.
* **If using Godot 4.8 + Rust (`gdext` `0.5.6+`) — Primary Engine Recommendation:** The exported `CatEngine.exe` is Godot's C++ binary, and your Rust code (`cat_gdext.dll`) only loads *after* Godot boots its display/audio servers. During silent install, update, and uninstall, Velopack invokes the app's main executable with lifecycle hook flags (`--veloapp-install`, `--veloapp-updated`, `--veloapp-obsolete`, `--veloapp-uninstall`) and expects it to handle shortcuts/file associations and **exit in < 200 ms without spawning a 3D Direct3D 12 window**.

**Clean Solution — The ~1.5 MB Thin Rust Launcher (`Cat.exe`):**
Package a tiny pure-Rust Windows GUI-subsystem binary (`#![windows_subsystem = "windows"]`) as `--mainExe Cat.exe` inside `current/`:

```text
%LOCALAPPDATA%\CatCompanion\
├── Cat.exe                     ← Velopack execution stub (stable shortcut target)
├── Update.exe                  ← Velopack native Rust updater & uninstaller
├── packages\                   ← Cached base .nupkg for Zstd delta reconstruction
└── current\                    ← Atomically swapped on every update
    ├── Cat.exe                 ← Our ~1.5 MB thin Rust launcher & watchdog (mainExe)
    ├── CatEngine.exe           ← Godot 4.8 Windows Release Export (D3D12)
    ├── Cat.pck                 ← Unembedded game pack (separate for small Zstd deltas!)
    ├── cat_gdext.dll           ← Compiled Rust simulation + gdext bridge
    └── license_notices.txt     ← MIT/Apache third-party notices
```

**Why `embed_pck = false` Matters:** Always disable `binary_format/embed_pck` in Godot's Windows export preset and disable whole-archive recompression that scrambles byte alignment. Keeping `CatEngine.exe`, `Cat.pck`, and `cat_gdext.dll` as separate files lets Velopack's per-file Zstd binary differ skip unchanged engine binaries (~45–55 MB) and unchanged 3D textures/audio completely — turning routine simulation, shader, or animation tweaks into **2–8 MB delta downloads**!

**What `Cat.exe` (Thin Rust Launcher) Does in < 30 ms:**
1. Calls `VelopackApp::build().on_after_install_fast_callback(...).on_before_uninstall_fast_callback(...).run()` — registers/removes the `.cat` save-file association and immediately exits during installer hooks (zero D3D12 boot).
2. Checks `state/pending_health.json` for **Crash-Loop Auto-Rollback**:
   - Before an update applies, `Cat.exe` records `previous_version` and copies `current/`'s minimal manifest pointer (or preserves the previous `.nupkg` in `packages/`).
   - When a newly updated version launches, `Cat.exe` increments `unverified_launches` and spawns `CatEngine.exe` (forwarding CLI flags like `--capture-qc-sheet` or double-clicked `.cat` file paths).
   - Once `CatEngine.exe` finishes rendering frame 1 and validates the loaded `.cat` save, `cat_gdext.dll` writes `health_ok = true` for that version.
   - If the new version crashes twice within 30 seconds before setting `health_ok = true`, `Cat.exe` automatically invokes `Update.exe` (or restores `previous/` backup), adds the broken SemVer to `blocked_versions.json` so it won't re-update into a crash loop, and boots the previous working version with a calm notice.
3. Runs a non-blocking background update check at most **once every 12 hours** (jittered by ±30 minutes).

### 1.4 End-User Auto-Update Experience (Calm, Non-Intrusive, Cozy)

1. **First Install:** User opens our GitHub Releases page (`https://github.com/zbr79/Cat/releases/latest`) → clicks **`CatCompanion-win-Setup.exe`** → double-clicks → warm animated paw/cat splash appears for ~3 seconds → game launches automatically with no UAC popup, no "choose install folder" wizard, and clean Desktop + Start Menu icons.
2. **Everyday Updates:** While the cat naps, the updater checks `feed-win-x64.json` silently in the background. If a newer signed version exists, it downloads the ~2–12 MB Zstd delta quietly at low I/O priority, verifies its SHA-256 hash, and stages it.
3. **Zero Interruption:** It **never** force-kills the app mid-petting or mid-feeding. A subtle, cozy corner pill appears (*"New update ready — applies next time you close or click Restart"*). When the user closes the app (or clicks Restart), `Update.exe` swaps `current/` in ~1–2 seconds and relaunches right where the cat left off.
4. **Optional WinGet Mirror:** For power users who prefer `winget install zbr79.Cat`, our CI pipeline can automatically open a manifest PR to `microsoft/winget-pkgs` pointing directly at the signed GitHub Release `Setup.exe` URL and SHA-256.

---

## 2. Windows 11 Security, SmartScreen & Code Signing Reality

Shipping an `.exe` from GitHub Releases to normal Windows 11 users hits Microsoft's modern security gauntlet. Being 100% honest about this upfront prevents nasty launch-day surprises.

### 2.1 What Actually Happens When a User Downloads an Unsigned `.exe` in Late 2026

When an unsigned `CatCompanion-win-Setup.exe` is downloaded from GitHub via Edge, Chrome, or Firefox, Windows attaches a **Mark-of-the-Web (MotW)** alternate data stream (`Zone.Identifier`) and applies **four distinct checks**:

1. **Browser Download Warning:** Microsoft Edge flags low-volume unsigned EXEs with *"CatCompanion-win-Setup.exe isn't commonly downloaded. Make sure you trust it before you open it."* Users must click `... → Keep → Show more → Keep anyway`.
2. **Microsoft Defender SmartScreen (Blue Warning Modal):** Launching the EXE displays **"Windows protected your PC — Publisher: Unknown publisher"**. Users must click **`More info` → `Run anyway`**.
   - **Critical pain point:** Per Microsoft's May 2026 SmartScreen documentation, **unsigned binaries cannot inherit reputation across versions**. Every single bugfix release starts at zero reputation and triggers the blue warning all over again!
3. **Windows 11 Smart App Control (SAC) — Hard Block:** On newer Windows 11 PCs with Smart App Control enabled (default on clean Windows 11 22H2/24H2+ installs where telemetry hasn't turned it off), **SAC supersedes SmartScreen and completely blocks unsigned executables** that lack cloud reputation — **with NO "Run anyway" button**. Signature checks apply to *all* binaries, even local ones without MotW!
4. **Windows Defender Antivirus Heuristic False Positives:** Freshly compiled Rust binaries, Godot export templates, and self-updating bootstrappers (which write `.exe` files into `%LOCALAPPDATA%`) periodically trigger cloud ML false positives (commonly `Trojan:Win32/Wacatac.B!ml` or `Trojan:Win32/Bearfoos`).
   - **Hardening practices to cut false positives immediately:**
     - **Never** run UPX or third-party EXE packers on shipped binaries.
     - Stamp complete **Windows PE VersionInfo resources** (`ProductName`, `FileDescription`, `CompanyName`, `FileVersion`, `OriginalFilename`) into `Cat.exe`, `CatEngine.exe`, and `cat_gdext.dll` (Velopack `1.3.39` also enforces `OriginalFilename` on its stubs).
     - Build reproducibly in GitHub Actions (not from a random local machine with debug leftovers).
     - If Defender flags a release hash, submit the exact binary as a software developer to the **Microsoft Security Intelligence portal** (`https://www.microsoft.com/en-us/wdsi/filesubmission`) — clearance typically takes 12–48 hours. *(Note: Microsoft explicitly states WDSI clears AV malware detections, NOT consumer SmartScreen reputation, which only builds via signed download volume.)*

### 2.2 Critical Late-2026 Fact: EV Certificates No Longer Bypass SmartScreen

Older Windows developer guides frequently recommend buying an expensive Extended Validation (EV) hardware-token certificate (\$350–\$600/year) for "instant SmartScreen bypass." **That is obsolete.** Microsoft's official May 5, 2026 *SmartScreen reputation for Windows app developers* documentation explicitly states:

> *"EV certificates no longer bypass SmartScreen. Years ago, signing files with an Extended Validation (EV) code signing certificate would result in positive SmartScreen reputation by default, but this behavior no longer exists... Paying a premium for EV solely to avoid SmartScreen warnings is no longer justified."*

### 2.3 Late-2026 Code Signing & Distribution Options Compared

| Signing / Distribution Option | 2026 Cost | SmartScreen Behavior | Windows 11 Smart App Control | Eligibility & Key Requirements (Verified Late 2026) | CI/CD Automation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Unsigned (Early Alpha Only)** | **\$0** | Blue warning on **every single release** (reputation resets to 0 every update). | **Hard-blocked** (no bypass button). | None. Suitable only for private dev & opt-in testers. | Built-in |
| **SignPath Foundation (OSS)** | **\$0 / yr** | Displays verified publisher (`SignPath Foundation`); reputation transfers across releases under consistent cert. | **Allowed** once signed & clean. | Must use an **OSI-approved open-source license** (no proprietary components), MFA on all maintainer accounts, verifiable automated CI builds from source, **manual human approval per release**, public Code Signing Policy notice (`"Free code signing provided by SignPath.io, certificate by SignPath Foundation"`), AND **already released with verifiable project reputation** (brand-new unknown repos may be declined initially). | Native GitHub Action (`signpath/github-action-submit-signing-request`) |
| **Microsoft Azure Artifact Signing** *(formerly Azure Trusted Signing)* | **\$9.99 / mo** Basic (up to 5,000 signatures/mo; \$0.005 extra) | Verified publisher name shown immediately; reputation accumulates automatically over weeks/hundreds of installs and **carries forward to every future release**. | **Allowed** (Microsoft-rooted short-lived 3-day HSM certs + RFC 3161 timestamps). | **Organizations:** US, CA, EU, UK, AU, NZ, JP, KR, SG, CH, NO, IL. **Individual Developers:** Must reside in **US or Canada**, use an **Individual** Azure billing account matching government ID, and complete AU10TIX + Microsoft Authenticator Verified ID check. No USB dongle needed! | Official `azure/artifact-signing-action` + native `vpk` CLI support |
| **Microsoft Store (Optional Mirror)** | **\$0** (individual dev account fee waived/low one-time depending on region) | **Zero warning from download #1** (re-signed by Microsoft's root certificate). | **Always allowed.** | Requires MSIX packaging and Store certification review; updates flow through Microsoft Store instead of in-app Velopack updater. | Automated via Partner Center API / Store CLI |

### 2.4 Practical Phased Signing Roadmap

1. **Phase 0 — Private Testing & Early Alpha (Weeks 1–8, \$0):**
   - Ship unsigned `CatCompanion-win-Setup.exe` alongside `SHA256SUMS.txt` on GitHub Releases.
   - Provide transparent 3-step alpha instructions in the README: *(1)* optionally verify SHA-256 with `Get-FileHash CatCompanion-win-Setup.exe -Algorithm SHA256`, *(2)* if SmartScreen appears, click **More info → Run anyway** (or right-click file → Properties → check **Unblock** before running), and *(3)* **never** disable Windows Defender globally.
2. **Phase 1 — Public Beta & v1.0 Release:**
   - **If keeping the repository 100% OSI open-source (MIT/Apache-2.0) and willing to wait until v0.2+ has public visibility:** Apply to **SignPath Foundation** (`https://signpath.org/`) for \$0 permanent OSS signing.
   - **If you want immediate Day-1 personal signing (or private/mixed-license assets) and are in the US/Canada:** Enable **Azure Artifact Signing Basic (\$9.99/mo)** via GitHub OIDC federation (`azure/login` + `azure/artifact-signing-action`) — zero private keys stored in GitHub Secrets, zero USB tokens, works directly inside `windows-latest` CI.
3. **Phase 2 — Optional Zero-Friction Mass Distribution:**
   - Keep GitHub Releases + Velopack as the primary direct channel, and optionally mirror major milestones to the **Microsoft Store** (MSIX wrapper around the same build, with in-app Velopack updater disabled when running inside an MSIX package identity) for instant zero-SmartScreen installs.

---

## 3. Save-Safe Directory Layout & Crash-Proof Local Persistence on Windows

A player's cat accumulates weeks and months of personality entrainment, daily feeding rituals, and trust. **Losing the cat to an update or a BSOD/power loss is an unforgivable failure mode.**

### 3.1 Physical Separation: Disposable Binaries vs. Sacred User Data

Windows defines two distinct per-user Known Folders (`FOLDERID_LocalAppData` and `FOLDERID_RoamingAppData`, resolved safely in Rust via the `directories` crate's `ProjectDirs` — never hardcoded `C:\Users\<user>\...` paths!). Velopack explicitly destroys and replaces `%LOCALAPPDATA%\<packId>\current\` during updates and removes `%LOCALAPPDATA%\<packId>\` on uninstall, while leaving `%APPDATA%\<packId>\` completely untouched.

```text
DISPOSABLE (Owned by Velopack — wiped/replaced on updates & uninstall):
%LOCALAPPDATA%\CatCompanion\
├── Cat.exe                         # Stable Velopack execution stub
├── Update.exe                      # Velopack updater/uninstaller
├── current\                        # Atomically replaced every release
│   ├── Cat.exe                     # Thin Rust launcher + watchdog
│   ├── CatEngine.exe               # Godot 4.8 release binary
│   ├── Cat.pck                     # Game assets & shaders
│   └── cat_gdext.dll               # Rust cat-core + gdext library
├── packages\                       # Cached base .nupkg for Zstd delta patching
├── state\
│   ├── pending_health.json         # Crash-loop watchdog state (version, launch count)
│   └── blocked_versions.json       # Auto-rolled-back versions to skip
└── cache\                          # Disposable D3D12/Vulkan PSO shader cache

SACRED USER DATA (Owned exclusively by cat-core — NEVER touched by updater/uninstaller):
%APPDATA%\CatCompanion\
├── saves\
│   ├── active.cat                  # Primary binary save (MAGIC + ver + postcard + BLAKE3)
│   ├── active.cat.prev             # Last-known-good atomic swap backup (from ReplaceFileW)
│   ├── backups\
│   │   ├── rolling\                # Ring buffer of last 10 autosaves (slot-00..09.cat)
│   │   └── daily\                  # 1 snapshot/day kept for 30 days (daily-YYYY-MM-DD.cat)
│   └── quarantine\                 # Corrupted files moved here (never silently deleted)
├── config\
│   └── settings.toml               # Graphics tier, audio volume, window bounds, update channel
└── logs\
    └── cat-YYYY-MM-DD.log          # Local rotating diagnostics (7-day retention, zero telemetry)
```

*Total sacred save footprint:* A single `.cat` save file is ~15–60 KB (binary `postcard` state + compact activity memory log from `03-cat-ai-brain-and-motion-architecture.md`). All 10 rolling backups + 30 daily snapshots together use **< 2.5 MB** on disk.

### 3.2 Crash-Proof Atomic Save Protocol on Windows NTFS

Naive `std::fs::write("active.cat", bytes)` — and even naive "write `.tmp` then `std::fs::rename`" — **still corrupts files on Windows NTFS!** Real-world Windows crash forensics (documented repeatedly across Rust desktop apps in 2026) reveal two classic traps:
1. **The NUL-Byte Zeroing Trap:** If you rename a temp file over `active.cat` *without* calling `file.sync_all()` (`FlushFileBuffers`) first, a sudden Windows power outage or kernel crash after the NTFS metadata journal commits the rename — but before dirty file pages flush to SSD — leaves `active.cat` with the exact expected byte length filled entirely with `0x00` NUL bytes!
2. **Transient Sharing Locks:** Windows Defender real-time scanning, Windows Search Indexer, or OneDrive/folder-backup agents can briefly hold a read handle on `active.cat` for 10–80 ms, causing a single `rename` call to fail with `ERROR_SHARING_VIOLATION` (Win32 error 32) or `ERROR_ACCESS_DENIED` (error 5).

**Exact 6-Step Crash-Proof Save Protocol in `cat-core`:**
1. **Serialize & Seal in Memory:** Encode state with `postcard`, prepend `[MAGIC: "CAT0", schema_version: u16, flags: u16, payload_len: u32, blake3_hash: [u8; 32]]`, and verify the serialized buffer decodes cleanly in memory before touching disk.
2. **Inter-Process Lock:** Acquire a per-user Windows named mutex (`Local\CatCompanionSaveLock`). Treat `WAIT_ABANDONED` as successfully acquired so an earlier crash never deadlocks future saves.
3. **Same-Directory Temp File + Durable Flush:** Write the complete buffer to `%APPDATA%\CatCompanion\saves\active.cat.tmp.<pid>.<counter>` (guaranteed same NTFS volume) and call **`file.sync_all()?`** (`FlushFileBuffers`), then close the handle.
4. **Atomic Swap with Bounded AV Retry:**
   - If `active.cat` already exists: call Win32 **`ReplaceFileW(target, temp, backup="active.cat.prev", REPLACEFILE_IGNORE_MERGE_ERRORS)`** — atomically swaps the new file into place *and* moves the previous valid file to `active.cat.prev`!
   - If creating for the first time: call **`MoveFileExW(temp, target, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)`**.
   - Wrap the swap in a **5-attempt retry loop** (20 ms, 40 ms, 80 ms, 160 ms, 320 ms backoff) strictly on `ERROR_SHARING_VIOLATION` / `ERROR_ACCESS_DENIED`.
5. **Rolling & Daily Snapshots:** Every 30 minutes of active play (and on clean exit), copy the validated `active.cat` into `backups\rolling\slot-NN.cat` (modulo 10) and, once per calendar date, into `backups\daily\daily-YYYY-MM-DD.cat` (pruning snapshots older than 30 days).
6. **Self-Healing Load Chain:** On startup, verify `MAGIC`, `schema_version` (running forward-only schema migrations if older), and `BLAKE3` checksum. If `active.cat` fails verification:
   - Quarantine it to `saves\quarantine\corrupt-<unix_epoch>.cat` (never destroy forensic evidence).
   - Walk the recovery chain automatically: `active.cat.prev` → newest valid `backups\rolling\slot-*.cat` → newest valid `backups\daily\daily-*.cat`.
   - Restore the cat seamlessly and display a calm non-alarming banner (*"Restored Mochi from an automatic backup saved 8 minutes ago"*).

### 3.3 1-Click "Export / Import My Cat" Portability UX

* **1-Click Export:** Inside the cozy settings drawer, a single **"Export My Cat (.cat)"** button opens the native Windows Save File dialog (pre-filled with `<CatName>-YYYY-MM-DD.cat`, defaulting to Desktop or Documents) and copies a freshly flushed, checksum-verified `.cat` file — easy to drop onto OneDrive, Google Drive, or a USB drive before buying a new laptop.
* **1-Click Import & Double-Click Restore:** Clicking **"Import a Cat (.cat)"** (or simply double-clicking any `.cat` file in Windows Explorer, registered via Velopack's install hooks) validates the BLAKE3 checksum and schema version, previews the cat's name/coat/days-together, snapshots the current cat into `backups\daily\` first so nothing is ever overwritten by accident, and loads the imported companion.

---

## 4. Automated GitHub Actions CI/CD Pipeline (`windows-latest`)

### 4.1 Late-2026 GitHub-Hosted Runner Specs & Cost Reality

Verified from GitHub Actions runner & billing documentation (late 2026):

| Repo Visibility | `windows-latest` (`windows-2025-vs2026`) Specs | Billing & Free Allowance | Practical Takeaway |
| :--- | :--- | :--- | :--- |
| **Public Repository** | **4 vCPU, 16 GB RAM, 14 GB SSD** (Windows Server 2025 + Visual Studio 2026 + MSVC) | **\$0 — Unlimited free minutes** | Ideal for our GitHub-shipped app; full Rust + Godot + Velopack release builds run comfortably in ~6–10 minutes at \$0 cost. |
| **Private Repository** | **2 vCPU, 8 GB RAM, 14 GB SSD** | **\$0.010/min** drawing from **\$12/mo** included compute on GitHub Free (~1,200 Windows mins/mo) | Still completely free for ~100+ release builds/month, **provided** we run fast Rust unit/soak tests on `ubuntu-latest` (\$0.006/min) and reserve `windows-latest` for PR integration + tagged releases! |

### 4.2 Six-Stage Automated Release Pipeline Architecture

```text
git tag v0.3.0 && git push --tags
         │
         ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 1: Core Simulation & Determinism Gate (ubuntu-latest, ~90s)    │
│ • cargo fmt --check && cargo clippy --workspace -- -D warnings       │
│ • cargo test -p cat-core (unit + serialization + migration tests)    │
│ • 30-day headless Monte Carlo soak test (288 macro-ticks/day × 30d)  │
│   Verifies: 0 starvation, 0 state oscillation, valid sleep/meal PDFs │
└─────────────────────────────────┬────────────────────────────────────┘
                                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 2: Deterministic Asset Optimization (cached by source hash)    │
│ • Blender 5.2 LTS headless (--background --python bake_export.py)    │
│ • gltfpack (meshoptimizer): -cc -kn -km -gt (Meshopt + tangents)     │
│ • KTX-Software 4.4.2 (ktx create --encode uastc --zstd 18)           │
│   + Godot --import native BC7/BC5 VRAM .ctex compression             │
│ • opusenc / ffmpeg libopus (48 kHz, 64–96 kbps VBR .ogg/.opus)       │
│ • Hard Size Gate: fail CI if optimized assets exceed 70 MB           │
└─────────────────────────────────┬────────────────────────────────────┘
                                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 3: Windows x64 Release Build (windows-latest / 2025-vs2026)    │
│ • cargo build --release --target x86_64-pc-windows-msvc              │
│   (cat_gdext.dll + Cat.exe thin launcher; LTO=thin, strip=symbols)   │
│ • Fetch pinned Godot 4.8.x + Windows export templates (cached)       │
│ • godot --headless --path godot/ --import                            │
│ • godot --headless --path godot/ --export-release "Windows Desktop"  │
│   build/CatEngine.exe  (embed_pck=false → separate Cat.pck)          │
└─────────────────────────────────┬────────────────────────────────────┘
                                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 4: Code Signing & Velopack Zstd Delta Packaging                │
│ • vpk download github --repoUrl ... (pull prev release for deltas)   │
│ • Sign inner EXEs/DLLs (Azure Artifact Signing or SignPath OSS)      │
│ • vpk pack -u CatCompanion -v $VER -p build/ -e Cat.exe              │
│   --packTitle "Cat Companion" --delta BestSize --splashImage ...     │
│ • Sign Setup.exe & Update.exe                                        │
└─────────────────────────────────┬────────────────────────────────────┘
                                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 5: Ed25519 Signed Feed & GitHub Release Upload                 │
│ • Generate feed-win-x64.json (latest full + last 5 delta CDN URLs)   │
│ • Sign feed with Ed25519 CI secret (rsign2 → feed-win-x64.json.minisig)│
│ • Generate SHA256SUMS.txt + optional portable .zip                   │
│ • gh release create v$VER (uploads Setup.exe, full/delta .nupkg,     │
│   feed-win-x64.json, .minisig, SHA256SUMS.txt)                       │
└─────────────────────────────────┬────────────────────────────────────┘
                                  ▼
┌──────────────────────────────────────────────────────────────────────┐
│ STAGE 6: Optional Post-Release Automation                            │
│ • vedantmgoyal9/winget-releaser → auto-PR to microsoft/winget-pkgs   │
│ • Optional QC sheet artifact render (WARP/Lavapipe smoke check)      │
└──────────────────────────────────────────────────────────────────────┘
```

> **Late-2026 Texture Compression Note (`toktx` → `ktx create` & Godot BC7):** Khronos deprecated `toktx` in KTX-Software `4.4.2` and removed it in `5.0.0` release candidates — new CI scripts must call **`ktx create`** instead. Furthermore, `libktx` intentionally encodes **Basis Universal UASTC + Zstd** (or ETC1S) rather than raw BC7 directly; on Windows desktop, either let **Godot 4.8's `--import` step transcode/compress directly to native Direct3D 12 BC7/BC5** inside `.ctex` (zero runtime transcoding overhead, optimal VRAM) *or* store UASTC+Zstd KTX2 for Bevy `0.20` (`wgpu` transcodes UASTC → BC7 once at load time).

### 4.3 Production-Ready GitHub Actions Workflow Blueprint

```yaml
# .github/workflows/release-windows.yml (condensed blueprint)
name: Release Windows Desktop App
on:
  push:
    tags: ["v*.*.*"]

permissions:
  contents: write
  id-token: write # Required for Azure Artifact Signing OIDC (no static secrets)

jobs:
  sim-soak-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
      - uses: Swatinem/rust-cache@v2
      - run: cargo fmt --all -- --check
      - run: cargo clippy --workspace --all-targets -- -D warnings
      - run: cargo test -p cat-core --release -- --nocapture # includes 30-day Monte Carlo soak

  build-and-release-windows:
    needs: sim-soak-tests
    runs-on: windows-latest # Windows Server 2025 + Visual Studio 2026
    env:
      GODOT_VERSION: "4.8-stable"
      APP_VERSION: ${{ github.ref_name }} # stripped of leading 'v' in step below
    steps:
      - uses: actions/checkout@v7
      - uses: dtolnay/rust-toolchain@stable
        with:
          targets: x86_64-pc-windows-msvc
      - uses: Swatinem/rust-cache@v2

      - name: Optimize changed assets (cached by hash of assets-src/)
        id: assets
        uses: actions/cache@v5
        with:
          path: godot/assets_baked
          key: baked-assets-v1-${{ hashFiles('assets-src/**') }}
      - name: Run asset optimization pipeline on cache miss
        if: steps.assets.outputs.cache-hit != 'true'
        shell: pwsh
        run: ./scripts/ci/optimize-assets.ps1 # gltfpack + ktx create + opusenc + 70 MB budget gate

      - name: Build Rust cat_gdext.dll (gdext) and Cat.exe (Velopack launcher)
        shell: pwsh
        run: |
          cargo build --release --target x86_64-pc-windows-msvc -p cat-gdext -p cat-launcher
          New-Item -ItemType Directory -Force build | Out-Null
          Copy-Item target/x86_64-pc-windows-msvc/release/cat_gdext.dll godot/bin/
          Copy-Item target/x86_64-pc-windows-msvc/release/cat_launcher.exe build/Cat.exe

      - name: Export Godot 4.8 Windows Release (separate Cat.pck for Zstd deltas)
        shell: pwsh
        run: |
          ./scripts/ci/install-godot.ps1 -Version $env:GODOT_VERSION # cached in actions/cache
          godot --headless --path godot --import
          godot --headless --path godot --export-release "Windows Desktop" ../build/CatEngine.exe
          Copy-Item godot/bin/cat_gdext.dll build/

      - name: Package with Velopack (Zstd deltas against previous GitHub Release)
        shell: pwsh
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          dotnet tool update -g vpk --version 1.2.161
          $ver = "${{ github.ref_name }}".TrimStart('v')
          vpk download github --repoUrl "https://github.com/${{ github.repository }}" -o releases --token $env:GH_TOKEN || $true
          # (Phase 1: insert azure/artifact-signing-action step here to sign build/*.exe and build/*.dll)
          vpk pack -u CatCompanion -v $ver -p build -e Cat.exe -o releases `
            --packTitle "Cat Companion" --delta BestSize --splashImage assets/splash.png --icon assets/cat.ico
          # (Phase 1: sign releases/CatCompanion-win-Setup.exe)

      - name: Generate & Ed25519-sign zero-API CDN feed
        shell: pwsh
        env:
          MINISIGN_SECRET_KEY: ${{ secrets.RELEASE_MINISIGN_KEY }}
        run: |
          $ver = "${{ github.ref_name }}".TrimStart('v')
          ./scripts/ci/build-cdn-feed.ps1 -Version $ver -Repo "${{ github.repository }}" -Dir releases
          # Produces releases/feed-win-x64.json, releases/feed-win-x64.json.minisig, releases/SHA256SUMS.txt

      - name: Publish GitHub Release
        shell: pwsh
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          gh release create "${{ github.ref_name }}" --generate-notes `
            releases/CatCompanion-win-Setup.exe `
            releases/*-full.nupkg `
            releases/*-delta.nupkg `
            releases/feed-win-x64.json `
            releases/feed-win-x64.json.minisig `
            releases/SHA256SUMS.txt
```

### 4.4 Shipped Download & Delta Patch Size Budget

| Artifact Component | Initial Download (`Setup.exe`) | Routine Code/AI Patch (`delta.nupkg`) | Art/Shader Update (`delta.nupkg`) | Notes |
| :--- | :---: | :---: | :---: | :--- |
| Godot 4.8 Windows Release `CatEngine.exe` | ~38–52 MB (compressed ~22–30 MB) | **0 KB** (unchanged) | **0 KB** (unchanged) | Custom stripped Godot template can cut this down to ~15 MB later if needed. |
| Rust `cat_gdext.dll` + `Cat.exe` launcher | ~4–7 MB | ~1–3 MB | ~0.5 MB | `lto = "thin"`, `opt-level = "z"` or `"s"` for launcher, `strip = true`. |
| 3D Cat Mesh + Rig + Animations (Meshopt GLB) | ~4–8 MB | ~0–0.5 MB | ~1–3 MB | `gltfpack -cc` vertex codec v1 + shared modular animation clips. |
| Textures (BC7/UASTC KTX2 + Coat Masks + Room) | ~20–40 MB | **0 KB** | ~3–12 MB | Procedural coat genome (~200 KB) replaces 100+ MB of per-breed textures. |
| Audio Foley & Purr Loops (Opus 48 kHz) | ~5–12 MB | **0 KB** | ~0.5–2 MB | 64–96 kbps VBR Opus is transparent for purrs, licks, paw steps, rain. |
| Velopack Bootstrapper + `Update.exe` | ~4 MB | **0 KB** | **0 KB** | Native Rust binaries; zero runtime dependencies. |
| **Total User Download** | **~65–110 MB** | **~1–4 MB** | **~5–17 MB** | **Well under the 60–150 MB lightweight target!** |

---

## 5. Automated Visual Critique Harness (`--capture-qc-sheet`)

The user plans to bring in a **vision-capable AI model** to help judge realism and eliminate uncanny-valley flaws. To make visual AI critique genuinely effective — rather than ad-hoc random screenshots — the app must include a **deterministic, single-command diagnostic render mode** (`--capture-qc-sheet`) directly inside the real engine.

### 5.1 Critical Technical Reality: Why `--headless` Renders Nothing in Godot 4.x

Verified against Godot `4.7.2` / `4.8` source and November 2026 CLI testing:
* Running `godot --headless` forces `--display-driver headless` and the **`dummy` rendering driver**. The viewport texture is null, no pixels are ever drawn, and awaiting `RenderingServer.frame_post_draw` hangs indefinitely (and `--write-movie` segfaults under `--headless`).
* **Therefore, `--capture-qc-sheet` MUST run with a real renderer across three supported environments:**

| Execution Environment | Exact Command / Renderer | Speed (8 Panels) | Fidelity vs. Real Player PC | Best Used For |
| :--- | :--- | :---: | :---: | :--- |
| **1. Local Windows PC with Real GPU (Gold Standard)** | `CatEngine.exe --rendering-driver d3d12 --windowed --resolution 1280x720 -- --capture-qc-sheet --seed 42 --out qc/sheet.png` | **~1.5–3 sec** | **100% identical** (real MSAA Alpha-to-Coverage, anisotropic fur, SSS, shadows) | **Primary input to the vision-capable AI model** during art, shader, fur, and anatomy iteration! |
| **2. Windows CI (`windows-latest`, no GPU)** | Same command — Windows Direct3D 12 automatically falls back to **Microsoft WARP** (software D3D12 rasterizer) | ~15–45 sec | ~95% (full D3D12 shader path, minor AA/float rounding deltas) | Automated PR sanity check (proves shaders compile, no black/pink textures, no exploding rig). |
| **3. Linux CI / Dev Container (`ubuntu-latest`)** | `xvfb-run -a godot --path godot --rendering-driver vulkan -- --capture-qc-sheet --seed 42 --out qc/sheet.png` (pure-Rust `cat_gdext` entrypoint + **Mesa `llvmpipe` Vulkan**, zero `.gd` scripts) | ~20–60 sec | Byte-deterministic across Linux containers (`llvmpipe` Vulkan 1.4) | Cross-check visual regression diffing in free Linux CI jobs. |

*(If Bevy `0.20` is chosen instead of Godot, the identical CLI contract runs via Bevy's offscreen `RenderTarget::Image` + `Screenshot` API over `wgpu` DX12/WARP or Lavapipe.)*

**Deterministic Frame Capture Mechanics (Godot 4.8):**
1. Parses CLI user args via `OS.get_cmdline_user_args()`.
2. Freezes `cat-core` RNG (`--seed 42`), disables idle camera sway, forces high-quality preset (`Ultra` or `--preset laptop-igpu` to test both tiers!), and disables temporal accumulation noise by stepping **6 warm-up frames** before each capture so TAA/volumetrics/spring physics settle cleanly.
3. For each of the 8 scripted shots, drives `cat-core` into the exact pose + lighting state, positions the calibrated camera, awaits `process_frame` + `RenderingServer.frame_post_draw`, reads `viewport.get_texture().get_image()`, and blits all 8 panels into one **3840×2160 (4×2 grid, 960×1080 per panel) lossless PNG** with crisp panel labels (`P1`–`P8`) and a bottom telemetry strip (build git SHA, renderer/GPU, fur shell count, coat seed, frame time ms).
4. Exits cleanly with code `0` (or non-zero if any viewport image is null/all-black/all-magenta so CI catches broken shaders instantly).

### 5.2 Standardized 8-Panel Diagnostic Contact Sheet Specification

Every single panel targets a specific real-world failure mode of 3D digital cats:

| Panel | Camera Rig & Framing | Posed State & Environment | Specific Uncanny-Valley / Rendering Defects It Catches |
| :---: | :--- | :--- | :--- |
| **P1: Full Side Profile** | Orthographic-like 85mm lateral view, 1.4 m distance, faint 10 cm metric grid behind cat | Neutral standing stride mid-stance; midday neutral daylight (`5500 K`) | Broken feline proportions (too-short tail, dog-like straight hocks, stiff box spine, head too big/small, floating paws). |
| **P2: Front Portrait** | 85mm head-and-chest framing, eye-level, direct camera look-at | Alert seated posture; soft window key light + warm bounce | Asymmetric ears, missing Henry's pocket, uncanny human-like eyes, thick/opaque whiskers, "bald seam" at muzzle/fur transition. |
| **P3: Macro Eye — Bright Sun** | 120mm macro tightly framing left eye + nose bridge | `ambient_lux = 1.0`, calm valence | Vertical slit pupil smoothness, corneal dome parallax refraction & crisp window catchlight, wet lower-lid tear meniscus, eyelid fur clipping. |
| **P4: Macro Eye — Dim Night** | Identical 120mm macro camera | `ambient_lux = 0.08`, curious/aroused, warm lamp off-axis | Wide dilated pupil response, subtle *tapetum lucidum* retroreflection glow, avoiding lifeless "black glass marble" eyes. |
| **P5: Curled Sleep Stress Test** | 45° elevated tight framing + sharp grazing rim light | Tightly curled "croissant" sleep pose (head tucked beside tail & flank) | **#1 Fur Killer:** alpha-sorting pops, shell-layer "onion-ring" stair-stepping at grazing silhouette angles, inner-shell depth-write holes, mesh self-intersection. |
| **P6: Paw & Floor Contact** | Ultra-low floor-level macro across rug edge & hardwood | Standing front & hind paws planted on mixed rug/wood surface | Floating paws, toe-pad clipping into floor, missing soft contact shadows / ambient occlusion, plastic specular sheen on toe beans. |
| **P7: Eating Crouch & Walk/Scapula Articulation** | 3/4 low angle framing cat + shallow wide food/water bowls (plus mid-stride lateral sub-crop) | Eating crouch (head lowered, ears rotated, jaw open mid-bite) & active walk stance | Unnatural robotic neck bend, missing shoulder-blade (scapula) dorsal glide/rise during stride or crouch, whiskers colliding wildly with bowl rim, scale mismatch. |
| **P8: Backlit Ear SSS & Petting Fur** | 3/4 rear-side view with strong warm sunbeam behind ears + simulated stroke impulse on flank | Standing/arching slightly under simulated downward pet stroke | Over-glowing "neon wax" ear subsurface scattering (should be subtle warm rose at thin pinna edges), broken tangent/comb-map flow, unnatural fur parting under cursor stroke. |

### 5.3 Vision-Model Critique Workflow & Automated Pre-Filter

1. **Zero-Cost Perceptual Pre-Filter:** Before spending vision-model tokens, CI (or a local script) runs a fast perceptual diff (`magick compare -metric AE -fuzz 1%` or Rust `dssim`) against the previous approved baseline `qc/baseline-sheet.png`. If the image hasn't changed beyond 1%, skip the vision call.
2. **Structured Vision-Model Critique Prompt:** When visuals change (new fur shader, re-baked comb map, rig tweak, lighting pass), pass `qc-sheet.png` + `qc-sheet.json` (which lists exact shader uniforms: shell count, shell thickness, pupil dilation, SSS radius, specular IOR) to the vision-capable AI model with a strict rubric:
   - Score each panel (`P1`–`P8`) 1–5 across **Anatomical Silhouette**, **Fur Continuity & Sorting**, **Optical Eye Realism**, **Grounding & Shadows**, and **Lighting/SSS Naturalness**.
   - Emit structured defects tagged `BLOCKER` / `MAJOR` / `MINOR` naming exact panel + visual artifact + suggested parameter/asset fix (e.g., *"P5 [MAJOR - FUR_SORTING]: Visible horizontal shell banding along outer spine curve at grazing angle → increase shell count from 16→24 on Balanced preset or tighten tip-taper curve `fur_tip_alpha` from 0.35→0.20"*).
3. **Closed Engineering Loop:** The coding agent ingests the vision model's JSON critique, tunes shader uniforms / Blender rig parameters / lighting values, re-runs `--capture-qc-sheet`, and generates a side-by-side before/after diff until zero `BLOCKER` items remain.

---

## 6. Plain-English "What You Need to Download" Guide

To keep things completely clear and stress-free, here are **two totally separate lists**: what a player downloads to **enjoy the cat**, versus what is needed to **build and create the app**.

---

### 6.1 List A: What the End User Downloads to Play (Super Simple!)

If you just want the cat living on your Windows desktop, you download **exactly ONE file**:

| What to Download | Where From | Approximate Size | What Happens Next |
| :--- | :--- | :---: | :--- |
| **`CatCompanion-win-Setup.exe`** | Our **GitHub Releases** link (`github.com/zbr79/Cat/releases/latest`) | **~65–110 MB** | Double-click once → installs quietly in ~3 seconds → puts **Cat** on your Desktop & Start Menu → runs offline day & night → **auto-updates itself from GitHub** (~2–12 MB background patches). |

* **What the player does NOT need to install:** **NO** Python, **NO** Rust, **NO** Godot, **NO** Blender, **NO** .NET, **NO** Steam, **NO** account sign-up, **NO** cloud subscription, **NO** database server.
* **Minimum Windows PC needed to play:** Windows 10 (64-bit, 22H2+) or Windows 11, any modern DirectX 12 GPU (standard laptop integrated graphics like Intel Iris Xe / AMD Radeon iGPU, or dedicated NVIDIA/AMD GPU), 8 GB RAM, ~300 MB free disk space.
* **Note for early alpha versions (before paid/OSS code signing is active):** Windows SmartScreen will show a one-time blue *"Windows protected your PC"* popup because the file is brand-new. Click **More info → Run anyway** (once code signing is enabled in Phase 1, that disappears).

---

### 6.2 List B: What Is Needed on the Dev / Creation Machine (Only to Build & Generate)

#### Option 0 (Recommended Easiest Path): Zero Local Dev Installs!
Because **we (the AI agents)** write the Rust code, shaders, Blender scripts, and GitHub Actions workflow — and **GitHub Actions (`windows-latest`)** automatically compiles the Windows app, optimizes assets, packages the Velopack installer, and publishes it to GitHub Releases — **you do not actually have to install any developer tools on your own Windows PC** just to get playable builds! You simply download **`CatCompanion-win-Setup.exe`** from GitHub Releases (List A) and enjoy/test it (and run `Cat.exe --capture-qc-sheet` whenever you want to feed fresh real-GPU screenshots to your vision-capable AI model!).

#### Option 1: Minimal Local Windows Build & Preview Toolkit (~7–9 GB Total)
Install these **only** if you want to compile code locally, tweak the 3D scene interactively in Godot, or run Blender asset processing on your own Windows PC:

| Tool (Verified Late 2026) | Purpose | Download Size | Disk Installed | Who Uses It? |
| :--- | :--- | :---: | :---: | :--- |
| **Git for Windows** (`git-scm.com`) | Clone & sync the `zbr79/Cat` repo | ~65 MB | ~350 MB | You (or automated via CLI) |
| **Visual Studio Build Tools 2022/2026** *(only check "Desktop development with C++": MSVC + Windows 11 SDK)* | Required C++ linker (`link.exe`) for Rust on Windows | ~1.5–2.0 GB | ~4.5–6.0 GB | One-time install; Rust uses it silently |
| **Rust (`rustup-init.exe`, Rust `1.101+`)** | Compiles `cat-core`, `cat-gdext`, and `cat-launcher` | ~350 MB | ~1.2 GB | One-time install; scripts run `cargo` |
| **Godot Engine `4.8` Standard (Win64) + Export Templates** *(skip if Bevy `0.20` is chosen)* | 3D scene editor, shader preview, Windows `.exe` export | ~70 MB editor (+ ~950 MB full `.tpz` templates) | ~1.2 GB | Optional visual inspection + local export |
| **Blender `5.2 LTS` (Win64)** | Headless automated rig/bake/export of the 3D cat (`blender --background`) | ~350 MB | ~1.0 GB | Automated by our CLI scripts |
| **Tiny CLI Asset Tools** (`gltfpack`, `KTX-Software 4.4.2`, `opusenc`/FFmpeg) | Mesh optimization, KTX2 textures, Opus foley compression | ~25 MB total | ~60 MB | Auto-fetched by our `scripts/setup-dev.ps1` |
| **.NET 8/10 SDK + `vpk`** *(Optional — only to build installers locally)* | Runs Velopack `vpk pack` on your PC instead of GitHub Actions | ~200 MB | ~800 MB | Normally runs **only in GitHub CI** |

#### Option 2: Optional Local AI 3D Model Generation (Heavy — Usually NOT Needed Locally!)
If you want to run open-weights 3D generative AI models **offline on your own Windows PC** (see [`01-realistic-cat-model-and-ai-pipeline.md`](01-realistic-cat-model-and-ai-pipeline.md) for model quality comparisons):

| Local AI 3D Stack (Optional) | Disk Space Needed | GPU Requirement | Plain-English Recommendation |
| :--- | :---: | :---: | :--- |
| **Hi3DGen / TripoSG / TRELLIS.2-4B** (100% MIT sculpt/PBR stack) + **UniRig / SkinTokens** (MIT auto-skinning) + PyTorch/CUDA *(avoid Hunyuan3D 2.1 — license void in EU/UK/SK)* | **~20–35 GB** (weights: ~5.4–8 GB per 3D model + ~1.6–5.5 GB skinner + ~5 GB PyTorch/CUDA env) | NVIDIA RTX GPU with **8–24 GB VRAM** (`TripoSG` + `UniRig` run on **≥8 GB**; `Hi3DGen` ~16–17 GB; `TRELLIS.2-4B` 24 GB native, Linux/WSL2) | **Do NOT clutter your everyday Windows PC with this unless you own a 12–24 GB RTX card and want offline experimentation.** Instead, run heavy one-time 3D generation on a temporary cloud GPU (~\$2–5 total for 2–4 hours), export only the clean ~6–12 MB `.glb` + `.ktx2`, and keep your PC & shipped app 100% Python-free! |

### 6.3 Clear Division of Labor: What You Click vs. What We Handle

| Task | Who Handles It? | Effort for You |
| :--- | :--- | :--- |
| Writing Rust `cat-core`, Godot `gdext` bridge, fur/eye shaders, Velopack updater, crash-safe saves, `--capture-qc-sheet`, and GitHub Actions CI | **AI Agents (Us)** | Zero — automated in repo |
| Building Windows binaries, running 30-day sim tests, optimizing meshes/textures/Opus audio, packing Zstd deltas, publishing GitHub Releases | **GitHub Actions (`windows-latest`)** | Zero — runs automatically on `vX.Y.Z` tag |
| Downloading & installing the desktop cat on your Windows PC | **You** | Click **1 link** (`CatCompanion-win-Setup.exe`) once |
| Reviewing visual realism with a stronger vision-capable AI model | **You + Vision AI + Us** | Run `--capture-qc-sheet` (or grab CI sheet) → paste `qc-sheet.png` to your vision model → hand us its critique |
| Setting up Phase-1 Windows Code Signing (optional, when ready for public sharing) | **You (1-time ID click) + Us (CI config)** | Complete 1-time Azure Artifact Signing ID verification (or SignPath OSS application); we wire the entire GitHub Action |

---

## 7. Verified Late-2026 References & Sources

* **Velopack Framework (`v1.2.161` / `v1.3.39` pre-release):** [GitHub Releases](https://github.com/velopack/velopack/releases) · [Rust Crate (`docs.rs/velopack`)](https://docs.rs/velopack) · [Windows Packaging Overview](https://docs.velopack.io/packaging/operating-systems/windows) · [Delta Updates (Zstd)](https://docs.velopack.io/packaging/deltas) · [Update Sources](https://docs.velopack.io/integrating/update-sources) · [Preserving Files & Settings](https://docs.velopack.io/integrating/preserved-files)
* **Rust Self-Update & Cryptographic Verification:** [`self_update 1.0` (`crates.io`)](https://crates.io/crates/self_update) · [`minisign-verify 0.3.0`](https://docs.rs/crate/minisign-verify/latest) · [`ed25519-dalek 3.0.0`](https://docs.rs/crate/ed25519-dalek/latest) · [`rsign2`](https://github.com/jedisct1/rsign2)
* **Windows 11 Security, SmartScreen & Code Signing:** [Microsoft SmartScreen Reputation Guide (May 2026)](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) · [Azure Artifact Signing Overview & Pricing](https://azure.microsoft.com/en-us/products/artifact-signing) · [Artifact Signing Quickstart & Individual Eligibility (May 2026)](https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart) · [Azure Artifact Signing GitHub Action](https://github.com/Azure/artifact-signing-action) · [SignPath Foundation OSS Terms](https://signpath.org/terms.html) · [Microsoft Security Intelligence File Submission (WDSI)](https://www.microsoft.com/en-us/wdsi/filesubmission)
* **GitHub Releases, Runners & WinGet:** [GitHub Releases Storage & Bandwidth Quotas](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) · [GitHub-Hosted Runners Reference (2026)](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) · [GitHub Actions Pricing (2026)](https://docs.github.com/en/billing/reference/actions-runner-pricing) · [Microsoft `winget-create`](https://github.com/microsoft/winget-create)
* **Engine & Asset Toolchain (Late 2026):** [Godot `4.8` Stable Downloads](https://godotengine.org/download/windows/) · [Godot Exporting PCK & Patches](https://docs.godotengine.org/en/stable/tutorials/export/exporting_pcks.html) · [Godot Command-Line Screenshot Capture Analysis (Nov 2026)](https://www.openredsoftware.com/blog/godot-screenshot-command-line/) · [Direct3D 12 WARP Guide](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/directx-warp) · [`godot-rust/gdext`](https://github.com/godot-rust/gdext) · [Rust `1.101.0` Release Notes](https://blog.rust-lang.org/releases/latest/) · [Blender `5.2 LTS`](https://builder.blender.org/) · [`meshoptimizer` / `gltfpack`](https://github.com/zeux/meshoptimizer/releases) · [Khronos `KTX-Software` (`ktx create`)](https://github.com/KhronosGroup/KTX-Software/releases)
