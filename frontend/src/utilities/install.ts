import { computed, ref, shallowRef } from 'vue';
import { useMediaQuery } from '@vueuse/core';

interface InstallEvent extends Event {
    prompt(): Promise<{ outcome: 'accepted' | 'dismissed' }>;
}

export const isAppleMobile = /iPhone|iPad|iPod/.test(navigator.userAgent)
    || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
export const isMobileDevice = isAppleMobile || /Android/.test(navigator.userAgent);
export const standalone = useMediaQuery('(display-mode: standalone)');
export const installed = ref((navigator as Navigator & { standalone?: boolean }).standalone === true);

export const showInstall = computed(() => isMobileDevice && !standalone.value && !installed.value);

// 跨頁保留瀏覽器提供的一次性安裝提示。
const pending = shallowRef<InstallEvent>();
window.addEventListener('beforeinstallprompt', event => {
    if (!isMobileDevice) return;
    event.preventDefault();
    pending.value = event as InstallEvent;
});
window.addEventListener('appinstalled', () => {
    pending.value = undefined;
    installed.value = true;
});

export async function requestInstall() {
    const event = pending.value;
    if (!event) return false;
    pending.value = undefined;
    try {
        await event.prompt();
        return true;
    } catch {
        return false;
    }
}
