<template>
    <div class="min-h-screen bg-[#F4F8FC] text-[#172B46] dark:bg-gray-900 dark:text-gray-100">
        <Nav />

        <main ref="aboutPage" class="mx-auto max-w-3xl px-4 md:px-6">
            <header class="flex flex-wrap items-center justify-center gap-x-[clamp(1rem,5vw,1.75rem)] gap-y-5 py-8 sm:py-10">
                <img src="/app-icon.png" alt="" class="rounded-[22%] size-[clamp(5rem,27vw,9rem)] shrink-0">
                <div class="text-[#617693] dark:text-slate-300">
                    <h1 class="font-['DM_Sans',system-ui,sans-serif] text-[clamp(1.5rem,7vw,2.25rem)] leading-tight font-bold tracking-[-0.04em] text-[#172B46] dark:text-gray-100">
                        <span class="sr-only">關於 </span>Locker<span class="text-[#1677D5] dark:text-blue-400">Maps</span>
                    </h1>
                    <p lang="en" class="mt-1 sm:mt-2 text-[clamp(0.625rem,2.8vw,0.9375rem)] font-semibold tracking-[0.045em]">
                        FIND A LOCKER. GO ANYWHERE.
                    </p>
                    <p class="mt-0.5 text-[clamp(0.75rem,3.4vw,1.125rem)] tracking-[0.04em]">找到置物櫃，出門更自在！</p>
                </div>
                <p class="flex w-full items-center justify-center divide-x divide-blue-300 dark:divide-blue-700 text-sm sm:text-base font-semibold tracking-wider text-slate-600 dark:text-slate-300">
                    <span class="pr-3 sm:pr-5">全台覆蓋</span>
                    <span class="px-3 sm:px-5">即時查詢</span>
                    <span class="pl-3 sm:pl-5">輕鬆寄物</span>
                </p>
            </header>

            <div class="space-y-5">
                <SectionCard title="資料來源" icon-class="fa-solid fa-layer-group" description="整合多家業者的即時空櫃資訊">
                    <ul class="divide-y divide-slate-100 dark:divide-slate-700">
                        <li v-for="source in dataSources" :key="source.title" class="group/row">
                            <component :is="source.link ? 'a' : 'div'" :href="source.link"
                                class="flex items-center gap-2.5 py-2.5 group-first/row:pt-0 group" :class="{ 'hover:text-blue-600 dark:hover:text-blue-400': source.link }">
                                <img v-if="source.icon" :src="source.icon" alt="" class="size-8 shrink-0 rounded-lg bg-white p-1">
                                <span v-else class="grid size-8 shrink-0 place-items-center text-xl text-[#1677D5] dark:text-blue-300">
                                    <i class="fa-solid fa-location-dot" aria-hidden="true"></i>
                                </span>
                                <h3 class="flex-1 font-semibold text-base leading-5">{{ source.title }}</h3>
                                <span v-if="source.note" class="rounded-md bg-slate-100 px-2 py-1 text-xs text-slate-600 dark:bg-slate-700 dark:text-slate-200">
                                    {{ source.note }}
                                </span>
                                <i v-if="source.link" aria-hidden="true" class="fa-solid fa-arrow-up-right-from-square text-xs text-slate-400 group-hover:text-current"></i>
                            </component>
                        </li>
                    </ul>
                    <p class="mt-3 text-sm leading-6 text-slate-600 dark:text-slate-300">
                        註：資料會定期更新，如有異動或錯誤，歡迎透過意見回饋告訴我們～
                    </p>
                </SectionCard>

                <SectionCard title="意見回饋" icon-class="fa-solid fa-comment-dots"
                    description="發現資料有誤、想補充新的置物櫃地點，或有使用上的建議？歡迎告訴我們。">
                    <form @submit.prevent="submitFeedback" class="grid gap-4 sm:grid-cols-2">
                        <div>
                            <label for="feedback-type" class="block text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">
                                回饋類型
                            </label>
                            <select 
                                id="feedback-type"
                                v-model="feedbackForm.type" 
                                class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-900 dark:text-gray-200"
                                required
                            >
                                <option value="">請選擇回饋類型</option>
                                <option value="suggestion">建議</option>
                                <option value="bug">錯誤回報</option>
                                <option value="data">資料更新/新增</option>
                                <option value="other">其他</option>
                            </select>
                        </div>

                        <div>
                            <label for="feedback-name" class="block text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">
                                暱稱
                            </label>
                            <input 
                                id="feedback-name"
                                v-model="feedbackForm.name" 
                                type="text" 
                                placeholder="請輸入您的暱稱"
                                class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-900 dark:text-gray-200 placeholder:text-gray-400 dark:placeholder:text-gray-500"
                                required
                            />
                        </div>

                        <div class="sm:col-span-2">
                            <label for="feedback-email" class="block text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">
                                Email（選填）
                            </label>
                            <input 
                                id="feedback-email"
                                v-model="feedbackForm.email" 
                                type="email" 
                                placeholder="請輸入您的 Email"
                                @input="handleEmailInput"
                                class="w-full px-3 py-2 border rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-white dark:bg-gray-900 dark:text-gray-200 placeholder:text-gray-400 dark:placeholder:text-gray-500"
                                :class="emailError ? 'border-red-500' : 'border-gray-300 dark:border-gray-600'"
                            />
                            <p v-if="emailError" class="text-red-500 text-sm mt-1">
                                <i class="fa-solid fa-circle-exclamation mr-1"></i>{{ emailError }}
                            </p>
                        </div>

                        <div class="sm:col-span-2">
                            <label for="feedback-content" class="block text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">
                                意見內容
                            </label>
                            <textarea 
                                id="feedback-content"
                                v-model="feedbackForm.content" 
                                rows="4"
                                minlength="5"
                                placeholder="請詳細描述您的意見或建議..."
                                class="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none bg-white dark:bg-gray-900 dark:text-gray-200 placeholder:text-gray-400 dark:placeholder:text-gray-500"
                                required
                            ></textarea>
                        </div>

                        <div class="sm:col-span-2 flex gap-3">
                            <button 
                                type="submit" 
                                :disabled="isSubmitting"
                                class="flex-1 bg-[#126CC5] hover:bg-[#105BA6] text-white font-semibold py-3 px-6 rounded-xl transition duration-200 disabled:bg-gray-400 disabled:cursor-not-allowed"
                            >
                                <i class="fa-solid fa-paper-plane mr-2"></i>
                                {{ isSubmitting ? '送出中...' : '送出回饋' }}
                            </button>
                            <button 
                                type="button" 
                                @click="resetForm"
                                class="px-6 py-3 border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 font-semibold rounded-xl hover:bg-gray-50 dark:hover:bg-gray-700 transition duration-200"
                            >
                                <i class="fa-solid fa-rotate-right mr-2"></i>清除
                            </button>
                        </div>
                    </form>
                </SectionCard>
            </div>

            <!-- Footer -->
            <footer class="text-center text-gray-500 dark:text-gray-400 text-sm py-8">
                <p>© 2026 LockerMaps. Made with <i class="fa-solid fa-heart text-red-500"></i> in Taiwan</p>
            </footer>
        </main>

        <!-- Toast 提示 -->
        <Toast ref="toastRef" />
    </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onBeforeUnmount } from 'vue';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Nav from './components/Nav.vue';
