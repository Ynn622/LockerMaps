<template>
    <!-- 頂部標題列 Nav -->
    <div class="sticky top-0 z-1000 flex h-17 shrink-0 items-center justify-between px-4 bg-white/95 dark:bg-gray-900/95 backdrop-blur-md border-b border-slate-200 dark:border-gray-700">
        <a href="/" class="flex items-center gap-3">
            <img src="/app-icon.png" class="rounded-[22%] size-10" alt="">
            <span class="flex flex-col gap-0.5">
                <span class="font-['DM_Sans',system-ui,sans-serif] text-[22px] leading-6 font-bold tracking-[-0.8px] text-[#172B46] dark:text-gray-100">Locker<span class="text-[#1677D5] dark:text-blue-400">Maps</span></span>
                <span class="text-[11px] leading-[14px] font-medium tracking-[1.5px] text-[#637791] dark:text-slate-400">台灣置物櫃速查</span>
            </span>
        </a>
        <!-- 電腦版：選單列 -->
        <div class="hidden md:flex items-center px-3 gap-8 rounded-md text-sm font-bold">
            <button @click="shared()" class="text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-gray-100">推薦朋友</button>
            <button v-if="isMobileDevice && !standalone && !installed" @click="install"
                    class="text-gray-700 dark:text-gray-300 hover:text-blue-500">加入主畫面</button>
            <router-link to="/about" class="text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-gray-100">關於我們</router-link>
        </div>
        <!-- 手機版：漢堡選單 -->
        <button type="button" @click="toggleMenu" aria-label="主選單" aria-controls="mobileMenu" :aria-expanded="isMenuOpen"
            class="flex md:hidden size-11 -mr-3 flex-col items-center justify-center gap-1.5 text-[#172B46] dark:text-gray-100">
            <span v-for="line in 3" :key="line" class="h-0.5 w-5 rounded-full bg-current"></span>
        </button>
    </div>
    <!-- 手機版選單下拉 -->
    <div id="mobileMenu" :inert="!isMenuOpen" class="flex flex-col md:hidden top-17 px-4 gap-5 h-0 bg-white dark:bg-gray-800 shadow-md w-full text-sm font-bold opacity-0 overflow-hidden items-start"
        :class="[isMenuOpen ? 'z-40' : 'z-0', flow]">
        <button @click="shared()" class="first:mt-3 last:mb-3 text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-gray-100">推薦朋友</button>
        <button v-if="isMobileDevice && !standalone && !installed" @click="install"
                class="text-gray-700 dark:text-gray-300 hover:text-blue-500">加入主畫面</button>
        <router-link to="/about" class="first:mt-3 last:mb-3 text-gray-700 dark:text-gray-300 hover:text-gray-900 dark:hover:text-gray-100">關於我們</router-link>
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
import { installed, standalone, isMobileDevice, isAppleMobile, requestInstall } from '@/utilities/install';
import InstallIcon from './InstallIcon.vue';
import gsap from 'gsap';
import { useToast } from '@/composables/useToast';

defineProps<{ 
    flow: string;
}>();

const toast = useToast();

// 從區網測試或主畫面開啟時，也分享朋友能存取的公開網址。
const shareUrl = 'https://lockermaps.net/';
const shareDialog = ref<HTMLDialogElement>();
const copyFailed = ref(false);

async function shared() {
    if (isMenuOpen.value) toggleMenu();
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
    if (isMenuOpen.value) toggleMenu();
    if (!await requestInstall()) guide.value?.showModal();
}

const toggleMenu = () => {
    isMenuOpen.value = !isMenuOpen.value;
    if (isMenuOpen.value) {
        showMobileMenu();
    } else {
        hideMobileMenu();
    }
};

const showMobileMenu = () => {
    const menu = document.getElementById('mobileMenu');
    gsap.to(menu,
        { height: 'auto', opacity: 1, duration: 0.3, ease: 'power2.out' }
    );
};

const hideMobileMenu = () => {
    const menu = document.getElementById('mobileMenu');
    gsap.to(menu, {
        height: 0,
        opacity: 0,
        duration: 0.3,
        ease: 'power2.in'
    });
};

</script>
