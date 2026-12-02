<script setup>
defineProps({ label: String, value: [Number, String] })
</script>
<template>
  <div class="panel"><div class="eyebrow">{{ label }}</div><div class="mt-4 text-3xl font-semibold text-white">{{ value ?? '—' }}</div><div class="mt-2 text-xs text-slate-500">Published data</div></div>
</template>