import Toast from './components/Toast.vue';
import SectionCard from './components/SectionCard.vue';
import { logger } from '../utilities/logger';
import { API_BASE_URL } from '../utilities/apiConfig';
import { providers } from '../utilities/providers';

gsap.registerPlugin(ScrollTrigger);
const aboutPage = ref<HTMLElement | null>(null);
let animations: gsap.Context | undefined;

onMounted(() => {
    if (!aboutPage.value) return;
    const page = aboutPage.value;
    animations = gsap.context(() => {
        gsap.from('header', { opacity: 0, y: -50, duration: 1, ease: 'power2.out' });
        page.querySelectorAll('section').forEach((card) => {
            gsap.from(card, {
                opacity: 0,
                x: -100,
                duration: 0.8,
                ease: 'power3.out',
                scrollTrigger: { trigger: card, start: 'top bottom', once: true }
            });
        });
    }, page);
});

onBeforeUnmount(() => animations?.revert());

const toastRef = ref<InstanceType<typeof Toast> | null>(null);
const isSubmitting = ref(false);
const emailError = ref('');

const dataSources = [
    {
        title: '台北捷運',
        icon: providers.MRT.icon,
        link: 'https://www.metro.taipei/cp.aspx?n=074C9E96AEC24806'
    },
    {
        title: '臺鐵',
        icon: providers.TRA.icon,
        link: 'https://lockerinfo.autosale.com.tw/'
    },
    {
        title: 'OWL Locker',
        icon: providers.OWL.icon,
        link: 'https://owlocker.com/#/querysite'
    },
    {
        title: 'Storeasy 收多易',
        icon: providers.Storeasy.icon,
        link: 'https://www.storeasy.com.tw/'
    },
    {
        title: '高雄捷運',
        icon: providers.KRTC.icon,
        note: '無即時櫃況'
    },
    {
        title: '使用者回報'
    }
];

// 回饋表單資料
const feedbackForm = reactive({
    type: '',
    name: '',
    email: '',
    content: ''
});

// Email 格式驗證
const validateEmail = (email: string): boolean => {
    if (!email) return true; // 如果沒有輸入，不驗證
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
};

// 監聽 email 變化並驗證
const handleEmailInput = () => {
    if (feedbackForm.email && !validateEmail(feedbackForm.email)) {
        emailError.value = 'Email 格式不正確';
    } else {
        emailError.value = '';
    }
};

// 送出回饋
const submitFeedback = async () => {
    try {
        // 驗證 email 格式
        if (feedbackForm.email && !validateEmail(feedbackForm.email)) {
            toastRef.value?.show('請輸入正確的 Email 格式', 'error', 3000);
            return;
        }
        
        isSubmitting.value = true;
        logger.func.start('submitFeedback', [feedbackForm]);
        
        // 呼叫後端 API
        const response = await fetch(`${API_BASE_URL}/feedback`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(feedbackForm)
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || '送出失敗');
        }
        
        const result = await response.json();
        
        logger.func.success('submitFeedback', [result]);
        
        toastRef.value?.show('感謝您的回饋！我們會盡快處理。', 'success', 5000);
        
        // 清空表單
        resetForm();
    } catch (error) {
        logger.func.error('submitFeedback', []);
        logger.error('送出回饋失敗:', error);
        toastRef.value?.show('送出失敗，請稍後再試', 'error', 5000);
    } finally {
        isSubmitting.value = false;
    }
};

// 重置表單
const resetForm = () => {
    feedbackForm.type = '';
    feedbackForm.name = '';
    feedbackForm.email = '';
    feedbackForm.content = '';
    emailError.value = '';
};
</script>
