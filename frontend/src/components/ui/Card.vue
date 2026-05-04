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
  <div
    :class="cn(
      'rounded-xl border border-slate-200 bg-white shadow-sm transition-all duration-300 hover:shadow-md',
      className
    )"
  >
    <slot />
  </div>
</template>
