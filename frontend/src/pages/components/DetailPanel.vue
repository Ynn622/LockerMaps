<template>
    <Transition name="sheet">
        <aside v-if="station" ref="panel" aria-label="站點詳情" class="detail-panel"
               :class="{ dragging: drag, 'owl-panel': station.type === 'OWL', 'mrt-panel': station.type === 'MRT' }"
               :style="{ '--height': height + '%', '--provider': providers[station.type].color,
                         '--label': station.type === 'Storeasy' ? STOREASY_YELLOW : 'white' }">
            <div class="sheet-head select-none touch-none px-4 pb-3 md:pt-4"
                 @pointerdown="startDrag" @pointermove="moveDrag" @pointerup="endDrag" @pointercancel="cancelDrag">
                <button class="handle block w-full pt-2.5 pb-1 md:hidden" aria-label="切換面板高度"
                        @click="toggleHeight">
                    <span class="block mx-auto w-10 h-1 rounded-full bg-current opacity-35"></span>
                </button>
                <div class="flex gap-2 items-start justify-between">
                    <div class="min-w-0 flex-1 break-words">
                        <h2 class="flex items-center gap-2 text-xl leading-6 font-bold">
                            <img :src="providers[station.type].icon" alt="" draggable="false"
                                 class="size-6 shrink-0 rounded-md bg-white p-0.5">
                            <span class="min-w-0">{{ station.station }}</span>
                        </h2>
                        <div class="mt-2 flex flex-wrap items-center gap-1.5 text-xs">
                            <span class="station-tag provider">{{ getTypeDisplayName(station.type) }}</span>
                            <span v-for="tag in station.tag" :key="tag" class="station-tag" :class="getTagColorClass(tag)">{{ tag }}</span>
                        </div>
                    </div>
                    <a v-if="station.lat && station.lng" class="flex h-9 shrink-0 items-center gap-1.5 rounded-full bg-black/15 px-3 text-sm font-semibold hover:bg-black/25"
                       target="_blank" rel="noopener noreferrer" aria-label="Google Maps 導航" title="Google Maps 導航"
                       :href="'https://www.google.com/maps/dir/?api=1&destination=' + station.lat + ',' + station.lng">
                        <i class="fa-solid fa-location-arrow text-xs" aria-hidden="true"></i>導航
                    </a>
                    <button class="size-9 shrink-0 rounded-full bg-slate-500/15" @click="close" aria-label="關閉站點詳情">
                        <i class="fa-solid fa-xmark text-lg"></i>
                    </button>
                </div>
            </div>
            <div ref="scrollArea" class="flex-1 overflow-y-auto overscroll-contain px-4">
                <div class="flex items-baseline gap-2 text-sm mt-2" aria-live="polite">
                    <template v-if="empty !== null">
                        <strong class="text-3xl tabular-nums" :class="summaryColor">{{ empty }}</strong> 個空櫃
                    </template>
                    <span v-else class="font-semibold">{{ matching.length ? '無即時櫃況' : '沒有符合的櫃型' }}</span>
                    <span v-if="station.type === 'Storeasy' && storeasyUpdating"
                          class="rounded-full px-2 py-1 text-xs text-amber-900 bg-amber-100">
                        <i class="fa-solid fa-rotate-right motion-safe:animate-spin"></i> 更新中
                    </span>
                    <span v-if="total !== null" class="muted ml-auto">共 {{ total }} 個</span>
                </div>
                <div v-if="ratio !== null" class="h-1.5 mt-2 rounded-full overflow-hidden"
                     :class="[summaryColor, empty === 0 ? 'bg-red-100 dark:bg-red-900' : 'bg-slate-100 dark:bg-slate-700']">
                    <div class="h-full rounded-full bg-current transition-[width]" :style="{ width: ratio + '%' }"></div>
                </div>
                <div class="flex items-center gap-1.5 flex-wrap my-2.5">
                    <i class="fa-solid fa-filter muted text-[11px]" aria-hidden="true"></i>
                    <button v-for="size in ['全部', ...sizes]" :key="size" class="size-option" :data-size="size"
                            :aria-pressed="size === '全部' ? !selectedSizes.length : selectedSizes.includes(size)"
                            @click="toggleSize(size)">{{ size }}</button>
                    <label class="ml-auto flex items-center gap-1.5 whitespace-nowrap text-[13px] cursor-pointer">
                        <input type="checkbox" v-model="onlyEmpty" class="size-3.5 accent-[#1677D5]">只看有空櫃
                    </label>
                </div>
                <p v-if="!rows.length" class="muted text-sm text-center py-5">沒有符合條件的櫃位，請調整篩選</p>
                <article v-for="(detail, index) in rows" :key="index"
                         class="border-t border-slate-200 dark:border-slate-700 py-2">
                    <div class="flex justify-between items-start gap-2">
                        <h3 class="font-semibold leading-6">{{ detail.loc || station.station }}</h3>
                        <span class="shrink-0 tabular-nums text-sm muted">
                            <strong class="text-lg" :class="emptyColor(detail.empty, detail.total)">{{ detail.empty ?? '—' }}</strong> / {{ detail.total ?? '—' }}
                        </span>
                    </div>
                    <div class="mt-0.5 flex items-center gap-2 text-sm muted">
                        <button v-if="detail.size_detail" class="badge" :data-size="detail.size"
                                :aria-expanded="expanded === detail" @click="expanded = expanded === detail ? null : detail">
                            {{ detail.size }} <i class="fa-solid fa-circle-info text-xs"></i>
                        </button>
                        <span v-else class="badge" :data-size="detail.size">{{ detail.size || '未提供尺寸' }}</span>
                        {{ detail.price || '未提供費用' }}
                        <span v-if="detail.id" class="ml-auto text-xs">第 {{ detail.id }} 櫃</span>
                    </div>
                    <p v-if="expanded === detail" class="mt-2 text-sm muted">{{ detail.size_detail }}</p>
                </article>
            </div>
        </aside>
    </Transition>
