<script setup>
const enlaces = [['/', 'Overview'], ['/import', 'Import Replays'], ['/processing', 'Processing'], ['/analytics', 'Analytics'], ['/status', 'System Status']]
</script>
<template>
  <div class="min-h-screen md:flex">
    <aside class="border-b border-slate-700/60 bg-[#151920] px-5 py-7 md:min-h-screen md:w-60 md:border-b-0 md:border-r">
      <div class="mb-10 flex items-center gap-3"><div class="grid h-10 w-10 place-items-center rounded-lg border border-gold text-xl font-black text-gold">6</div><div><div class="text-sm font-bold tracking-wider">SIX TACTICAL</div><div class="text-[10px] tracking-[.25em] text-slate-400">INTELLIGENCE</div></div></div>
      <div class="eyebrow mb-3 px-4">Workspace</div><nav class="flex flex-wrap gap-1 md:block"><RouterLink v-for="[url,label] in enlaces" :key="url" :to="url" class="navlink">{{ label }}</RouterLink></nav>
      <div class="mt-12 px-4 text-xs leading-5 text-slate-500">LOCAL EDITION<br>Competitive replay intelligence</div>
    </aside>
    <main class="min-w-0 flex-1 px-5 py-8 md:px-10"><RouterView /></main>
  </div>
</template>
