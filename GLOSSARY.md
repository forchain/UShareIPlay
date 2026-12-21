# UShareIPlay

UShareIPlay controls Soul App party rooms and QQ Music playback through chat-driven automation. This glossary names the domain concepts used when discussing behavior across room, music, user, and timer workflows.

## Language

**Seat Management**:
All behavior around Soul App party seats, including reservation policy, occupancy checks, automatic seating on entry, taking seats, removing occupants, passive seat observation, seat change detection, user-specific seat event triggers, and preparing seat UI state when another workflow depends on the seat panel.
_Avoid_: Seat command, seating helper, seat UI layer

**Seat Observation**:
The passive detection of party room seat occupancy via page-source DOM structure (avatar sub-image count, ClState presence, and empty seat placeholders) across visible desks regardless of pixel height, incremental profile inspection on state changes, conditional full expansion when the room focus count diverges from the known seats, and maintenance of the complete room seat snapshot.
Occupancy comes from the seat DOM: an occupied seat renders ClState with its medal/focus-time widgets and several avatar sub-images, an empty one renders the 点击入座 placeholder with a single image. The seat label shows the **seat number** on a normal user's occupied seat and the role text (群主/管理) on an officer's seat, and is absent on an empty seat — so a nickname is never in the seat DOM, and the only way to identify an occupant is to open their avatar card. Desk index anchoring trusts only pure-number labels that pair as a desk (left odd, right = left + 1). When no label anchors the band of visible desks, they are left unmapped rather than guessed, and a change whose destination is unknown triggers a full expansion rescan to resolve occupant identities and dispatch user-specific Seat Event Hooks.
Evidence ranks by provenance, never by which one was recorded first: an identity read this round (label text, avatar card) outranks one inherited from the previous snapshot, and a render confirmed as the stale leftover of a relocation is remembered as stale — otherwise a move inside the viewport re-litigates itself every round and the ledger flips between the two seats.
_Avoid_: Seat poller, desk scraper, seat clicker

**Seat Event Hooks**:
User-configured commands that automatically execute via `:focus add` when a specific user's seat/focus state changes (taking a seat, leaving a seat, or relocating to another seat). Triggers are isolated to the specific user whose occupancy changed and never fire for unrelated occupants. Hook commands substitute `{username}`, `{seat}` (the new seat, for a relocation) and `{action}` — one of `sit_down`, `leave_seat`, `move_seat`.
_Avoid_: Seat trigger, seat callback script

**Party Seat (座位)**:
One of the 12 numbered seating positions across 6 desks in a Soul App party room where users can sit (`sit_down`, `leave_seat`, `move_seat`). Seated occupants do not appear in the room's online user list. Sitting in a party seat is spatial occupancy and has no relation to microphone or voice activity.
_Avoid_: Mic spot, mic position, on-mic, 麦位, 在麦, 上麦 (when referring to being seated)

**Microphone State / On-Mic (麦位 / 上麦)**:
The active voice broadcast state when a user unmutes to speak or is announced by the room as speaking (e.g. system notification "XXX 已上麦" triggering `PlaybackMuting`). Only users who have unmuted to speak occupy a microphone state.
_Avoid_: Calling a party seat a mic spot (麦位), calling sitting down getting on mic (上麦)

**User Naming Domains**:
The two names one person carries: the **visible name** (分身名) — the only nickname Soul App renders in the room (seat avatar card, online list, chat line) — and the **canonical name** (主账号名) — the `users.username` record that `UserDAO` transparently resolves every alias to, and the identity that all ID-bound configuration hangs on (event hooks, seat reservations, keywords, memory, levels). A Soul-visible name and a canonical name are different strings for the same person, so any username parameter must be resolved by naming domain before use: canonical for DB reads/writes, visible for every Soul UI lookup, and identity-based (never string equality) when a UI-read name is compared with a caller-supplied one.
_Avoid_: nickname mismatch workaround, alias string hack, display-name fudge

**Room Name**:
The combined Soul App party room name `{theme}｜{title}`, its shared cooldown, pending theme/title state, the single UI write, and notice restoration. Owned by `RoomProfileManager`, which is also the sole owner of the drawer session holding it.
_Avoid_: ThemeManager, TitleManager, RoomNameManager (legacy adapters)

