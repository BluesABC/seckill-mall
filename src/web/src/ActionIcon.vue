<script setup lang="ts">
/** 购物操作的辅助图标；含义由相邻文字提供，屏幕阅读器跳过装饰图形。 */
defineProps<{name:'bag'|'arrow'|'trash'|'refresh'|'check'|'pin'|'close'}>();
const paths={bag:'M6 7h12l1 13H5L6 7Zm3 0V5a3 3 0 0 1 6 0v2',arrow:'M5 12h14m-6-6 6 6-6 6',trash:'M4 6h16M9 6V3h6v3M7 6l1 15h8l1-15M10 10v7m4-7v7',refresh:'M20 7v5h-5M4 17v-5h5M6 7a7 7 0 0 1 12-1l2 6M4 12l2 6a7 7 0 0 0 12-1',check:'m5 12 4 4L19 6',pin:'M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 0 1 14 0Zm-5 0a2 2 0 1 1-4 0 2 2 0 0 1 4 0',close:'m6 6 12 12M6 18 18 6'};
</script>
<template><svg class="action-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path :d="paths[name]" /></svg></template>
