<template>
    <div class="locker-home flex flex-col w-full h-[100dvh]">
        <Nav @tour="startTour" />

        <!-- 將面板滑出動畫限制在地圖內，避免撐開 Safari 的頁面捲動範圍。 -->
        <div class="flex-1 relative min-h-0 isolate overflow-hidden" ref="mapArea">
            <div ref="mapContainer" class="h-full w-full"></div>
            <SearchBar ref="search" v-model="availableOnly" :visible="visibleStations"
                       :position="position" @select="handleStationSelect" @interact="detailPanel?.close()" />

            <div data-tour="update" class="refresh-pill absolute right-3 z-10 flex items-center rounded-full text-xs font-medium"
                 :class="{ updating: isReloading }">
                <button v-if="isReloading || lastUpdateTime" class="pl-3 pr-1 h-8 flex items-center gap-2"
                        :aria-expanded="showTooltip" @click="showTooltip = !showTooltip">
                    <span v-if="isReloading" class="size-2 rounded-full bg-white motion-safe:animate-pulse"></span>
                    <span role="status">{{ isReloading ? '背景資料更新中' : lastUpdateTime + ' 更新' }}</span>
                </button>
                <button @click="loadLockerData()" :disabled="isReloading" :aria-busy="isReloading"
                        class="size-8 rounded-full text-xs disabled:cursor-wait" aria-label="重新載入置物櫃資料">
                    <i class="fa-solid fa-rotate-right" :class="{ 'motion-safe:animate-spin': isReloading }"></i>
                </button>
                <span v-if="showTooltip" class="absolute bottom-full right-0 mb-2 whitespace-nowrap rounded-lg bg-slate-800 px-3 py-2 text-white">
                    櫃況快取 60 秒，點擊 ↻ 重新查詢
                </span>
            </div>
            <DetailPanel ref="detailPanel" :stations="lockerStations" :storeasy-updating="isStoreasyUpdating" />
        </div>

        <!-- 載入畫面 -->
        <Loading ref="loadingRef" @ready="tour?.firstVisit()" />
        <MapTour ref="tour" />
    </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch, onMounted, onUnmounted } from 'vue';
import mapboxgl from 'mapbox-gl';
import 'mapbox-gl/dist/mapbox-gl.css';
import { getLockerData, type StationData } from '../utilities/lockerApi';
import { logger } from '../utilities/logger';
import { getMarkerColor } from '../utilities/colorUtils';
import { useBreakpoints, breakpointsTailwind, useResizeObserver } from '@vueuse/core';

import DetailPanel from './components/DetailPanel.vue';
import MapTour from './components/MapTour.vue';
import Loading from './components/Loading.vue';
import SearchBar from './components/SearchBar.vue';
import Nav from './components/Nav.vue';
import { useToast } from '@/composables/useToast';
import mrtLogo from '@/assets/brandLogo/MRT.svg';
import krtcLogo from '@/assets/brandLogo/KRTC.svg';
import traLogo from '@/assets/brandLogo/TRA.svg';

const mapContainer = ref<HTMLDivElement | null>(null);
const detailPanel = ref<InstanceType<typeof DetailPanel> | null>(null);
const mapArea = ref<HTMLDivElement>();
const search = ref<InstanceType<typeof SearchBar>>();
const position = ref<[number, number] | null>(null);
const availableOnly = ref(false);
const visibleStations = computed(() => {
    if (!availableOnly.value) return lockerStations.value;
    return lockerStations.value.filter(station => station.details.some(detail => (detail.empty ?? 0) > 0));
});
const loadingRef = ref<InstanceType<typeof Loading> | null>(null);
const toast = useToast();
const tour = ref<InstanceType<typeof MapTour>>();

