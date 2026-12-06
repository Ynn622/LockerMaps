import fcntl
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Lock
from time import monotonic
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from util.logger import Color, Log


STOREASY_SITE_CODES = frozenset(
    code.strip()
    for code in os.getenv("STOREASY_SITE_CODES", "EL012,S051,EL002,EL034").split(",")
    if code.strip()
)
STOREASY_CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "storeasy"
STOREASY_ORIGIN = "https://www.storeasy.com.tw"
STOREASY_POST_WORKERS = 3

ACTION_REFERENCE = re.compile(
    r"""createServerReference\)?\(\s*["']([a-f0-9]{40,64})["']\s*,"""
    r"""\s*[\w$.]+\.callServer\s*,\s*[^,)]*\s*,\s*[\w$.]+\.findSourceMapURL\s*,"""
    r"""\s*["'](getElockerRegions|getElockerLiveStatus)["']"""
)
ACTION_CACHE_SECONDS = 24 * 60 * 60
ACTION_RETRY_SECONDS = 5 * 60
action_lock = Lock()
action_ids = {"getElockerLiveStatus": "40bb3b493d753fee09bd76a2cce6eb37c7407f7e5f"}
action_checked_at = float("-inf")

VENUE_NAMES = {
    "501": ("台北小巨蛋", ["小巨蛋內"]),
    "521": ("貓空纜車", ["貓空纜車"]),
    "522": ("兒童新樂園", ["兒童新樂園內"]),
    "523": ("北投會館", []),
}


