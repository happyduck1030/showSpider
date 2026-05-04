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
      'flex items-center justify-center gap-2 px-3 py-1.5 rounded-md border border-gray-200 bg-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
      className
    )"
  >
    <slot />
  </div>
</template>