</template>

<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue';
import { onKeyStroke } from '@vueuse/core';
import type { StationData, LockerDetail } from '@/utilities/lockerApi';
import { countEmpty, lockerSizes } from '@/utilities/lockerFilters';
import { getTypeDisplayName, getTagColorClass, STOREASY_YELLOW } from '@/utilities/colorUtils';
import { providers } from '@/utilities/providers';

const props = defineProps<{ stations: StationData[]; storeasyUpdating: boolean }>();
const selected = ref<StationData | null>(null);
const station = computed(() => {
    const current = selected.value;
    if (!current) return null;
    return props.stations.find(s => s.type === current.type && s.station === current.station) ?? current;
});
const panel = ref<HTMLElement>();
const scrollArea = ref<HTMLElement>();
const onlyEmpty = ref(false);
const selectedSizes = ref<string[]>([]);
const expanded = shallowRef<LockerDetail | null>(null);
const sizes = computed(() => lockerSizes(station.value?.details ?? []));

function toggleSize(size: string) {
    if (size === '全部') selectedSizes.value = [];
    else if (selectedSizes.value.includes(size)) selectedSizes.value = selectedSizes.value.filter(s => s !== size);
    else selectedSizes.value.push(size);
}

// 總覽以所選尺寸計算，隱藏已滿的列時仍保留正確的分母。
const matching = computed(() => (station.value?.details ?? []).filter(d =>
    !selectedSizes.value.length || selectedSizes.value.includes(d.size)
));
const empty = computed(() => countEmpty(matching.value));
const total = computed(() => {
    if (!matching.value.length || matching.value.some(d => d.total == null)) return null;
    return matching.value.reduce((sum, d) => sum + (d.total ?? 0), 0);
});
const ratio = computed(() => {
    if (!total.value || empty.value === null || matching.value.some(d => d.empty == null)) return null;
    return Math.min(100, 100 * empty.value / total.value);
});
const rows = computed(() => matching.value
    .filter(d => !onlyEmpty.value || (d.empty ?? 0) > 0)
    .sort((a, b) => a.id - b.id)
);

function emptyColor(available: number | null, capacity: number | null, normal = 'text-emerald-700 dark:text-emerald-400') {
    if (available == null) return '';
    if (available === 0) return 'text-red-600 dark:text-red-400';
    if (capacity && available / capacity <= 0.2) return 'text-orange-700 dark:text-orange-400';
    return normal;
}

const summaryColor = computed(() => emptyColor(empty.value, total.value, 'text-[#1677D5] dark:text-blue-400'));

