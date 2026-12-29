<template>
    <div ref="root" class="search absolute top-2 left-3 right-3 md:left-auto md:right-4 md:top-3 md:w-[360px] text-[#172B46] dark:text-slate-100"
         :class="expanded ? 'z-40' : 'z-30'" @keydown.esc="dismiss">
        <div data-tour="search" class="surface flex items-center gap-3 px-4 h-12 focus-within:ring-2 ring-[#1677D5]">
            <i class="fa-solid fa-magnifying-glass text-[#1677D5] dark:text-blue-400"></i>
            <input v-model="query" type="text" aria-label="搜尋站點" autocomplete="off" enterkeyhint="search"
                   placeholder="搜尋車站、地點或櫃位" class="flex-1 min-w-0 text-base outline-none placeholder:text-slate-500 dark:placeholder:text-slate-400"
                   @focus="open" @click="open" @input="open"
                   @keydown.enter.prevent="selectFirst">
            <button v-if="query" aria-label="清除搜尋" class="size-8 text-slate-500" @click="query = ''; open()">
                <i class="fa-solid fa-circle-xmark"></i>
            </button>
        </div>
        <div class="mt-1.5 flex items-center justify-between gap-2">
            <button data-tour="nearby" class="chip" :disabled="!position" :aria-expanded="showNearby" @click="nearby">
                <i class="fa-solid fa-location-arrow" aria-hidden="true"></i>附近站點
                <i class="fa-solid fa-chevron-down text-[10px] transition-transform"
                   :class="{ 'rotate-180': showNearby }" aria-hidden="true"></i>
            </button>
            <button data-tour="available" class="chip" :aria-pressed="availableOnly" @click="toggleAvailable">
                <i class="fa-solid" :class="availableOnly ? 'fa-check' : 'fa-box-open'" aria-hidden="true"></i>只看有空櫃
            </button>
        </div>

        <div v-if="showNearby || (expanded && term)" :key="term" class="surface mt-1.5 max-h-[min(45dvh,420px,calc(100dvh-196px))] overflow-y-auto overscroll-contain">
            <p v-if="!results.length" class="p-4 text-sm">找不到符合的站點，請調整搜尋或篩選條件</p>
            <button v-for="item in results" :key="stationKey(item.station)" @click="select(item.station)"
                    class="flex w-full gap-3 items-center text-left py-3 px-4 border-b last:border-0 border-slate-100 dark:border-slate-700 hover:bg-blue-50 dark:hover:bg-slate-700">
                <span class="flex-1 min-w-0">
                    <strong class="flex items-center gap-1.5 text-sm">
                        <img :src="providers[item.station.type].icon" alt=""
                             class="size-5 shrink-0 rounded bg-white p-px">
                        <span class="truncate">{{ item.station.station }}</span>
                    </strong>
                    <span class="mt-1 flex flex-wrap gap-1 h-5 overflow-hidden">
                        <span class="station-tag compact provider-tag" :style="{ '--provider': providers[item.station.type].color }">
                            {{ getTypeDisplayName(item.station.type) }}
                        </span>
                        <span v-for="tag in item.station.tag" :key="tag" class="station-tag compact" :class="getTagColorClass(tag)">{{ tag }}</span>
                    </span>
                </span>
                <span class="shrink-0 self-start text-right text-xs">
                    <span class="block font-semibold leading-5" :class="item.empty ? 'text-emerald-700 dark:text-emerald-400' : 'text-slate-500 dark:text-slate-300'">
                        {{ item.empty === null ? '無即時資訊' : item.empty ? item.empty + ' 個空櫃' : '已滿' }}
                    </span>
                    <span v-if="item.distance" class="block mt-1 leading-5 text-slate-500 dark:text-slate-300">{{ item.distance }}</span>
                </span>
            </button>
        </div>
        <button v-else-if="!visible.length && availableOnly" class="surface mt-1 p-3 text-sm w-full" @click="toggleAvailable">沒有符合的站點 · 清除篩選</button>
    </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { onClickOutside } from '@vueuse/core';
