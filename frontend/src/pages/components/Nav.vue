<template>
    <!-- 頂部標題列 Nav -->
    <div ref="bar" class="sticky top-0 z-1000 flex h-17 shrink-0 items-center justify-between px-4 md:px-6 bg-white/95 dark:bg-gray-900/95 backdrop-blur-md border-b border-slate-200 dark:border-gray-700">
        <router-link to="/" class="flex items-center gap-2.5" @click="isMenuOpen = false">
            <img src="/app-icon.png" class="rounded-[22%] size-10" alt="">
            <span class="flex flex-col gap-0.5">
                <span class="font-['DM_Sans',system-ui,sans-serif] text-[22px] leading-6 font-bold tracking-[-0.8px] text-[#172B46] dark:text-gray-100">Locker<span class="text-[#1677D5] dark:text-blue-400">Maps</span></span>
                <span class="text-[11px] leading-[14px] font-medium tracking-[1.5px] text-[#637791] dark:text-slate-400">台灣置物櫃速查</span>
            </span>
        </router-link>
        <button ref="toggle" data-tour="install" type="button" aria-label="主選單" aria-controls="mobileMenu"
                :aria-expanded="isMenuOpen" @click="isMenuOpen = !isMenuOpen"
                class="grid md:hidden size-11 -mr-1 place-items-center rounded-xl text-[#172B46] dark:text-gray-100 aria-expanded:bg-blue-50 aria-expanded:text-blue-700 dark:aria-expanded:bg-slate-800 dark:aria-expanded:text-blue-300">
            <svg class="size-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
                <path :d="isMenuOpen ? 'M5 5l14 14M5 19L19 5' : 'M3 5h18M3 12h18M3 19h18'" />
            </svg>
        </button>
        <nav id="mobileMenu" aria-label="網站導覽" :class="{ open: isMenuOpen }"
             class="nav-links flex flex-col md:flex-row gap-1 text-sm font-semibold text-[#223752] dark:text-slate-100">
            <button v-if="onTour" @click="closeMenu(); onTour()">
                <i class="fa-regular fa-compass" aria-hidden="true"></i>使用導覽
            </button>
            <button @click="shared">
                <i class="fa-solid fa-arrow-up-from-bracket" aria-hidden="true"></i>推薦朋友
            </button>
            <button v-if="showInstall" data-tour="install" @click="install">
                <i class="fa-regular fa-square-plus" aria-hidden="true"></i>加入主畫面
            </button>
            <router-link v-if="$route.name === 'about'" to="/" @click="closeMenu">
                <i class="fa-regular fa-map" aria-hidden="true"></i>回到地圖
            </router-link>
            <router-link v-else to="/about" @click="closeMenu">
                <i class="fa-solid fa-circle-info" aria-hidden="true"></i>關於我們
            </router-link>
        </nav>
    </div>
    <dialog ref="shareDialog" aria-labelledby="share-title"
            class="m-auto w-80 max-w-[90vw] rounded-2xl p-5 text-slate-800 dark:bg-slate-800 dark:text-white backdrop:bg-slate-950/50">
        <h2 id="share-title" class="text-lg font-bold">分享 LockerMaps</h2>
        <p class="mt-3 text-sm" aria-live="polite">{{ copyFailed ? '請長按下方網址，選擇「複製」。' : '複製網址後，貼到訊息中分享給朋友。' }}</p>
        <input readonly aria-label="分享網址" :value="shareUrl" @focus="selectUrl"
               class="my-4 w-full rounded-lg border border-slate-400 p-2 text-base">
        <div class="flex gap-3">
            <button class="flex-1 rounded-xl py-2" @click="shareDialog?.close()">關閉</button>
            <button class="flex-1 rounded-xl bg-[#126cc5] py-2 font-semibold text-white" @click="copyUrl">複製網址</button>
        </div>
    </dialog>
    <dialog ref="guide" aria-labelledby="install-title"
            class="m-auto w-80 max-w-[90vw] rounded-2xl p-5 text-slate-800 dark:bg-slate-800 dark:text-white backdrop:bg-slate-950/50">
        <h2 id="install-title" class="flex items-center gap-3 text-lg font-bold">
            <img src="/app-icon.png" alt="" class="rounded-[22%] size-10">加入主畫面
        </h2>
        <ol class="my-5 list-decimal pl-5 space-y-2 text-sm leading-6">
            <template v-if="isAppleMobile">
                <li>用 Safari 開啟 LockerMaps。</li>
                <li>點選「<InstallIcon name="share" />分享」。</li>
                <li>點選「<InstallIcon name="down" />檢視更多」。</li>
                <li>選擇「<InstallIcon name="add" />加入主畫面」。</li>
                <li>若有「作為網頁 App 打開」，請開啟後點選「加入」。</li>
            </template>
            <template v-else>
                <li>用 Chrome 開啟 LockerMaps，點選右上角的「<InstallIcon name="menu" />更多選項」。</li>
                <li>選擇「<InstallIcon name="add" />加到主畫面」或「安裝應用程式」。</li>
                <li>依畫面提示確認安裝或建立捷徑。</li>
            </template>
        </ol>
        <button class="w-full rounded-xl bg-[#126cc5] py-2 font-semibold text-white" @click="guide?.close()">知道了</button>
    </dialog>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { showInstall, isAppleMobile, requestInstall } from '@/utilities/install';
