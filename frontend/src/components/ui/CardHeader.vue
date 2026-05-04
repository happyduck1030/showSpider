<script setup>
import { cn } from '../../lib/utils'

defineProps({
  className: {
    type: String,
    default: ''
  }
})
</script>

<template>
  <div :class="cn('flex flex-col space-y-1.5 px-6 py-4 border-b border-slate-100', className)">
    <slot />
  </div>
</template>
