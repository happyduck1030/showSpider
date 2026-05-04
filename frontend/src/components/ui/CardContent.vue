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
  <div :class="cn('px-6 py-4', className)">
    <slot />
  </div>
</template>