import mapboxgl from 'mapbox-gl';
import type { StationData } from '@/utilities/lockerApi';
import { providers } from '@/utilities/providers';
import { countEmpty, stationKey } from '@/utilities/lockerFilters';
import { getTagColorClass, getTypeDisplayName } from '@/utilities/colorUtils';

const props = defineProps<{
    visible: StationData[];
    position: [number, number] | null;
}>();
const availableOnly = defineModel<boolean>({ required: true });
const emit = defineEmits<{ select: [station: StationData]; interact: [] }>();
const root = ref<HTMLElement>();
const query = ref('');
const expanded = ref(false);
const term = computed(() => normalize(query.value));
const showNearby = computed(() => expanded.value && !term.value && !!props.position);

try {
    localStorage.removeItem('lockermaps-recent');
} catch {
    // 瀏覽器停用本機儲存時仍可搜尋。
}

function normalize(value: string) {
    return value.toLowerCase().replace(/\s/g, '').replace(/臺/g, '台').replace(/北車/g, '台北車站');
}

const results = computed(() => {
    if (!expanded.value || (!term.value && !props.position)) return [];
    const origin = props.position && new mapboxgl.LngLat(...props.position);
    let stations = props.visible;
    if (term.value) {
        stations = stations.filter(s => [
            s.station, s.type, getTypeDisplayName(s.type), ...(s.tag ?? []), ...s.details.map(d => d.loc)
        ].some(value => normalize(value || '').includes(term.value)));
    } else if (origin) {
        stations = stations.filter(s => s.lng && s.lat);
    }

    const rows = stations.map(station => ({
        station,
        empty: countEmpty(station.details),
        meters: origin && station.lng && station.lat
            ? origin.distanceTo(new mapboxgl.LngLat(station.lng, station.lat)) : null
    }));
    rows.sort((a, b) => {
        if (a.meters !== b.meters) return (a.meters ?? Infinity) - (b.meters ?? Infinity);
        // 同距離或無定位時，空櫃多的優先，未回報櫃況的排最後。
        return (b.empty ?? -1) - (a.empty ?? -1);
    });
    return rows.slice(0, 10).map(({ station, empty, meters }) => ({
        station,
        empty,
        distance: meters == null ? '' : meters < 1000 ? Math.round(meters) + ' m' : (meters / 1000).toFixed(1) + ' km'
    }));
});

function open() {
    if (expanded.value) return;
    expanded.value = true;
}
function dismiss() {
    expanded.value = false;
}
onClickOutside(root, dismiss);

function toggleAvailable() {
    emit('interact');
    availableOnly.value = !availableOnly.value;
}
function nearby() {
    if (showNearby.value) return dismiss();
    query.value = '';
    open();
}
function select(station: StationData) {
    query.value = '';
    dismiss();
    emit('select', station);
}
function selectFirst(event: KeyboardEvent) {
    if (!event.isComposing && results.value[0]) {
        (event.target as HTMLInputElement).blur();
        select(results.value[0].station);
    }
}
defineExpose({ dismiss, root });
</script>

<style scoped>
.provider-tag {
    background: color-mix(in srgb, var(--provider) 9%, white);
    color: color-mix(in srgb, var(--provider) 75%, black);
    box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--provider) 16%, transparent);
    letter-spacing: .01em;
}
.surface, .chip {
    background: var(--surface);
    box-shadow: var(--float-shadow);
    border: 1px solid var(--edge);
    border-radius: 16px;
}
.chip {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 7px;
    padding: 0 12px;
    min-height: 36px;
    font-size: 13px;
    font-weight: 600;
    border-radius: 999px;
    white-space: nowrap;
}
.chip i { color: var(--accent); }
.chip:disabled { color: var(--muted); opacity: .65; cursor: not-allowed; }
.chip:disabled i { color: inherit; }
.chip[aria-expanded=true] i, .chip[aria-pressed=true] i { color: inherit; }
</style>
