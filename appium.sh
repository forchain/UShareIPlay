#!/bin/bash
# 注意：不使用 set -e —— 看门狗循环里单条命令失败不得终止整个脚本。
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ---------------------------------------------------------------------------
# 配置读取（系统 python3 + PyYAML，不依赖仓库 venv）
# ---------------------------------------------------------------------------
read_device_config() {
    local base_cfg="${1:-${ROOT_DIR}/config.yaml}"
    local local_cfg="${2:-${ROOT_DIR}/config.local.yaml}"
    local python_bin="${PYTHON_BIN:-}"
    local py_out

    if [[ -z "$python_bin" ]]; then
        if [[ -x "${ROOT_DIR}/.venv/bin/python3" ]]; then
            python_bin="${ROOT_DIR}/.venv/bin/python3"
        else
            python_bin="python3"
        fi
    fi

    py_out="$("$python_bin" - "$base_cfg" "$local_cfg" <<'PY'
import shlex
import sys
from pathlib import Path

try:
    import yaml
except ImportError as exc:
    sys.stderr.write(f"[appium.sh] PyYAML is required: {exc}\n")
    sys.exit(2)


def deep_merge(base, override):
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_yaml(path: Path, required: bool):
    if not path.exists():
        if required:
            sys.stderr.write(f"[appium.sh] config file not found: {path}\n")
            sys.exit(2)
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        sys.stderr.write(f"[appium.sh] failed to parse {path}: {exc}\n")
        sys.exit(2)
    if data is None:
        return {}
    if not isinstance(data, dict):
        sys.stderr.write(f"[appium.sh] root of {path} must be a mapping\n")
        sys.exit(2)
    return data


base_path = Path(sys.argv[1])
local_path = Path(sys.argv[2])

merged = load_yaml(base_path, required=True)
local_data = load_yaml(local_path, required=False)
if local_data:
    merged = deep_merge(merged, local_data)

device = merged.get("device")
if not isinstance(device, dict):
    sys.stderr.write("[appium.sh] missing or invalid 'device' section in config\n")
    sys.exit(2)

name = device.get("name")
if not isinstance(name, str) or not name.strip():
    sys.stderr.write("[appium.sh] missing or empty 'device.name' in config\n")
    sys.exit(2)

reconnect = device.get("reconnect")
if reconnect is None:
    reconnect = {}
if not isinstance(reconnect, dict):
    sys.stderr.write("[appium.sh] 'device.reconnect' must be a mapping\n")
    sys.exit(2)

def require_positive_int(mapping, key, default):
    val = mapping.get(key, default)
    if isinstance(val, bool) or not isinstance(val, int) or val < 1:
        sys.stderr.write(
            f"[appium.sh] invalid device.reconnect.{key}: {val!r} (expected a positive integer)\n"
        )
        sys.exit(2)
    return val


enabled = bool(reconnect.get("enabled", True))
interval = require_positive_int(reconnect, "interval_seconds", 30)
probe_timeout = require_positive_int(reconnect, "probe_timeout_seconds", 15)
connect_timeout = require_positive_int(reconnect, "connect_timeout_seconds", 15)
verify_timeout = require_positive_int(reconnect, "verify_timeout_seconds", 30)
failure_threshold = require_positive_int(reconnect, "failure_threshold", 2)

values = {
    "DEVICE_ENDPOINT": name.strip(),
    "RECONNECT_ENABLED": "true" if enabled else "false",
    "RECONNECT_INTERVAL_SECONDS": str(interval),
    "RECONNECT_PROBE_TIMEOUT_SECONDS": str(probe_timeout),
    "RECONNECT_CONNECT_TIMEOUT_SECONDS": str(connect_timeout),
    "RECONNECT_VERIFY_TIMEOUT_SECONDS": str(verify_timeout),
    "RECONNECT_FAILURE_THRESHOLD": str(failure_threshold),
}
for k, v in values.items():
    print(f"{k}={shlex.quote(v)}")
PY
    )" || return $?

    eval "$py_out"
}

# ---------------------------------------------------------------------------
# ADB 传输层原子动作（永远带精确 serial）
# ---------------------------------------------------------------------------
adb_state() {
    local serial="$1"
    adb -s "$serial" get-state 2>/dev/null || true
}

adb_alive() {
    local serial="$1"
    local probe_timeout="${2:-${RECONNECT_PROBE_TIMEOUT_SECONDS:-15}}"
    timeout "$probe_timeout" adb -s "$serial" shell true >/dev/null 2>&1
}

adb_connect_once() {
    local serial="$1"
    local connect_timeout="${2:-${RECONNECT_CONNECT_TIMEOUT_SECONDS:-15}}"
    timeout "$connect_timeout" adb connect "$serial"
}

adb_disconnect() {
    local serial="${1:-}"
    if [[ -z "$serial" ]]; then
        echo "[adb-watchdog] refusing to run adb disconnect without explicit serial" >&2
        return 1
    fi
    adb disconnect "$serial" >/dev/null 2>&1 || true
}

