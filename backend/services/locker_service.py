import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Optional

from services.locker import (
    getFacilityLockerData,
    getKRTCLockerData,
    getMRTLockerData,
    getOWLockerData,
    getTRALockerData,
)
from services.storeasy import STOREASY_SITE_CODES
from util.config import StationGPSManager
from util.logger import Color, Log


@dataclass
class LockerResult:
    """
    站點資料及各來源的快取狀態。未查詢的來源沒有更新時間。
    """
    stations: list
    updated_at: float = 0
    storeasy_status: str = ""
    storeasy_updated_at: float = 0


class StoreasyUnavailable(Exception):
    """
    單獨查詢 Storeasy 場館時，更新失敗且無可用快取。
    """


CACHE_TTL = 60
cache_data = {}
last_fetch_time = 0
cache_lock = threading.Lock()

# Storeasy 的更新由同一個 Future 處理，只有單獨查詢時才等待結果。
storeasy_lock = threading.Lock()
storeasy_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="storeasy")
storeasy_future = None
storeasy_data = []
storeasy_updated_at = 0
storeasy_retry_at = 0
FACILITY_NAMES = {"Arena": "台北小巨蛋", "Tcap": "兒童新樂園", "Gondola": "貓空纜車"}


def get_other_stations():
    """
    取得北捷、台鐵、OWL 和高捷的站點資料及快取更新時間。

    四個來源共用 60 秒快取。快取過期時，第一個請求負責更新，
    其他請求等候同一把鎖。個別來源失敗時沿用該來源的舊資料。
    """
    global cache_data, last_fetch_time
    with cache_lock:
        if cache_data and time.time() - last_fetch_time < CACHE_TTL:
            return cache_data, last_fetch_time

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(getMRTLockerData): "MRT",
                executor.submit(getTRALockerData): "TRA",
                executor.submit(getOWLockerData): "OWL",
                executor.submit(getKRTCLockerData): "KRTC",
            }
            updated = {}
            for future in as_completed(futures):
                key = futures[future]
                try:
                    updated[key] = future.result()
                except Exception as error:
                    Log(f"爬取 {key} 失敗: {error}", color=Color.RED)
                    updated[key] = cache_data.get(key, [])
        cache_data = updated
        last_fetch_time = time.time()
        return cache_data, last_fetch_time


def with_coordinates(stations):
    """
    補上站點座標，優先使用 Storeasy 提供的座標或 GPS 快取。

    GPS 快取缺少站點時會嘗試定位。查不到座標時，經緯度皆設為 0。
    """
    coordinates = StationGPSManager.get_station_GPS_dict()
    result = []
    for station in stations:
        name = station["station"]
        if station["type"] == "Storeasy" and station.get("lat") and station.get("lng"):
            result.append(station)
            continue
        gps = coordinates.get(name) or StationGPSManager.get_or_create_gps(name)
        result.append({**station, "lat": gps["lat"] if gps else 0, "lng": gps["lng"] if gps else 0})
    return result


def refresh_storeasy():
    """
    在背景抓取 Storeasy 櫃況，完成後上鎖寫入資料和更新時間。

    查詢失敗時保留上次成功的資料，15 秒後才允許重試。
    """
    global storeasy_data, storeasy_updated_at, storeasy_retry_at
    try:
        stations = getFacilityLockerData()
        if not stations:
            raise ValueError("沒有可用的據點資料")
        stations = with_coordinates(stations)
    except Exception as error:
        Log(f"Storeasy 更新失敗: {error}", color=Color.RED)
        with storeasy_lock:
            storeasy_retry_at = time.monotonic() + 15
            return storeasy_data, "error", storeasy_updated_at

    with storeasy_lock:
        storeasy_data = stations
        storeasy_updated_at = time.time()
        storeasy_retry_at = 0
        return storeasy_data, "fresh", storeasy_updated_at


def get_storeasy_snapshot(wait=False):
    """
    回傳 Storeasy 站點、快取狀態和上次成功更新時間。

    並行請求共用同一批更新。wait=True 時會等待更新結果。

    - fresh 表示快取有效。
    - refreshing 表示正在更新，先回傳舊資料。
    - pending 表示正在更新，尚無快取。
    - error 表示更新失敗，若有舊資料則繼續提供。
    """
    global storeasy_future
    if not STOREASY_SITE_CODES:
        return [], "fresh", 0
    with storeasy_lock:
        if storeasy_data and time.time() - storeasy_updated_at < CACHE_TTL:
            return storeasy_data, "fresh", storeasy_updated_at
        if time.monotonic() < storeasy_retry_at:
            return storeasy_data, "error", storeasy_updated_at
        if storeasy_future is None or storeasy_future.done():
            storeasy_future = storeasy_executor.submit(refresh_storeasy)
        if not wait:
            status = "refreshing" if storeasy_data else "pending"
            return storeasy_data, status, storeasy_updated_at
        future = storeasy_future

    # 更新執行緒需要同一把鎖才能發布新資料。
    return future.result()


def get_locker_data(locker_type: Optional[str]) -> LockerResult:
    """
    根據查詢類型取得站點資料。

    首頁先啟動 Storeasy 背景更新，再抓取其他來源。
    單獨查詢 Storeasy 或個別場館時，會等待同一批更新完成。
    """
    if locker_type in ("MRT", "TRA", "OWL", "KRTC"):
        sources, _ = get_other_stations()
        return LockerResult(stations=sources[locker_type])

    if locker_type == "Storeasy" or locker_type in FACILITY_NAMES:
        facilities, status, updated_at = get_storeasy_snapshot(wait=True)
        if status == "error" and not facilities:
            raise StoreasyUnavailable("Storeasy 暫時無法取得櫃況")
        if locker_type in FACILITY_NAMES:
            facilities = [station for station in facilities if station["station"] == FACILITY_NAMES[locker_type]]
        return LockerResult(stations=facilities, storeasy_status=status, storeasy_updated_at=updated_at)

    get_storeasy_snapshot()
    sources, updated_at = get_other_stations()
    facilities, status, storeasy_time = get_storeasy_snapshot()

    # 北捷備用頁面也可能包含貓空纜車與北投會館。
    facility_names = {station["station"] for station in facilities}
    others = [
        station for source, stations in sources.items() for station in stations
        if source != "MRT" or station["station"] not in facility_names
    ]
    return LockerResult(
        stations=with_coordinates(others) + facilities,
        updated_at=updated_at,
        storeasy_status=status,
        storeasy_updated_at=storeasy_time,
    )
