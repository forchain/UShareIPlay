## ADDED Requirements

### Requirement: ADB endpoint has a single source of truth
The ADB endpoint used to reach the Android device SHALL be declared exactly once, in
`device.name` of the effective configuration (`config.yaml` deep-merged with
`config.local.yaml`). `appium.sh` SHALL NOT contain a hardcoded device address, and
`AppContainer` SHALL continue to consume the same key as the W3C `deviceName`
capability, so the script and the service always address the same device by the same
string.

#### Scenario: Script reads the endpoint from configuration
- **WHEN** `appium.sh` starts
- **THEN** it SHALL obtain the endpoint from the merged `device.name` and use that
  exact string for `adb connect`
- **AND** it SHALL NOT contain any literal device address of its own

#### Scenario: Service and script agree on one transport
- **WHEN** the endpoint `E` is configured and the device is reachable
- **THEN** `adb devices` SHALL list exactly one transport whose serial equals `E`
- **AND** the `deviceName` capability sent to Appium SHALL equal `E`

#### Scenario: Machine-specific endpoint lives in the local overlay
- **WHEN** a machine needs a different endpoint than the committed baseline
- **THEN** the override SHALL be written to `config.local.yaml` under `device.name`
- **AND** `config.local.yaml` SHALL remain gitignored and uncommitted

### Requirement: Configuration read failures are fatal
`appium.sh` SHALL fail fast when the effective configuration cannot supply the
endpoint. It SHALL NOT guess, default, or fall back to a literal address.

#### Scenario: Baseline file is missing or malformed
- **WHEN** `config.yaml` is missing or cannot be parsed as YAML
- **THEN** `appium.sh` SHALL print an explicit error and exit with a non-zero status

#### Scenario: Device section is absent or incomplete
- **WHEN** the effective configuration has no `device` section, or no `device.name`
- **THEN** `appium.sh` SHALL print an explicit error and exit with a non-zero status

#### Scenario: Local overlay is absent or empty
- **WHEN** `config.local.yaml` does not exist, or exists but is empty
- **THEN** the effective configuration SHALL equal `config.yaml` alone, with no error

### Requirement: Script merge semantics match the service
The endpoint and recovery parameters read by `appium.sh` SHALL be identical to the
values the running service would read for the same pair of files. Nested mappings
SHALL merge recursively so that a local override of one sub-key preserves its
siblings.

#### Scenario: Nested override preserves siblings
- **WHEN** `config.local.yaml` overrides only `device.reconnect.interval_seconds`
- **THEN** the effective `device` mapping SHALL keep every other `device` sub-key
  from `config.yaml`, including `device.name`

#### Scenario: Script and service agree
- **WHEN** the same `config.yaml` and `config.local.yaml` pair is read
- **THEN** the effective `device` mapping produced by `appium.sh` SHALL equal the
  `device` mapping produced by `ConfigLoader.load_config()`
