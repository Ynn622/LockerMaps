<template>
    <Transition name="splash" @after-leave="emit('ready')">
        <div v-if="loading" role="status" @gesturestart.prevent
             class="fixed inset-0 z-[9999] touch-none grid place-items-center bg-[#F4F8FC]/95 dark:bg-gray-900/95 backdrop-blur-lg">
            <div class="text-center">
                <img src="/app-icon.png" alt="" class="rounded-[22%] mx-auto size-24 mb-4">
                <div class="font-['DM_Sans',system-ui,sans-serif] text-3xl font-bold tracking-[-0.04em] text-[#172B46] dark:text-white">
                    Locker<span class="text-[#1677D5] dark:text-blue-400">Maps</span>
                </div>
                <p class="mt-3 text-sm text-slate-600 dark:text-slate-300">正在尋找附近的置物櫃</p>
                <div class="mx-auto mt-5 h-1 w-28 rounded-full bg-blue-100 overflow-hidden">
                    <div class="progress h-full w-1/2 rounded-full bg-[#1677D5]"></div>
                </div>
            </div>
        </div>
    </Transition>
</template>

<script setup lang="ts">
import { ref } from 'vue';

const emit = defineEmits<{ ready: [] }>();
const loading = ref(true);
function hide() {
    loading.value = false;
}
defineExpose({ hide });
</script>

<style scoped>
@media (prefers-reduced-motion: no-preference) {
    img { animation: appear .42s ease-out; }
    .progress { animation: sweep 1s ease-in-out infinite alternate; }
    .splash-leave-active { transition: opacity .25s ease; pointer-events: none; }
    .splash-leave-to { opacity: 0; }
}
@keyframes appear {
    from { opacity: 0; transform: scale(.82); }
}
@keyframes sweep {
    to { transform: translateX(100%); }
}
</style>
