<template>
    <dialog ref="dialog" aria-labelledby="tour-title" aria-describedby="tour-body"
            class="fixed inset-0 m-0 h-dvh w-full max-h-none max-w-none overflow-hidden bg-transparent backdrop:bg-transparent"
            @cancel.prevent="finish">
        <div class="spotlight absolute pointer-events-none" :style="highlight"></div>
        <section ref="card" class="absolute w-[min(340px,calc(100%-32px))] max-h-[calc(100%-24px)] overflow-auto rounded-2xl bg-white p-5 text-[#172B46] shadow-xl dark:bg-slate-800 dark:text-white"
                 :style="placement">
            <div class="flex items-center justify-between text-sm">
                <div class="flex items-center gap-2 font-semibold text-blue-700 dark:text-blue-300">
                    <img src="/app-icon.png" alt="" class="size-6 rounded-md">
                    使用導覽 <span class="tabular-nums">{{ index + 1 }} / {{ steps.length }}</span>
                </div>
                <button class="p-1 text-slate-500 dark:text-slate-300" @click="finish">跳過</button>
            </div>
            <div aria-live="polite" aria-atomic="true">
                <h2 id="tour-title" class="mt-3 text-xl font-bold">{{ step.title }}</h2>
                <p id="tour-body" class="mt-1 text-sm leading-6 text-slate-600 dark:text-slate-300">{{ step.body }}</p>
            </div>
            <div class="mt-5 flex items-center justify-between">
                <button v-if="index" class="py-2 text-sm font-semibold" @click="index--">上一步</button>
                <button autofocus class="ml-auto rounded-xl bg-[#126cc5] px-5 py-2.5 text-sm font-bold text-white"
                        @click="index === steps.length - 1 ? finish() : index++">
                    {{ index === steps.length - 1 ? '開始找櫃' : '下一步' }}
                </button>
            </div>
        </section>
    </dialog>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { useResizeObserver } from '@vueuse/core';

import { showInstall } from '@/utilities/install';

const basicSteps = [
    { target: 'search', title: '想在哪裡寄放行李？', body: '輸入車站、地點或櫃位名稱，例如「北車」，再點選搜尋結果查看櫃位。' },
    { target: 'nearby', title: '從最近的站點找起', body: '允許定位後，點「附近站點」就能按距離查看空櫃。沒有開啟定位也能直接搜尋。' },
    { target: 'available', title: '只看還有空櫃的站點', body: '開啟「只看有空櫃」篩選，再點地圖上的站點，就能查看空櫃數、尺寸和費用。' },
    { target: 'update', title: '出發前再確認一次', body: '這裡會顯示資料更新時間。點右側的更新按鈕，就能重新查詢櫃況。' }
];
const installStep = {
    target: 'install',
    title: '下次找櫃更方便',
    body: '如果覺得 LockerMaps 不錯，可以從右上角選單選擇「加入主畫面」，下次直接點圖示就能開啟地圖。'
};
const steps = computed(() => showInstall.value ? [...basicSteps, installStep] : basicSteps);
const key = 'lockermaps.tour.v1';
const dialog = ref<HTMLDialogElement>();
const card = ref<HTMLElement>();
const index = ref(0);
const step = computed(() => steps.value[index.value]!);
const highlight = ref({});
const placement = ref({});

function position() {
    const root = dialog.value;
    const box = card.value;
    if (!root?.open || !box) return;
    const targets = root.parentElement?.querySelectorAll<HTMLElement>('[data-tour="' + step.value.target + '"]');
    const target = Array.from(targets ?? []).find(el => el.offsetWidth > 0);
    if (!target) return;
    const r = target.getBoundingClientRect();
    const width = root.clientWidth;
    const height = root.clientHeight;
    highlight.value = {
        left: r.left - 4 + 'px', top: r.top - 4 + 'px',
        width: r.width + 8 + 'px', height: r.height + 8 + 'px'
    };
    // 橫向螢幕上下空間不足時，優先放到目標旁邊。
    if (r.bottom + 16 + box.offsetHeight > height - 12 && r.top < box.offsetHeight + 28) {
        const left = r.left - box.offsetWidth - 16;
        const right = r.right + 16;
        if (left >= 16 || right + box.offsetWidth <= width - 16) {
            placement.value = {
                left: (left >= 16 ? left : right) + 'px',
                top: (height - box.offsetHeight) / 2 + 'px'
            };
            return;
        }
    }
    const x = r.left + r.width / 2 - box.offsetWidth / 2;
    const y = r.bottom + 16 + box.offsetHeight <= height - 12
        ? r.bottom + 16 : r.top - box.offsetHeight - 16;
    placement.value = {
        left: Math.max(16, Math.min(x, width - box.offsetWidth - 16)) + 'px',
        top: Math.max(12, Math.min(y, height - box.offsetHeight - 12)) + 'px'
    };
}

watch(steps, list => { index.value = Math.min(index.value, list.length - 1); });
watch(index, position, { flush: 'post' });
useResizeObserver([dialog, card], position);

function start() {
    index.value = 0;
    dialog.value?.showModal();
    position();
}

function firstVisit() {
    try {
        if (localStorage.getItem(key)) return;
    } catch {
        // 無法儲存偏好時，仍可從選單手動開啟。
        return;
    }
    start();
}

function finish() {
    dialog.value?.close();
    try {
        localStorage.setItem(key, 'done');
    } catch {
        // 瀏覽器可能限制網站儲存。
    }
}

defineExpose({ start, firstVisit });
</script>

<style scoped>
.spotlight {
    border-radius: 18px;
    box-shadow: 0 0 0 2px white, 0 0 0 100vmax rgb(8 20 42 / 62%);
}
@media (max-height: 430px) {
    section { padding: 10px 16px; }
    h2, section > div:last-child { margin-top: 4px; }
    section p { line-height: 1.25rem; }
}
@media (prefers-reduced-motion: no-preference) {
    .spotlight { transition: top .22s, left .22s, width .22s, height .22s; }
}
</style>
