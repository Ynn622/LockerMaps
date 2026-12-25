<template>
    <svg class="inline-block size-4 mr-0.5 align-[-0.15em] text-blue-600 dark:text-blue-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"
         stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path v-if="name === 'share'" d="M8 9H5v12h14V9h-3M12 15V2m-4 4 4-4 4 4" />
        <path v-else-if="name === 'menu'" stroke-width="3.5" d="M12 5h0M12 12h0M12 19h0" />
        <path v-else-if="name === 'down'" d="m5 9 7 7 7-7" />
        <g v-else>
            <rect x="3" y="3" width="18" height="18" rx="4" />
            <path d="M7.5 12h9M12 7.5v9" />
        </g>
    </svg>
</template>

<script setup lang="ts">
defineProps<{ name: 'share' | 'menu' | 'down' | 'add' }>();
</script>