function startTour() {
    search.value?.dismiss();
    detailPanel.value?.close();
    showTooltip.value = false;
    tour.value?.start();
}
let map: mapboxgl.Map | null = null;
const markers: mapboxgl.Marker[] = [];
const lockerStations = ref<StationData[]>([]);
const isReloading = ref(false);
const isStoreasyUpdating = ref(false);
const lastUpdateTime = ref('');
const showTooltip = ref(false);

// 每個 marker 的尺寸更新函式集合
type MarkerUpdateFn = (size: number) => void;
const markerUpdateFns: MarkerUpdateFn[] = [];

const GEOJSON_OVERLAYS = [
    {
        key: 'bl',
        url: '/mapData/metro_bl_line_car_route.geojson',
        lineColor: '#0070bd',
        lineWidth: 3,
    },
    {
        key: 'br',
        url: '/mapData/metro_br_line_car_route.geojson',
        lineColor: '#c48c31',
        lineWidth: 3,
    },
    {
        key: 'g',
        url: '/mapData/metro_g_line_car_route.geojson',
        lineColor: '#008659',
        lineWidth: 3,
    },
    {
        key: 'g2',
        url: '/mapData/metro_g_line_car_route_2.geojson',
        lineColor: '#33a97a',
        lineWidth: 2,
    },
    {
        key: 'o',
        url: '/mapData/metro_o_line_car_route.geojson',
        lineColor: '#f8b61c',
        lineWidth: 3,
    },
    {
        key: 'o2',
        url: '/mapData/metro_o_line_car_route_2.geojson',
        lineColor: '#f8b61c',
        lineWidth: 3,
    },
    {
        key: 'r',
        url: '/mapData/metro_r_line_car_route.geojson',
        lineColor: '#cb2c30',
        lineWidth: 3,
    },
    {
        key: 'r2',
        url: '/mapData/metro_r_line_car_route_2.geojson',
        lineColor: '#dc6e71',
        lineWidth: 2,
    }
] as const;

/**
 * 根據 zoom level 線性插值出 marker 大小（px）
 * zoom 5 以下 → 12px，zoom 16 以上 → 30px
 */
const getMarkerSize = (zoom: number): number => {
    const minZoom = 5, maxZoom = 16;
    const minSize = 12, maxSize = 30;
    const t = Math.min(1, Math.max(0, (zoom - minZoom) / (maxZoom - minZoom)));
    return Math.round(minSize + t * (maxSize - minSize));
};

// 更新所有 marker 尺寸（用 rAF 節流，避免 zoom 事件打太頻繁）
let rafPending = false;
let lastMarkerSize: number | undefined;
const updateMarkerSizes = () => {
    if (!map || rafPending) return;
    rafPending = true;
    requestAnimationFrame(() => {
        rafPending = false;
        if (!map) return;
        const size = getMarkerSize(map.getZoom());
        if (size === lastMarkerSize) return;
        lastMarkerSize = size;
        markerUpdateFns.forEach(fn => fn(size));
    });
};

// 響應式斷點偵測
const breakpoints = useBreakpoints(breakpointsTailwind);
const isMobile = breakpoints.smaller('md'); // < md

// Mapbox Access Token
const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN as string;