**Command Execution**:
All behavior that turns runtime queue entries or scanned chat rows into command outcomes, including command detection, normalization, routing, execution, configured command retries, per-form privilege gating, and response delivery.
_Avoid_: Command parser, queue drainer, chat command handler

**Command Level**:
The privilege threshold that gates one command form. A command declares a top-level `level` plus optional `subcommands` rules that override it per call shape: the no-arg form (`''`), a named form keyed by the first parameter, and the wildcard form (`'*'`) covering every other parameterised call. The gate and the natural-language prompt read the same policy from `core/roles.py`, so a read-only form stays open to low-level users while its state-changing form remains restricted.
_Avoid_: Command tier, subcommand permission, per-parameter privilege

**Event Processing**:
All behavior that describes and reacts to the current app screen, including page-source readiness, screen classification, event priority, UI-busy suppression, and unknown-page recovery.
_Avoid_: Event loop, page-source helper, fallback navigation

**Chat Intake**:
The pure classification and normalization boundary for raw chat text and runtime queue grammar. It turns a single raw chat line into a frozen, typed result (user enter/return, keyword mention, command, or plain chat with optional Quoted Message context) and expands `;`-separated queue text with `{user_name}` substitution, silent-prefix detection, and private-reply detection. Chat Intake isolates Quoted Message content from command prefixes and mention triggers so that historical references do not cause accidental execution. Chat Intake has no side effects and owns the regex families so that CommandManager, MessageManager, MessageContentEvent, and KeywordManager do not duplicate them.
_Avoid_: Message parser, chat classifier, command matcher

**Quoted Message**:
The referenced message snippet (author and content) attached to a chat line when a user replies to an earlier room message. It enriches downstream conversational context and log history while remaining strictly isolated from command and trigger dispatching.
_Avoid_: Reply view, quote text, referenced bubble

**E2E Session**:
One owned run of UShareIPlay validation, including the service and every helper process that can contend for its Android/Appium target.
_Avoid_: Test PID, runner process

**Device Lease**:
The machine-wide ownership record that grants one E2E Session exclusive use of a shared Android/Appium target.
_Avoid_: Lock file, local PID

**Virtual Audio Device**:
An Android Emulator instance that replaces the physical Android target for UShareIPlay and supplies a playback-to-microphone audio path.
_Avoid_: Emulator, virtual machine, test device

**Rooted Emulator Experiment**:
A disposable candidate Virtual Audio Device used to test Android-side microphone substitution with elevated Android privileges; it is experimental and is not the production backend.
_Avoid_: Rooted production emulator, modified host audio

**Rooted Emulator Harness**:
The idempotent automation boundary that provisions, modifies, exercises, diagnoses, and safely rebuilds a Rooted Emulator Experiment while retaining its evidence; manual deployment is outside this boundary.
_Avoid_: Setup notes, manual root procedure

**APK Source Device**:
An explicitly selected authorized Android device used only to extract version-pinned application APKs for a Rooted Emulator Experiment; its application data and credentials are out of scope.
_Avoid_: Production device, account mirror

**Acceptance Gate**:
A falsifiable stage boundary that must pass its required positive and negative evidence before the next audio implementation stage is attempted.
_Avoid_: Smoke test, subjective check

**Microphone Injection**:
Replacing the microphone frames observed by the target Android app with deterministic audio, without claiming that Android playback has been routed through the system microphone device.
_Avoid_: Audio loopback, speaker routing

**Rooted Process Hook**:
A guest-only native instrumentation mechanism attached to one Android application process to implement Microphone Injection; its success for an AudioRecord Probe does not establish Target App Verification.
_Avoid_: System audio route, host hook

**Live Audio Bridge**:
A continuous PCM path that carries currently playing QQ Music audio into the microphone frames consumed by Soul without an intermediate recording file; it prioritizes continuity and bounded buffering over low latency.
_Avoid_: Real-time bridge, file playback

**Synthetic Playback Source**:
A disposable Android player used to emit deterministic PCM through the normal playback path while validating a Live Audio Bridge independently of QQ Music login, catalog access, or app-specific behavior.
_Avoid_: Fake QQ Music, test recording file

