<p align="center">
  <a href="https://lockermaps.net/">
    <img src="frontend/public/logo.png" width="112" alt="LockerMaps">
  </a>
</p>

<h1 align="center">LockerMaps 台灣置物櫃地圖</h1>

<p align="center">
  <strong>FIND A LOCKER. GO ANYWHERE.</strong><br>
  找到置物櫃，出門更自在！
</p>

<p align="center">
  <a href="https://lockermaps.net/"><strong>開啟地圖 →</strong></a>
</p>


<p align="center">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&amp;logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Vue%203-4FC08D?logo=vue.js&amp;logoColor=white" alt="Vue 3">
  <img src="https://img.shields.io/badge/Tailwind%20CSS-06B6D4?logo=tailwindcss&amp;logoColor=white" alt="Tailwind CSS">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&amp;logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&amp;logoColor=white" alt="FastAPI">
</p>

## 全台覆蓋 ｜ 即時查詢 ｜ 輕鬆寄物

在地圖上搜尋站名，或開啟定位查看附近的置物櫃。點選站點後，就能依行李尺寸篩選櫃型，查看位置、費用和剩餘空櫃數。

- **查找櫃位**　選擇尺寸後，勾選「只看有空櫃」即可查看仍有空位的櫃型。
- **查看櫃況**　地圖顯示上次更新時間。部分站點仍在更新時，可先瀏覽已載入的資料。
- **回報資訊**　在「關於我們」的意見回饋表單補充地點、回報錯誤或提出建議。

手機、平板和電腦皆可使用，頁面會跟隨系統切換深淺色模式。

## 資料來源

| 來源 | 查詢範圍與限制 |
| --- | --- |
| [台北捷運](https://www.metro.taipei/cp.aspx?n=074C9E96AEC24806) | 捷運站內寄物櫃，優先使用北捷官方 API |
| [Storeasy 收多易](https://www.storeasy.com.tw/) | 指定據點的智慧置物櫃，有分區資料時可查看各區櫃況 |
| [OWL Locker](https://owlocker.com/#/querysite) | 各地智慧寄物櫃據點 |
| [臺鐵](https://lockerinfo.autosale.com.tw/) | 部分車站的置物櫃 |
| 高雄捷運 | 提供位置與規格，暫無即時空櫃數 |

使用者也能透過意見回饋補充站點資訊。各來源提供的欄位與更新時間可能不同。

## 本機一鍵啟動

建議使用 Python 3.11 和 Node.js 22.12 以上版本（含 npm）。首次啟動前，請先在本機設定以下環境變數。

| 檔案 | 變數 | 用途 |
| --- | --- | --- |
| `frontend/.env` | `VITE_API_PROD`（選填） | `true` 使用正式 API，`false` 透過 Vite 代理使用本機 API。修改後重啟前端。未設定時開發用本機、正式建置用正式 API。 |
| `frontend/.env` | `VITE_MAPBOX_TOKEN` | 載入 Mapbox 地圖 |
| `backend/.env` | `FIREBASE_SECRET` | Firebase 服務帳戶憑證的 JSON 字串 |
| `backend/.env` | `DOCS_USERNAME`、`DOCS_PASSWORD` | API 文件帳號與密碼 |
| `backend/.env` | `STOREASY_SITE_CODES`（選填） | 用逗號分隔據點代碼，預設為 `EL012,S051,EL002,EL034` |

在 macOS 的 Finder 連按兩下 [start.command](start.command)，或在專案根目錄執行下列指令。

```bash
./start.command
```

腳本預設使用目前的 `python3`，按需安裝後端套件，並透過 `npm ci` 依照前端鎖定版本安裝相依套件。若要建立或重用 `backend/.venv`，改用 `./start.command --venv`。

啟動後開啟 [本機地圖](http://localhost:5173/)，前端會連到 [本機 API](http://127.0.0.1:7860/Locker)。按 `Ctrl+C` 可同時停止兩個服務。

## 專案結構

| 路徑 | 內容 |
| --- | --- |
| [frontend/src/pages](frontend/src/pages/) | 地圖、關於頁和共用元件 |
| [frontend/src/utilities](frontend/src/utilities/) | API 請求、櫃況資料與版本檢查 |
| [backend/API](backend/API/) | 置物櫃與意見回饋路由 |
| [backend/services](backend/services/) | 資料擷取、快取、背景更新與資料庫存取 |
| [backend/util](backend/util/) | 站點設定、座標與日誌工具 |

分開啟動前後端時，可參考[前端指南](frontend/README.md)與[後端指南](backend/README.md)。

## 授權

本專案僅供學習與娛樂用途。

<p align="center">
  <sub>© 2026 LockerMaps. All rights reserved.</sub>
</p>

## 軌道地圖

地圖使用 [本機軌道與站點圖資](frontend/public/mapData/rail-credits.txt)，不會在瀏覽時連到 GitHub。縮放層級 9 顯示路線、11 顯示站點、12 顯示中文站名。轉乘站按路線分別記錄，站點圓點僅供辨識位置，置物櫃以獨立圖示標示。

前端直接讀取 `rail-tracks.geojson` 和 `rail-stations.geojson`。北捷沿用原有線形，台鐵採用精修軌道與原始站點。
