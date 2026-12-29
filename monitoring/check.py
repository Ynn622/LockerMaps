"""每日檢查。PYTHONPATH=backend python monitoring/check.py 可在本機試跑。"""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import requests

from services import locker


def counts(rows, source):
    if not rows:
        raise ValueError("沒有站點資料")
    result = {}
    for row in rows:
        name = row["station"].strip()
        if not name or not row["details"]:
            raise ValueError(f"{name} 缺少站名或明細")
        result.setdefault(name, 0)
        for detail in row["details"]:
            total, empty = detail["total"], detail["empty"]
            if source != "TRA":
                if type(total) is not int or total < 0:
                    raise ValueError(f"{name} 總數異常 {total}")
                result[name] += total
            if source != "KRTC" and (
                type(empty) is not int or empty < 0 or (total is not None and empty > total)
            ):
                raise ValueError(f"{name} 空櫃數異常 {empty}/{total}")
    return result


def compare(source, old, new, error, warn, notice):
    for name, total in old.items():
        if name not in new:
            error(f"{source} {name} 站點消失")
        elif new[name] != total:
            report = error if new[name] < total else warn
            report(f"{source} {name} 櫃位 {total} → {new[name]}")
    for name in new.keys() - old.keys():
        notice(f"{source} 新增 {name}（{new[name]} 格）")


def check_render(response, expected, error, warn):
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or not rows:
        raise ValueError("未取得站點清單")
    groups = {}
    for row in rows:
        groups.setdefault(row["type"], []).append(row)
        lat, lng = row.get("lat"), row.get("lng")
        try:
            valid = 21 <= float(lat) <= 27 and 118 <= float(lng) <= 123
        except (ValueError, TypeError):
            valid = False
        if not valid:
            warn(f'Render {row["type"]} {row["station"]} GPS 異常 ({lat}, {lng})')
    actual = {source: counts(items, source) for source, items in groups.items()}
    for source, stations in expected.items():
        if source == "TRA":
            if not actual.get(source):
                error("Render TRA 沒有站點資料")
            continue
        for name, total in stations.items():
            found = actual.get(source, {}).get(name)
            # /Locker 會移除與場館重複的北捷資料，場館備援則標為 MRT。
            if source == "MRT" and name in ("貓空纜車", "北投會館") and name in expected.get("Storeasy", {}):
                continue
            if source == "Storeasy" and found is None:
                found = actual.get("MRT", {}).get(name)
            if found is None or found < total:
                value = "無資料" if found is None else found
                error(f"Render {source} {name} 應有 {total} 格，取得 {value}")


def run(folder):
    previous = folder / "previous/counts.json"
    old = json.loads(previous.read_text()) if previous.exists() else None
    current = {}
    issues = []

    def error(msg):
        issues.append(("error", msg))

    def warn(msg):
        issues.append(("warning", msg))

    def notice(msg):
        issues.append(("notice", msg))

    sources = {
        "MRT": lambda: locker.getMRTLockerData(warn),
        "TRA": lambda: locker.getTRALockerData(warn),
        "OWL": locker.getOWLockerData,
        "Storeasy": lambda: locker.getFacilityLockerData(warn),
        "KRTC": locker.getKRTCLockerData,
    }
    summary = ["## 每日置物櫃檢查", "|來源|站點|櫃格|取得耗時|", "|---|---:|---:|---:|"]
    if old is None:
        notice("無前次紀錄或手動重設，本次通過後建立基準")
    for source, fetch in sources.items():
        started = perf_counter()
        elapsed = None
        station_count = total = "—"
        try:
            rows = fetch()
            elapsed = perf_counter() - started
            stations = counts(rows, source)
            current[source] = stations
            station_count = len(stations)
            if source != "TRA":
                total = sum(stations.values())
                if old is not None:
                    compare(source, old[source], stations, error, warn, notice)
        except Exception as exc:
            error(f"{source} 檢查失敗 {exc}")
        duration = f"{elapsed:.3f} 秒" if elapsed is not None else f"{perf_counter() - started:.3f} 秒（失敗）"
        summary.append(f"|{source}|{station_count}|{total}|{duration}|")

    base = os.getenv("RENDER_URL") or "https://lockermaps.onrender.com"
    summary.append("")
    started = perf_counter()
    try:
        response = requests.get(
            base.rstrip("/") + "/Locker",
            headers={"X-Locker-Monitor": "daily-check"},
            timeout=90,
        )
        summary.append(f"Render `GET /Locker` 回應時間 **{perf_counter() - started:.3f} 秒**（HTTP {response.status_code}）")
        check_render(response, current, error, warn)
    except (requests.Timeout, requests.ConnectionError) as exc:
        error(f"Render 請求失敗，耗時 {perf_counter() - started:.3f} 秒 {exc}")
    except Exception as exc:
        error(f"Render 檢查失敗 {exc}")

    summary.append("")
    for level, message in issues:
        safe = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::{level}::{safe}")
        summary.append(f"- **{level}** {message}")
    report = "\n".join(summary)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(report)
    else:
        print(report)
    if any(level == "error" for level, _ in issues):
        return 1
    current.pop("TRA")
    (folder / "counts.json").write_text(json.dumps(current, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        raise SystemExit(run(Path(os.getenv("RUNNER_TEMP", temp))))