adb_repair() {
    local serial="$1"
    local prev_state="${2:-unknown}"
    local connect_timeout="${3:-${RECONNECT_CONNECT_TIMEOUT_SECONDS:-15}}"
    local verify_timeout="${4:-${RECONNECT_VERIFY_TIMEOUT_SECONDS:-30}}"
    local start_ts="$SECONDS"
    local deadline=$((start_ts + verify_timeout))
    local state

    echo "[adb-watchdog] repair start: endpoint=${serial} state=${prev_state}"
    adb_disconnect "$serial"
    adb_connect_once "$serial" "$connect_timeout" >/dev/null 2>&1 || true

    while (( SECONDS <= deadline )); do
        state="$(adb_state "$serial")"
        if [[ "$state" == "device" ]]; then
            echo "[adb-watchdog] repair ok: endpoint=${serial} elapsed=$((SECONDS - start_ts))s"
            return 0
        fi
        sleep 1
    done

    echo "[adb-watchdog] repair failed: endpoint=${serial} elapsed=$((SECONDS - start_ts))s"
    return 1
}

# ---------------------------------------------------------------------------
# 传输层看门狗（稳态零输出）
# ---------------------------------------------------------------------------
watchdog_loop() {
    local serial="$1"
    local interval="${2:-${RECONNECT_INTERVAL_SECONDS:-30}}"
    local probe_timeout="${3:-${RECONNECT_PROBE_TIMEOUT_SECONDS:-15}}"
    local connect_timeout="${4:-${RECONNECT_CONNECT_TIMEOUT_SECONDS:-15}}"
    local verify_timeout="${5:-${RECONNECT_VERIFY_TIMEOUT_SECONDS:-30}}"
    local failure_threshold="${6:-${RECONNECT_FAILURE_THRESHOLD:-2}}"
    local max_iterations="${7:-0}"
    local consecutive_failures=0
    local iterations=0
    local state

    while true; do
        sleep "$interval"
        state="$(adb_state "$serial")"
        if [[ "$state" != "device" ]]; then
            adb_repair "$serial" "${state:-missing}" "$connect_timeout" "$verify_timeout" || true
            consecutive_failures=0
        elif adb_alive "$serial" "$probe_timeout"; then
            consecutive_failures=0
        else
            consecutive_failures=$((consecutive_failures + 1))
            if (( consecutive_failures >= failure_threshold )); then
                echo "[adb-watchdog] probe failed ${consecutive_failures}/${failure_threshold}: endpoint=${serial}"
                adb_repair "$serial" "$state" "$connect_timeout" "$verify_timeout" || true
                consecutive_failures=0
            fi
        fi

        if (( max_iterations > 0 )); then
            iterations=$((iterations + 1))
            if (( iterations >= max_iterations )); then
                return 0
            fi
        fi
    done
}

# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
WATCHDOG_PID=""

cleanup_watchdog() {
    if [[ -n "$WATCHDOG_PID" ]]; then
        pkill -P "$WATCHDOG_PID" 2>/dev/null || true
        kill "$WATCHDOG_PID" 2>/dev/null || true
        wait "$WATCHDOG_PID" 2>/dev/null || true
        WATCHDOG_PID=""
    fi
}

run_appium_supervised() {
    local restart_delay="${APPIUM_RESTART_DELAY:-5}"
    local max_restart_delay="${APPIUM_MAX_RESTART_DELAY:-60}"
    local healthy_uptime="${APPIUM_HEALTHY_UPTIME:-60}"
    local current_delay="$restart_delay"
    local stop_requested=0

    trap 'stop_requested=1; cleanup_watchdog' INT TERM

    while true; do
        local start_ts="$SECONDS"
        local exit_code=0
        appium --allow-insecure=*:adb_shell,*:chromedriver_autodownload || exit_code=$?

        if (( stop_requested == 1 )); then
            cleanup_watchdog
            return "$exit_code"
        fi

        if (( exit_code == 0 )); then
            cleanup_watchdog
            return 0
        fi

        local uptime="$((SECONDS - start_ts))"
        if (( uptime >= healthy_uptime )); then
            current_delay="$restart_delay"
        fi

        echo "[appium.sh] appium 异常退出 (exit_code=${exit_code}, uptime=${uptime}s)，${current_delay}s 后自动重启..."
        sleep "$current_delay"

        if (( stop_requested == 1 )); then
            cleanup_watchdog
            return 143
        fi

        current_delay=$((current_delay * 2))
        if (( current_delay > max_restart_delay )); then
            current_delay="$max_restart_delay"
        fi
    done
}

main() {
    read_device_config || return $?

    # 首次连接失败不终止脚本：Appium 仍需启动，看门狗负责后续修复
    if ! adb_connect_once "$DEVICE_ENDPOINT" "$RECONNECT_CONNECT_TIMEOUT_SECONDS" >/dev/null 2>&1; then
        echo "[adb-watchdog] initial connect failed: endpoint=${DEVICE_ENDPOINT} (continuing)"
    fi

    trap cleanup_watchdog EXIT

    if [[ "$RECONNECT_ENABLED" == "true" ]]; then
        watchdog_loop \
            "$DEVICE_ENDPOINT" \
            "$RECONNECT_INTERVAL_SECONDS" \
            "$RECONNECT_PROBE_TIMEOUT_SECONDS" \
            "$RECONNECT_CONNECT_TIMEOUT_SECONDS" \
            "$RECONNECT_VERIFY_TIMEOUT_SECONDS" \
            "$RECONNECT_FAILURE_THRESHOLD" &
        WATCHDOG_PID=$!
    fi

    run_appium_supervised
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    main "$@"
fi