import InstallIcon from './InstallIcon.vue';
import { onClickOutside, onKeyStroke } from '@vueuse/core';
import { useToast } from '@/composables/useToast';

defineProps<{
    onTour?: () => void;
}>();

const toast = useToast();

// 從區網測試或主畫面開啟時，也分享朋友能存取的公開網址。
const shareUrl = 'https://lockermaps.net/';
const shareDialog = ref<HTMLDialogElement>();
const copyFailed = ref(false);

async function shared() {
    closeMenu();
    if (navigator.share) {
        try {
            await navigator.share({ title: 'LockerMaps - 台灣置物櫃速查', url: shareUrl });
            return;
        } catch (error) {
            if (error instanceof Error && error.name === 'AbortError') return;
        }
    }
    copyFailed.value = false;
    shareDialog.value?.showModal();
}

function selectUrl(event: FocusEvent) {
    (event.target as HTMLInputElement).select();
}

async function copyUrl() {
    try {
        await navigator.clipboard.writeText(shareUrl);
        shareDialog.value?.close();
        toast?.show('已複製分享網址', 'success');
    } catch {
        copyFailed.value = true;
    }
}

const isMenuOpen = ref(false);
const guide = ref<HTMLDialogElement>();

async function install() {
    closeMenu();
    if (!await requestInstall()) guide.value?.showModal();
}

const bar = ref<HTMLElement>();
const toggle = ref<HTMLButtonElement>();

function closeMenu() {
    if (!isMenuOpen.value) return;
    isMenuOpen.value = false;
    toggle.value?.focus({ preventScroll: true });
}

onClickOutside(bar, () => { isMenuOpen.value = false; });
onKeyStroke('Escape', closeMenu);
</script>

<style scoped>
.nav-links > * {
    display: flex;
    align-items: center;
    gap: 9px;
    padding: 10px 12px;
    border-radius: 10px;
}
.nav-links i {
    width: 18px;
    text-align: center;
    font-size: 16px;
    color: #126cc5;
}
.nav-links > :is(:hover, :focus-visible) {
    background: #1677d510;
}
@media (width < 48rem) {
    .nav-links {
        position: absolute;
        top: calc(100% + 8px);
        right: 12px;
        width: min(216px, 92vw);
        padding: 6px;
        max-height: calc(100dvh - 92px);
        overflow-y: auto;
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        box-shadow: 0 10px 32px #10294f26;
        transform-origin: top right;
        visibility: hidden;
        opacity: 0;
        transform: translateY(-6px) scale(.97);
    }
    .nav-links.open {
        visibility: visible;
        opacity: 1;
        transform: none;
    }
    .nav-links > * { min-height: 46px; gap: 14px; font-size: 15px; }
    @media (prefers-reduced-motion: no-preference) {
        .nav-links { transition: opacity .16s, transform .16s, visibility .16s; }
    }
}
@media (prefers-color-scheme: dark) {
    .nav-links i { color: #93c5fd; }
    .nav-links > :is(:hover, :focus-visible) { background: #93c5fd1a; }
    @media (width < 48rem) {
        .nav-links { background: #1e293b; border-color: #384861; }
    }
}
</style>
