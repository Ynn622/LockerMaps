<template>
    <section class="rounded-2xl border border-slate-200 bg-white p-5 md:p-8 dark:border-slate-700 dark:bg-gray-800">
        <div class="mb-5 border-b border-slate-200 pb-4 dark:border-slate-700">
            <h2 class="flex items-center gap-2.5 text-xl md:text-2xl font-bold tracking-wide text-[#172B46] dark:text-gray-100">
                <i :class="iconClass" aria-hidden="true" class="text-lg text-[#1677D5] dark:text-blue-400"></i>
                {{ title }}
            </h2>
            <p class="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-300">{{ description }}</p>
        </div>
        <slot />
    </section>
</template>

<script setup lang="ts">
defineProps<{
    title: string;
    iconClass: string;
    description: string;
}>();
</script>