def get_storeasy_catalogs():
    """Cache both public catalogues on disk and attempt one refresh per Taipei day."""
    STOREASY_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = STOREASY_CACHE_DIR / "catalogs.json"
    with (STOREASY_CACHE_DIR / "catalogs.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            cache = json.loads(cache_file.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            cache = {}
        if not isinstance(cache, dict):
            cache = {}

        today = datetime.now(ZoneInfo("Asia/Taipei")).date().isoformat()
        if cache.get("date") == today:
            return cache

        for key, filename, required_key in (
            ("sites", "elockers.json", "code"),
            ("cabinets", "elocker-cabinets.json", "id"),
        ):
            try:
                response = requests.get(f"{STOREASY_ORIGIN}/data/{filename}", timeout=10)
                response.raise_for_status()
                rows = response.json()
                if not isinstance(rows, list) or not rows or not all(
                    isinstance(row, dict) and required_key in row for row in rows
                ):
                    raise ValueError("清單格式錯誤")
                cache[key] = rows
            except (requests.RequestException, ValueError) as error:
                Log(f"Storeasy {filename} 更新失敗：{error}", color=Color.YELLOW)

        cache["date"] = today
        pending_file = cache_file.with_suffix(".tmp")
        pending_file.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        pending_file.replace(cache_file)
        return cache


def discover_storeasy_actions(site_url):
    page = requests.get(site_url, timeout=8)
    page.raise_for_status()
    html = BeautifulSoup(page.content, "html.parser")
    script_urls = dict.fromkeys(urljoin(site_url, script["src"]) for script in html.select("script[src]"))
    discovered = {}
    for script_url in reversed(script_urls):
        url = urlsplit(script_url)
        if (
            url.scheme != "https"
            or url.hostname not in {"www.storeasy.com.tw", "storeasynewwebsite.vercel.app"}
            or not url.path.startswith("/_next/static/")
            or not url.path.endswith(".js")
        ):
            continue
        try:
            script = requests.get(script_url, timeout=5)
            script.raise_for_status()
        except requests.RequestException:
            continue
        for action_id, name in ACTION_REFERENCE.findall(script.text):
            discovered[name] = action_id
        if len(discovered) == 2:
            break
    return discovered


def get_storeasy_actions(site_url, rejected_action=None):
    global action_checked_at
    with action_lock:
        age = monotonic() - action_checked_at
        missing = "getElockerRegions" not in action_ids
        rejected = rejected_action is not None and rejected_action in action_ids.values()
        if age >= ACTION_CACHE_SECONDS or ((missing or rejected) and age >= ACTION_RETRY_SECONDS):
            try:
                discovered = discover_storeasy_actions(site_url)
                if discovered:
                    action_ids.update(discovered)
                else:
                    Log("Storeasy 頁面未找到即時櫃況動作", color=Color.YELLOW)
            except requests.RequestException as error:
                Log(f"Storeasy 動作查詢失敗：{error}", color=Color.YELLOW)
            action_checked_at = monotonic()
        return action_ids.copy()


def post_storeasy_action(site_url, site_id, name, action_id):
    for attempt in range(2):
        response = requests.post(
            site_url,
            headers={
                "Accept": "text/x-component",
                "Content-Type": "text/plain;charset=UTF-8",
                "Next-Action": action_id,
                "Origin": STOREASY_ORIGIN,
            },
            data=json.dumps([site_id]),
            timeout=10,
        )
        rejected = response.status_code in {404, 405, 410} or bool(response.headers.get("x-nextjs-action-not-found"))
        if rejected and attempt == 0:
            fresh = get_storeasy_actions(site_url, rejected_action=action_id).get(name)
            if fresh and fresh != action_id:
                action_id = fresh
                continue
        response.raise_for_status()
        for record in response.content.decode("utf-8").split("\n"):
            if record.startswith("1:"):
                return json.loads(record[2:])
        raise ValueError("即時回應沒有櫃位資料")


def get_storeasy_details(located_cabinets, cabinet_types, regional):
    details = []
    for location, cabinet in located_cabinets:
        total = int(cabinet["total"])
        empty = int(cabinet["available"])
        if not 0 <= empty <= total:
            raise ValueError("空櫃數與總櫃數不一致")
        if total == 0:
            continue

        cabinet_type = cabinet["qsrCat" if regional else "type"]
        catalog = cabinet_types.get(cabinet_type, {})
        dimensions = catalog.get("dimensions") or {}
        size = {"small": "S", "medium": "M", "large": "L", "xlarge": "L"}.get(
            catalog.get("tier"), cabinet_type
        )
        size_detail = cabinet.get("catName") if regional else None
        if not size_detail:
            size_detail = cabinet_type
            if all(dimensions.get(axis) for axis in ("width", "height", "depth")):
                size_detail += f"（{dimensions['width']}×{dimensions['height']}×{dimensions['depth']} 公分）"
        fees = (
            (("hourlyDiscount", "小時"), ("hourlyOriginal", "小時"), ("dailyDiscount", "日"), ("dailyOriginal", "日"))
            if regional else (("hourly", "小時"), ("daily", "日"), ("monthly", "月"))
        )
        price = next((
            f"{cabinet[field]}元/{unit}"
            for field, unit in fees
            if cabinet.get(field) and float(cabinet[field]) > 0
        ), None)
        if price is None:
            hourly_from = catalog.get("hourlyPriceFrom")
            price = f"{hourly_from}元/小時起" if hourly_from and float(hourly_from) > 0 else "未提供"
        details.append({
            "loc": location,
            "id": len(details) + 1,
            "price": price,
            "size": size,
            "size_detail": size_detail,
            "total": total,
            "empty": empty,
        })

    return details


def get_storeasy_site(site, cabinet_types):
    site_id = str(site["qss_ino"])
    path = urlsplit(site.get("link") or "").path
    slug = path.removeprefix("/elocker/").removeprefix("/express-locker/")
    if slug == path:
        slug = site["slug"]
    site_url = f"{STOREASY_ORIGIN}/express-locker/{slug}"
    actions = get_storeasy_actions(site_url)
    details = []
    if "getElockerRegions" in actions:
        try:
            regions = post_storeasy_action(site_url, site_id, "getElockerRegions", actions["getElockerRegions"])
            if isinstance(regions, list):
                cabinets = []
                for region in regions:
                    parts = [(region.get(field) or "").strip() for field in ("name", "desc")]
                    location = " - ".join(filter(None, parts)) or site["address"]
                    cabinets.extend((location, cabinet) for cabinet in region["cabinetTypes"])
                details = get_storeasy_details(cabinets, cabinet_types, regional=True)
        except (requests.RequestException, KeyError, TypeError, ValueError) as error:
            Log(f"Storeasy {site['name']} 分區查詢失敗，改查全場：{error}", color=Color.YELLOW)

    if not details:
        action = get_storeasy_actions(site_url)["getElockerLiveStatus"]
        payload = post_storeasy_action(site_url, site_id, "getElockerLiveStatus", action)
        cabinets = ((site["address"], cabinet) for cabinet in payload["cabinets"])
        details = get_storeasy_details(cabinets, cabinet_types, regional=False)
        if not details:
            raise ValueError("即時回應沒有有效櫃位")

    station, tags = VENUE_NAMES.get(site_id, (site["name"], []))
    return {
        "station": station,
        "type": "Storeasy",
        "tag": tags,
        "lat": site["lat"],
        "lng": site["lng"],
        "details": details,
    }


def getStoreasyLockerData():
    if not STOREASY_SITE_CODES:
        return []

    catalogs = get_storeasy_catalogs()
    cabinet_types = {row["id"]: row for row in catalogs.get("cabinets", [])}
    selected_sites = {
        site["qss_ino"]: site
        for site in catalogs.get("sites", [])
        if site["code"] in STOREASY_SITE_CODES and site.get("qss_ino")
    }
    if not selected_sites:
        return []

    def fetch_site(site):
        try:
            return get_storeasy_site(site, cabinet_types)
        except (requests.RequestException, KeyError, TypeError, ValueError) as error:
            Log(f"Storeasy {site.get('name', site['qss_ino'])} 查詢失敗：{error}", color=Color.YELLOW)
            return None

    with ThreadPoolExecutor(max_workers=STOREASY_POST_WORKERS) as executor:
        return [station for station in executor.map(fetch_site, selected_sites.values()) if station is not None]
