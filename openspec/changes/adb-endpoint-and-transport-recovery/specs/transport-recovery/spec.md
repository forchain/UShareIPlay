## ADDED Requirements

### Requirement: The Appium startup script owns transport recovery
`appium.sh` SHALL run a background watchdog that maintains the ADB transport to the
configured endpoint while Appium is running. The watchdog SHALL exit together with
Appium and SHALL NOT leave an orphan loop behind.

#### Scenario: Watchdog lifetime matches Appium
- **WHEN** `appium.sh` starts the watchdog in the background
- **THEN** the watchdog SHALL terminate when Appium exits
- **AND** no watchdog process SHALL remain after the script returns

### Requirement: Transport liveness is probed, not merely inspected
The watchdog SHALL determine link health by an actual round trip to the device,
because a registered transport can remain listed as `device` while no longer
responding. A transport state query alone SHALL NOT be sufficient evidence of health.

#### Scenario: Registered but unresponsive transport is detected
- **WHEN** the endpoint is listed with state `device` but a bounded liveness probe
  does not return within its timeout
- **THEN** the watchdog SHALL count that as a failed probe

#### Scenario: Healthy transport produces no action
- **WHEN** the liveness probe succeeds
- **THEN** the watchdog SHALL reset its failure counter and SHALL NOT issue any
  `adb disconnect` or `adb connect`

### Requirement: Transport repair rebuilds the transport
When the watchdog decides the link is broken, it SHALL force a fresh handshake by
disconnecting the endpoint before connecting it again. Re-issuing `adb connect`
against an already-registered transport SHALL NOT be treated as a repair, because it
is a no-op.

#### Scenario: Broken link is repaired
- **WHEN** the endpoint is unusable, or its liveness probe has failed
  `failure_threshold` consecutive times
- **THEN** the watchdog SHALL run `adb disconnect` for that endpoint followed by
  `adb connect` for the same endpoint
- **AND** it SHALL verify the endpoint reports state `device` within
  `verify_timeout_seconds`

#### Scenario: Repair failure does not stop the watchdog
- **WHEN** a repair attempt fails to bring the endpoint back
- **THEN** the watchdog SHALL log the failure and continue probing on the next cycle

### Requirement: Repair never touches other devices
Every `adb disconnect` SHALL name the exact configured endpoint. Operations that would
affect other transports — bare `adb disconnect`, `adb kill-server`, `adb start-server` —
SHALL NOT be used, because the same host may carry other ADB transports that are in
use.

#### Scenario: Only the configured endpoint is disconnected
- **WHEN** the watchdog performs a repair
- **THEN** the recorded `adb` invocations SHALL contain `disconnect` with the
  configured endpoint as its argument and SHALL NOT contain a bare `disconnect`

#### Scenario: Unrelated transports survive a repair
- **WHEN** a repair is performed on the configured endpoint
- **THEN** every other transport present in `adb devices` SHALL remain present

### Requirement: Watchdog logging is behaviour-triggered
The watchdog SHALL emit output only when it acts — a repair attempt starting, a repair
succeeding, a repair failing, or the failure threshold being reached — and SHALL stay
silent while the link is healthy.

#### Scenario: Steady state is silent
- **WHEN** probes keep succeeding
- **THEN** the watchdog SHALL produce no output

#### Scenario: Repair is announced
- **WHEN** a repair attempt starts and finishes
- **THEN** the watchdog SHALL report the endpoint, the prior observed state, and the
  outcome

### Requirement: Recovery parameters are configuration
The watchdog's interval, probe timeout, connect timeout, verify timeout, failure
threshold, and enabled flag SHALL be supplied by configuration rather than hardcoded,
so an operator can tune them without editing the script.

#### Scenario: Parameters come from configuration
- **WHEN** `device.reconnect` supplies a non-default interval or threshold
- **THEN** the watchdog SHALL use those values instead of its built-in defaults