**AudioRecord Probe**:
A small disposable Android test client that opens the microphone, records raw frames, and exposes deterministic artifacts for validating Microphone Injection independently of Soul's room and permission workflow.
_Avoid_: Soul test, production verifier

**Target App Verification**:
The separate confirmation that a candidate Microphone Injection route works inside Soul after the AudioRecord Probe has passed.
_Avoid_: Generic loopback proof

**Audio Loopback Verification**:
The first-stage black-box proof that audio generated by an Android app is captured through the Virtual Audio Device microphone. It requires a passing deterministic signal test, a failing no-loopback control, and retained raw artifacts; it is distinct from proving that Soul's production voice SDK uses that microphone.
_Avoid_: Soul audio verification, DSP smoke test

**Host Audio Loopback**:
The host-managed route that sends the Virtual Audio Device playback back to its host-microphone input. BlackHole 2ch is the macOS implementation; PipeWire is the Linux implementation.
_Avoid_: Audio HAL hook, rooted audio router, AVD system modification

**Root Fallback**:
Audio-routing work inside a disposable, rootable Virtual Audio Device after the supported Host Audio Loopback has failed with retained verification evidence. It never includes weakening the host operating system's security controls.
_Avoid_: Primary audio route, host system modification

**Natural Language Command Resolution**:
The intent translation boundary that resolves unstructured `@我` mentions into concrete commands or conversational replies via an LLM when no registered keyword matches. It enriches the prompt with the speaker's level, system command schemas, and playback context, enforces strict JSON schema extraction, and gracefully falls back to the default keyword on timeouts, parse failures, or disabled LLM state.
_Avoid_: Chatbot, AI agent, prompt helper

**One-Click Installer**:
The idempotent provisioning boundary and entry point (`install.sh`) that establishes a complete UShareIPlay runtime on Ubuntu Linux and development/runtime environment on macOS. It bootstraps system prerequisites, clones/updates the repository, provisions the Virtual Audio Device and Host Audio Loopback (on Linux), installs application packages, configures Appium, and registers Persistent ADB Port Forwarding.
_Avoid_: Setup helper, install script, deploy tool

**Persistent ADB Port Forward**:
The host-level NAT DNAT/FORWARD routing mechanism and lifecycle supervisor that maps incoming host ADB traffic (port 5555) to the internal Virtual Audio Device container across container IP renewals, service restarts, and host reboots.
_Avoid_: Adb tunnel, port map helper, adb forwarder

**ADB Endpoint**:
The network address that reaches the Android target over ADB (`host:port`), declared once as `device.name` in the effective configuration and shared by the Appium startup script and the service, so both address the same device by the same string. For a wireless device the endpoint is also the serial under which ADB registers that device; a USB device's serial is a hardware identifier instead, not an endpoint.
_Avoid_: ADB address, device address, udid, serial number

**Transport Recovery**:
Restoring the ADB transport between the ADB server and the device — detecting that the link no longer answers, then forcing a fresh handshake by disconnecting the endpoint before connecting it again. It is a link-level concern owned by the Appium startup script, distinct from Session Recovery and from Persistent ADB Port Forward, which routes a host port to a container rather than maintaining a device link.
_Avoid_: Reconnect, adb recovery, link retry

**Session Recovery**:
Restoring the automation session after the Appium session is lost — discarding the invalid driver, creating a new session against the same ADB Endpoint, and replaying the interrupted read. It assumes the transport is already healthy, so it cannot succeed on its own while the device is unreachable.
_Avoid_: Driver reinit, session reinit, recovery retry

**User Memory System**:
The dual-layer personalized memory architecture comprising per-user `@群主` Chat Logs, Short-Term Memory (unconsolidated messages since the last update cursor), and Long-Term Memory (structured JSON containing Immutable Directives such as user honorifics/hard preferences and an Evolving Profile). It injects relevant memory into Natural Language Command Resolution during active conversations.
_Avoid_: Chat history cache, user notes, prompt memory