// 手機面板只從標題區拖曳，清單保留原生捲動。
const defaultHeight = 50;
const height = ref(defaultHeight);
const drag = ref<{ y: number; height: number; container: number; id: number } | null>(null);
let moved = false;
function startDrag(event: PointerEvent) {
    const container = panel.value?.parentElement?.clientHeight;
    if (!container || !event.isPrimary || event.button !== 0 || window.matchMedia('(min-width: 48rem)').matches) return;
    if ((event.target as Element).closest('a, button:not(.handle)')) return;
    moved = false;
    drag.value = { y: event.clientY, height: height.value, container, id: event.pointerId };
    (event.target as Element).setPointerCapture(event.pointerId);
}
function moveDrag(event: PointerEvent) {
    const start = drag.value;
    if (!start || start.id !== event.pointerId) return;
    const delta = start.y - event.clientY;
    if (Math.abs(delta) > 5) moved = true;
    if (moved) height.value = Math.max(8, Math.min(100, start.height + 100 * delta / start.container));
}
function endDrag(event: PointerEvent) {
    if (!drag.value || event.pointerId !== drag.value.id) return;
    drag.value = null;
    if (!moved) return;
    if (height.value < 20) close();
    else height.value = height.value < 47 ? 34 : height.value < 78 ? 62 : 96;
}
function cancelDrag() {
    if (drag.value) height.value = drag.value.height;
    drag.value = null;
}
function toggleHeight(event: MouseEvent) {
    if (event.detail && moved) return;
    height.value = height.value === 96 ? 34 : 96;
}
function show(data: StationData, availableOnly: boolean) {
    cancelDrag();
    if (!selected.value) height.value = defaultHeight;
    selected.value = data;
    selectedSizes.value = [];
    onlyEmpty.value = availableOnly;
    expanded.value = null;
    scrollArea.value?.scrollTo(0, 0);
}
function close() {
    cancelDrag();
    selected.value = null;
}
onKeyStroke('Escape', close);
defineExpose({ show, close, panel });
</script>

<style scoped>
.detail-panel {
    position: absolute;
    inset: auto 0 0;
    z-index: 35;
    display: flex;
    flex-direction: column;
    height: var(--height);
    min-height: min(190px, 95%);
    border-radius: 22px 22px 0 0;
    overflow: hidden;
    background: var(--surface);
    color: var(--ink);
    box-shadow: 0 -5px 32px #10294f22;
    transition: height .24s ease, transform .28s ease;
}
.dragging { transition: none; }
.sheet-enter-from, .sheet-leave-to { transform: translateY(105%); }
.sheet-head {
    background: var(--provider);
    color: white;
}
.mrt-panel .sheet-head {
    background: linear-gradient(115deg, #269363 0%, #168B97 45%, #296FC6 100%);
}
.provider {
    color: var(--provider);
    background: var(--label);
    letter-spacing: .01em;
}
.owl-panel .provider { color: #B74810; }
.muted { color: var(--muted); }
[data-size="全部"] { --size-color: #126cc5; }
[data-size="S"] { --size-color: #087568; }
[data-size="M"] { --size-color: #205eb2; }
[data-size="L"] { --size-color: #7141b5; }
[data-size="手機充電"] { --size-color: #904c12; }
.size-option, .badge {
    --tone: var(--size-color, #52637a);
    background: color-mix(in srgb, var(--tone) 11%, var(--surface));
    color: var(--tone);
    font-weight: 600;
}
@media (prefers-color-scheme: dark) {
    .size-option, .badge {
        background: color-mix(in srgb, var(--tone) 32%, var(--surface));
        color: color-mix(in srgb, var(--tone) 36%, white);
    }
}
.size-option[aria-pressed=true] {
    background: var(--tone);
    color: white;
}
@media (prefers-color-scheme: dark) {
    .size-option[aria-pressed=false] {
        background: transparent;
        box-shadow: inset 0 0 0 1px color-mix(in srgb, currentColor 45%, transparent);
    }
    .size-option[aria-pressed=true] {
        background: color-mix(in srgb, var(--tone) 45%, white);
        color: #0f172a;
        font-weight: 700;
    }
}
.size-option {
    transition: background-color .18s, color .18s;
    min-width: 32px;
    min-height: 26px;
    padding: 3px 9px;
    border-radius: 8px;
    font-size: 12px;
}
.badge {
    border-radius: 6px;
    padding: 3px 9px;
}
@media (width < 48rem) {
    .detail-panel { padding-bottom: env(safe-area-inset-bottom); }
}
@media (min-width: 48rem) {
    .detail-panel {
        inset: 16px auto 16px 16px;
        width: min(400px, 46%);
        height: auto;
        border-radius: 20px;
    }
    .sheet-enter-from, .sheet-leave-to { transform: translateX(-110%); }
}
@media (prefers-reduced-motion: reduce) {
    .detail-panel { transition: none; }
}
</style>
