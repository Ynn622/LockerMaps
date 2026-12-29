from fastapi import APIRouter, Query, Request, HTTPException, Response
from pydantic import BaseModel

from services.api_usage import api_usage_counter
from services.locker_service import StoreasyUnavailable, get_locker_data
from util.config import StationGPSManager
from util.logger import log_print
from util.nowtime import TaiwanTime

router = APIRouter(tags=["LockerMaps Data"])


@router.get("/Locker")
@log_print
def get_LockerData(request: Request, response: Response, type: str = Query(None, description="Locker type: MRT, TRA, OWL, KRTC, Storeasy")):
    """
    取得置物櫃站點資料。

    若 X-Storeasy-Status 為 pending，前端會補查 /Locker?type=Storeasy。
    指定 Storeasy 或個別場館時，會等待該批更新完成。

    Note: 只有未帶 type 的非監控請求會計入 API 使用量。
    """
    if type is None and request.headers.get("X-Locker-Monitor") != "daily-check":
        api_usage_counter.increment()

    try:
        result = get_locker_data(type)
    except StoreasyUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    response.headers["Cache-Control"] = "no-store"
    if result.updated_at:
        response.headers["X-Locker-Updated-At"] = str(int(result.updated_at))
    if result.storeasy_status:
        response.headers["X-Storeasy-Status"] = result.storeasy_status
    if result.storeasy_updated_at:
        response.headers["X-Storeasy-Updated-At"] = str(int(result.storeasy_updated_at))
    return result.stations


@router.get("/ReloadStationGPS")
@log_print
def reload_station_gps():
    """
    從 Firebase 重新載入站點座標快取。
    """
    try:
        StationGPSManager.reload()
        return {"status": "success", "updateTime": TaiwanTime.string()}
    except Exception as e:
        return HTTPException(status_code=500, detail=str(e))

class StationGPSUpdate(BaseModel):
    station: str
    lat: float
    lng: float

@router.post("/UpdateStationGPS")
@log_print
def update_station_gps(update: StationGPSUpdate):
    """
    將指定站點的新座標寫入 Firebase，並更新本機 GPS 快取。
    """
    try:
        StationGPSManager.upload(update.station, update.lat, update.lng)
        return {"status": "success", "updateTime": TaiwanTime.string()}
    except Exception as e:
        return HTTPException(status_code=500, detail=str(e))
