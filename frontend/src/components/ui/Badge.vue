<script setup>
import { cn } from '../../lib/utils'

defineProps({
  variant: {
    type: String,
    default: 'default',
    validator: (value) => ['default', 'positive', 'negative', 'neutral', 'warning'].includes(value)
  },
  size: {
    type: String,
    default: 'default',
    validator: (value) => ['default', 'sm', 'lg'].includes(value)
  },
  className: {
    type: String,
    default: ''
  }
})
</script>

<template>
  <span
    :class="cn(
      'inline-flex items-center rounded-full font-medium transition-colors',
      size === 'sm' && 'px-2 py-0.5 text-xs',
      size === 'default' && 'px-3 py-1 text-sm',
      size === 'lg' && 'px-4 py-1.5 text-base',
      variant === 'default' && 'bg-gray-100 text-gray-700',
      variant === 'positive' && 'bg-emerald-100 text-emerald-700',
      variant === 'negative' && 'bg-red-100 text-red-700',
      variant === 'neutral' && 'bg-slate-100 text-slate-700',
      variant === 'warning' && 'bg-amber-100 text-amber-700',
      className
    )"
  >
    <slot />
  </span>
</template>