**Memory Consolidation**:
The decoupled, low-priority background distillation pipeline triggered by room lifecycle events (room creation, room closure) and user presence events (user enter, user exit). It evaluates users against a minimum unsummarized message threshold, invokes an LLM to incrementally refine the user's Long-Term Memory without modifying Immutable Directives unless explicitly instructed by the user, and advances the consolidation timestamp cursor upon success.
_Avoid_: Memory sync, log summarizer, batch updater

**Playlist Context**:
The room's record of the continuous queue that is currently playing — its type (`list_mode`), its owner (`player_name`), its full name (`current_playlist_name`), and the room title/topic adopted with it. It is written only by `PlaylistAdoption.adopt()`, and only by continuous queues (favorites, radar, playlist, singer, album, radio). A single-song request (`:play <song>`) is an **interlude** inside the queue that is already playing, not a new queue: QQ Music keeps advancing the radio/playlist afterwards, so the interlude writes nothing to the playlist context.
_Avoid_: Now-playing metadata, song mode, playlist lock

**Next Queue**:
An ad-hoc playback queue accumulated by one or more users requesting `:next <song>`, tracked by a pending track counter and a set of contributors layered alongside the active **Playlist Context**. Each successful `:next` increments the pending count and records the requester, each observed track transition decrements the count until it clears, and switching to a new continuous queue clears it.
_Avoid_: Temp playlist, next-song cache, ad-hoc song lock

**Playlist Guard**:
The protection gate that blocks playback-interrupting commands when a non-privileged user's continuous **Playlist Context** or **Next Queue** is active and at least one protected contributor (or their avatar) remains in the room. Non-interrupting commands (such as `:next` and room/chat actions) bypass the guard, while human operators (room owner, admins) and active contributors themselves can override it.
_Avoid_: Song protection lock, timer blocker, music mutex

**Playback Muting**:
The microphone lifecycle guard that closes the bot's mic for the duration of a song-switching operation — from the start of a play/skip command until Android MediaSession confirms the new track is playing — and then safely restores microphone activity. It does not mute during steady-state playback.
_Avoid_: Temporary mute, anti-noise hack, mic delay script

**Composition Root Dependency Injection**:
The architectural boundary where `AppController` centralizes instantiation and constructor-injects dependencies (`SoulHandler`, managers) into all protected singletons at startup. Lazy imports are forbidden except for verified, documented circular dependencies (see ADR-0009).
_Avoid_: Lazy singleton lookup, runtime service locator, global state sniffing

**Protected Singleton Contract**:
The strict instantiation gate enforced by `SingletonMeta` where protected services can only be created via `Service.initialize(...)` and direct constructor invocation (`Service()`) raises `SingletonError`. External callers look up services exclusively via `Service.instance()`.
_Avoid_: Unprotected singleton, direct instantiator, ad-hoc singleton pattern

**Config View**:
The typed read interface over the configuration mapping, defined in `core/config_view.py`. A root view (`ConfigView`) covers the whole of `config.yaml`; a section view (`ConfigSectionView`) covers one application section (`soul`, `qq_music`). Views wrap the underlying mapping instead of copying it, so hot reload mutates that mapping in place and every view instance — including section views already handed to handlers and managers — keeps its object identity across a reload, and no consumer needs rewiring. A view is not a dict: there is no `view[...]` and no `view.get(...)`; values come from `.value()` / `.require()` / `.element()`, so "which segment am I reading" is visible at the call site. Missing required selectors fail at startup in the composition root (`MissingElementKey`) instead of mid-session. Element selectors have a single source: they live only in `config.yaml`, and `config.local.yaml` overrides of element definitions are rejected outright.
_Avoid_: raw config dict, config dict probing, dual-shape config access

**Locator**:
The value object that wraps one UI selector, defined in `core/config_view.py`. It classifies the selector as XPath (a `//` prefix) or an Android resource-id, produces the Appium locator tuple `(by, value)`, builds the absolute (`//*[@resource-id='…']`) and relative-child (`.//*[@resource-id='…']`) XPath forms, and answers whether a parsed XML node is the element the selector points at. The classification rule lives in exactly one place instead of being restated per module.
_Avoid_: raw selector string, xpath prefix check, element id fallback