// 將後端回傳的 Unix 秒數轉成瀏覽器當地時間。舊版 API 缺少時間時使用載入時間。
const formatUpdateTime = (timestamp: string | null) => {
    const date = timestamp ? new Date(Number(timestamp) * 1000) : new Date();
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${date.getMonth() + 1}/${date.getDate()} ${hours}:${minutes}`;
};

// 首次進站先顯示地圖，手動更新時保留地圖操作。
// Storeasy 正在更新時，補查會等候後端已啟動的更新，完成後才解鎖按鈕。
const loadLockerData = async (initial = false) => {
    if (isReloading.value) return;
    isReloading.value = true;
    showTooltip.value = false;
    let mapReady = false;
    let storeasyStatus = '';
    try {
        lockerStations.value = await getLockerData(undefined, headers => {
            lastUpdateTime.value = formatUpdateTime(headers.get('X-Locker-Updated-At'));
            storeasyStatus = headers.get('X-Storeasy-Status') ?? '';
        });
        mapReady = true;
        if (initial) loadingRef.value?.hide();

        if (storeasyStatus === 'pending' || storeasyStatus === 'refreshing') {
            isStoreasyUpdating.value = true;
            const facilities = await getLockerData('Storeasy', headers => {
                storeasyStatus = headers.get('X-Storeasy-Status') ?? '';
            });
            // 北捷備用頁面也可能包含相同場館。
            const names = new Set(facilities.map(station => station.station));
            const others = lockerStations.value.filter(station =>
                station.type !== 'Storeasy' && (station.type !== 'MRT' || !names.has(station.station))
            );
            lockerStations.value = [...others, ...facilities];
        }
        if (storeasyStatus === 'error') {
            toast?.show('Storeasy 更新失敗，請稍後再試', 'warning', 5000);
        } else if (!initial) {
            toast?.show('資料已更新！', 'success', 3000);
        }
    } catch (error) {
        logger.error('載入置物櫃資料失敗:', error);
        toast?.show(mapReady ? 'Storeasy 更新失敗，請稍後再試' : '載入失敗，請稍後再試', 'error', 5000);
    } finally {
        if (initial && !mapReady) loadingRef.value?.hide();
        isStoreasyUpdating.value = false;
        isReloading.value = false;
    }
};

/**
 * 依站點類型返回對應的 FontAwesome icon class
 */
const getMarkerIcon = (type: string): string => {
    switch (type) {
        case 'MRT': return 'fa-solid fa-train-subway';
        case 'KRTC': return 'fa-solid fa-train-subway';
        case 'TRA': return 'fa-solid fa-train';
        case 'OWL':
        case 'Storeasy': return 'fa-solid fa-box-archive';
        default: return 'fa-solid fa-location-dot';
    }
};

// 添加標記點到地圖
const addMarkersToMap = () => {
    if (!map) return;

    // 清除舊標記
    markers.forEach(marker => marker.remove());
    markers.length = 0;

    // 清空舊的尺寸更新函式
    markerUpdateFns.length = 0;

    // 添加新標記
    visibleStations.value.forEach(station => {
        if (!station.lat || !station.lng) return;

        const color = getMarkerColor(station.type);
        const icon = getMarkerIcon(station.type);

        // 外層容器 - 只給 Mapbox 用於定位，不加 transition（否則地圖拖動時 transform 會慢半拍飄移）
        const el = document.createElement('div');
        el.style.cssText = `
            width: 30px;
            height: 30px;
            cursor: pointer;
        `;

        // 內層視覺元素 - 負責外觀與 hover 動畫（scale 在此發生，不影響 Mapbox 定位）
        const inner = document.createElement('div');
        inner.style.cssText = `
            width: 100%;
            height: 100%;
            border-radius: 50%;
            border: 3px solid ${color};
            background: rgba(255,255,255,0.95);
            box-shadow: 0 2px 8px rgba(0,0,0,0.25), 0 0 0 1.5px rgba(255,255,255,0.6);
            display: flex;
            align-items: center;
            justify-content: center;
            transition: transform 0.18s ease, box-shadow 0.18s ease;
            pointer-events: none;
        `;

        // 內部 icon
        const logoSrc = station.type === 'MRT'
            ? mrtLogo
            : station.type === 'KRTC'
                ? krtcLogo
                : station.type === 'TRA'
                    ? traLogo
                    : '';
        const logoAlt = station.type === 'MRT'
            ? '捷運'
            : station.type === 'KRTC'
                ? '高捷'
                : station.type === 'TRA'
                    ? '臺鐵'
                    : '';
        const hasLogo = Boolean(logoSrc);

        const iconEl = hasLogo
            ? document.createElement('img')
            : document.createElement('i');

        if (hasLogo) {
            const imageEl = iconEl as HTMLImageElement;
            imageEl.src = logoSrc;
            imageEl.alt = logoAlt;
            imageEl.style.cssText = `
                width: 100%;
                height: 100%;
                max-width: 20px;
                max-height: 20px;
                object-fit: contain;
                pointer-events: none;
            `;
        } else {
            iconEl.className = icon;
            iconEl.style.cssText = `
                color: ${color};
                font-size: 14px;
                pointer-events: none;
            `;
        }

        inner.appendChild(iconEl);
        el.appendChild(inner);

        // Hover 動畫（套在 inner 上，不影響外層的定位 transform）
        el.addEventListener('mouseenter', () => {
            inner.style.transform = 'scale(1.25)';
            inner.style.boxShadow = `0 4px 16px rgba(0,0,0,0.3), 0 0 0 2px ${color}55`;
        });
        el.addEventListener('mouseleave', () => {
            inner.style.transform = 'scale(1)';
            inner.style.boxShadow = '0 2px 8px rgba(0,0,0,0.25), 0 0 0 1.5px rgba(255,255,255,0.6)';
        });

        // 建立 Mapbox Marker（使用自訂元素，anchor 設為 center）
        const marker = new mapboxgl.Marker({ element: el, anchor: 'center' })
            .setLngLat([station.lng, station.lat])
            .addTo(map!);

        // 點擊事件 - 顯示詳細資訊
        el.addEventListener('click', () => {
            logger.info('點擊站點:', station.station);
            openStation(station);
        });

        // 註冊尺寸更新函式（zoom 變化時呼叫）
        markerUpdateFns.push((size: number) => {
            el.style.width = `${size}px`;
            el.style.height = `${size}px`;
            if (!hasLogo) {
                iconEl.style.fontSize = `${Math.round(size * 0.45)}px`;
            }
        });

        markers.push(marker);
    });

    // 套用目前 zoom 的初始大小
    lastMarkerSize = undefined;
    updateMarkerSizes();

    logger.info('已添加', markers.length, '個標記點');
};

watch(visibleStations, addMarkersToMap);

async function openStation(station: StationData, fromSearch = false) {
    search.value?.dismiss();
    detailPanel.value?.show(station, availableOnly.value);
    if (!fromSearch && !isMobile.value) return;

    await nextTick();
    if (!map || !station.lat || !station.lng) return;
    const center: [number, number] = [station.lng, station.lat];
    let offset: [number, number] = [180, 0];
    if (isMobile.value) {
        const { clientHeight, clientWidth } = map.getContainer();
        const bar = search.value?.root;
        const top = bar ? bar.offsetTop + bar.offsetHeight : 0;
        // 滑入動畫會改變面板的視覺位置，用實際高度計算動畫結束後的可見範圍。
        const bottom = clientHeight - (detailPanel.value?.panel?.offsetHeight ?? 0);
        const { x, y } = map.project(center);
        const margin = 24;
        if (!fromSearch && x >= margin && x <= clientWidth - margin &&
            y >= top + margin && y <= bottom - margin) return;
        offset = [0, (Math.min(top, bottom) + bottom - clientHeight) / 2];
    }

    if (fromSearch) {
        map.flyTo({ center, offset, zoom: 15, duration: 700 });
    } else {
        map.easeTo({ center, offset, duration: 350 });
    }
}

function handleStationSelect(station: StationData) {
    openStation(station, true);
}

let geolocation: mapboxgl.GeolocateControl | undefined;
let autoLocateTimer: number | undefined;
let locating = false;

function locate() {
    window.clearTimeout(autoLocateTimer);
    if (locating || position.value) return;
    if (navigator.geolocation && geolocation?.trigger()) {
        locating = true;
        return;
    }
    toast?.show('請開啟定位權限以查詢附近站點', 'warning', 4000);
}

const addGeoJsonOverlays = async () => {
    if (!map) return;

    for (const overlay of GEOJSON_OVERLAYS) {
        const sourceId = `geojson-source-${overlay.key}`;
        const lineLayerId = `geojson-line-${overlay.key}`;

        try {
            const response = await fetch(overlay.url);
            if (!response.ok) {
                logger.warn(`GeoJSON 載入失敗 (${overlay.url}):`, response.status);
                continue;
            }

            const data = await response.json();

            if (!map.getSource(sourceId)) {
                map.addSource(sourceId, {
                    type: 'geojson',
                    data,
                });
            }

            if (!map.getLayer(lineLayerId)) {
                map.addLayer({
                    id: lineLayerId,
                    type: 'line',
                    source: sourceId,
                    paint: {
                        'line-color': overlay.lineColor,
                        'line-width': overlay.lineWidth,
                        'line-opacity': 0.9,
                    },
                });
            }

            logger.info(`GeoJSON 疊圖完成: ${overlay.url}`);
        } catch (error) {
            logger.error(`GeoJSON 疊圖失敗 (${overlay.url}):`, error);
        }
    }
};

// 初始化地圖
const initMap = () => {
    if (!mapContainer.value) return;

    mapboxgl.accessToken = MAPBOX_TOKEN;

    map = new mapboxgl.Map({
        container: mapContainer.value,
        style: 'mapbox://styles/mapbox/streets-v12', // 淺色街道地圖
        center: [120.9605, 23.6978], // 台灣中心座標
        zoom: isMobile.value ? 6.5 : 7,
        pitch: 0, // 平面視角
        bearing: 0,
        interactive: true,
    });

    // 添加導航控制器
    map.addControl(new mapboxgl.NavigationControl(), 'top-right');

    // 添加全螢幕控制器
    map.addControl(new mapboxgl.FullscreenControl({ container: mapArea.value }), 'top-right');

    // 添加定位控制器
    const geolocateControl = new mapboxgl.GeolocateControl({
        positionOptions: {
            enableHighAccuracy: true,
            timeout: 10000
        },
        trackUserLocation: true, // 持續追蹤使用者位置
        showUserHeading: true, // 顯示使用者方向
        showUserLocation: true, // 顯示使用者位置
        showAccuracyCircle: true // 顯示精度範圍圓圈
    });
    geolocation = geolocateControl;
    map.addControl(geolocateControl, 'top-right');

    // 監聽定位錯誤事件
    geolocateControl.on('error', (error) => {
        locating = false;
        position.value = null;
        logger.error('定位錯誤:', error);
        let toastMessage = '';

        if (error.code === 1) {
            // PERMISSION_DENIED
            logger.warn('使用者拒絕了定位請求');
            toastMessage = '請開啟定位權限以使用定位功能';
        } else if (error.code === 2) {
            // POSITION_UNAVAILABLE (kCLErrorLocationUnknown)
            logger.warn('無法取得位置資訊 - GPS訊號不足或定位服務初始化中');
            toastMessage = '定位中，請稍候或移至空曠處以獲得更好的訊號';
        } else if (error.code === 3) {
            // TIMEOUT
            logger.warn('定位請求逾時');
            toastMessage = '定位請求逾時，請稍後再試';
        } else {
            logger.warn('未知的定位錯誤:', error);
            toastMessage = '定位功能暫時無法使用，請稍後再試';
        }

        // 顯示 Toast 提示
        toast?.show(toastMessage, 'warning', 10000);
    });

    // 監聽定位成功事件
    geolocateControl.on('geolocate', (event) => {
        locating = false;
        position.value = [event.coords.longitude, event.coords.latitude];
    });

    // 添加比例尺
    map.addControl(new mapboxgl.ScaleControl({
        maxWidth: 100,
        unit: 'metric'
    }), 'bottom-left');

    // 監聽 zoom 事件，動態縮放 marker 大小
    map.on('zoom', updateMarkerSizes);

    // 地圖載入完成事件
    map.on('load', () => {
        logger.info('地圖載入完成');

        // 設置地圖顯示語言為中文
        const layers = map?.getStyle().layers ?? []

        for (const layer of layers) {
            if (layer.type !== 'symbol') continue
            if (!layer.id.includes('label')) continue  // ✅ 只改 label 類

            const tf = (layer.layout as any)?.['text-field']
            if (!tf) continue

            map?.setLayoutProperty(layer.id, 'text-field', [
                'coalesce',
                ['get', 'name_zh-Hant'],
                ['get', 'name']
            ])
        }

        // 載入 public/mapData 下的 GeoJSON 疊圖
        addGeoJsonOverlays();

        // 載入置物櫃資料
        loadLockerData(true);

        // 定位與載入資料並行。
        autoLocateTimer = window.setTimeout(locate, 1000);
    });
};

// Safari 初次排版或網址列收合時，容器尺寸可能改變但沒有觸發 window.resize。
useResizeObserver(mapContainer, () => {
    map?.resize();
});

onMounted(() => {
    initMap();
});

onUnmounted(() => {
    window.clearTimeout(autoLocateTimer);
    // 清除標記
    markers.forEach(marker => marker.remove());
    markers.length = 0;
    markerUpdateFns.length = 0;

    map?.remove();
    map = null;
});

// 導出 map 實例供外部使用
defineExpose({
    map
});
</script>

<style>
html:has(.locker-home), body:has(.locker-home) {
    overflow: hidden;
    overscroll-behavior: none;
}
.locker-home {
    position: fixed;
    inset: 0;
    overflow: hidden;
    /* 允許列表滑動，雙指縮放由 Mapbox 處理。 */
    touch-action: pan-x pan-y;
    --surface: #fff;
    --edge: #e2e8f0;
    --ink: #172b46;
    --accent: #126cc5;
    --muted: #576c86;
    --tint: #e9f3ff;
    --float-shadow: 0 3px 14px #142f531c, 0 1px 3px #142f5312;
}
@media (prefers-color-scheme: dark) {
    .locker-home {
        --surface: #1e293b;
        --edge: #384861;
        --ink: #f1f5f9;
        --accent: #93c5fd;
        --muted: #cbd5e1;
        --tint: #18375d;
    }
    .locker-home .mapboxgl-ctrl-group button:not(.mapboxgl-ctrl-geolocate) span { filter: invert(1); }
}
.locker-home .chip {
    font-weight: 600;
    transition: background-color .18s, color .18s;
}
.locker-home .chip[aria-expanded=true], .locker-home .chip[aria-pressed=true], .locker-home .refresh-pill.updating {
    background: #126cc5;
    color: white;
}
.locker-home .refresh-pill, .locker-home .mapboxgl-ctrl-group {
    background: var(--surface);
    color: var(--accent);
    box-shadow: var(--float-shadow);
    border: 1px solid var(--edge);
}
.locker-home .refresh-pill {
    bottom: calc(36px + env(safe-area-inset-bottom));
    transition: background .2s, color .2s;
}
.locker-home .mapboxgl-ctrl-group {
    border-radius: 11px;
    overflow: hidden;
    margin: 0 12px 8px 0;
}
.locker-home .mapboxgl-ctrl-group button {
    width: 32px;
    height: 32px;
    border-color: var(--edge);
}
.locker-home .mapboxgl-ctrl-group .mapboxgl-ctrl-icon {
    scale: 0.8;
}
.locker-home .mapboxgl-ctrl-top-right {
    top: auto;
    bottom: calc(72px + env(safe-area-inset-bottom));
    display: flex;
    flex-direction: column-reverse;
    align-items: flex-end;
}
@media (max-height: 580px) and (orientation: landscape) {
    .locker-home .mapboxgl-ctrl-top-right { flex-direction: row-reverse; }
    .locker-home .mapboxgl-ctrl-group { display: flex; }
}
</style>
