import type { Map, FilterSpecification } from 'mapbox-gl';

/** 保留台灣以外的交通標示，以及站內出入口、渡輪等未被取代的資訊。 */
function hideLocalMetroLabels(map: Map) {
    if (!map.getLayer('transit-label')) return;
    const original = map.getFilter('transit-label');
    const keep: FilterSpecification = ['!', ['all',
        ['match', ['get', 'mode'], ['metro_rail', 'light_rail'], true, false],
        ['!=', ['get', 'stop_type'], 'entrance'],
        ['within', {
            type: 'Polygon',
            coordinates: [[[119.9, 21.8], [122.1, 21.8], [122.1, 25.4],
                [121.1, 25.4], [119.9, 24.3], [119.9, 21.8]]],
        }],
    ]];
    map.setFilter('transit-label', original ? ['all', original, keep] : keep);
}

/** 軌道在底圖文字下方，站名由 Mapbox 排版避讓。置物櫃仍是獨立的 DOM 標記。 */
export function addRailLayers(map: Map) {
    const before = map.getLayer('road-label') ? 'road-label' : undefined;
    map.addSource('rail-tracks', {
        type: 'geojson', data: '/mapData/rail-tracks.geojson',
        attribution: '<a href="/mapData/rail-credits.txt" target="_blank">軌道資料 © TDX / ianlkl11234s</a>',
    });
    map.addLayer({
        id: 'rail-lines', type: 'line', source: 'rail-tracks', minzoom: 9,
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: {
            'line-color': ['get', 'color'],
            'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.3, 14, 3, 18, 5],
            'line-opacity': 0.86,
        },
    }, before);

    // 等 GeoJSON 解析成功才替換原有捷運標籤。下載失敗時維持底圖站名。
    function onStationsReady(event: { sourceId?: string; sourceDataType?: string }) {
        if (event.sourceId !== 'rail-stations' || event.sourceDataType !== 'metadata') return;
        map.off('sourcedata', onStationsReady);
        hideLocalMetroLabels(map);
    }
    map.on('sourcedata', onStationsReady);
    map.addSource('rail-stations', { type: 'geojson', data: '/mapData/rail-stations.geojson' });
    map.addLayer({
        id: 'rail-dots', type: 'circle', source: 'rail-stations', minzoom: 11,
        paint: {
            'circle-color': '#fff',
            'circle-radius': ['interpolate', ['linear'], ['zoom'], 11, 1.6, 15, 3.5],
            'circle-stroke-color': ['get', 'color'],
            'circle-stroke-width': 1.8,
        },
    }, before);
    map.addLayer({
        id: 'rail-names', type: 'symbol', source: 'rail-stations', minzoom: 12,
        filter: ['!', ['has', 'sharedLabel']],
        layout: {
            'text-field': ['get', 'name'],
            'text-font': ['DIN Pro Medium', 'Arial Unicode MS Regular'],
            'text-size': ['interpolate', ['linear'], ['zoom'], 12, 11, 16, 14],
            'text-variable-anchor': ['right', 'top', 'bottom', 'left'],
            'text-radial-offset': 0.85,
            'text-padding': 4,
        },
        paint: { 'text-color': '#193557', 'text-halo-color': '#fff', 'text-halo-width': 1.6 },
    });
}
