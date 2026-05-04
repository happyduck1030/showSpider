<script setup>
import { cn } from '../../lib/utils'

defineProps({
  variant: {
    type: String,
    default: 'default',
    validator: (value) => ['default', 'primary', 'secondary', 'danger', 'ghost'].includes(value)
  },
  size: {
    type: String,
    default: 'default',
    validator: (value) => ['sm', 'default', 'lg'].includes(value)
  },
  className: {
    type: String,
    default: ''
  },
  disabled: {
    type: Boolean,
    default: false
  }
})
</script>

<template>
  <button
    :disabled="disabled"
    :class="cn(
      'inline-flex items-center justify-center font-medium transition-all duration-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-offset-2',
      size === 'sm' && 'px-3 py-1.5 text-sm',
      size === 'default' && 'px-4 py-2 text-sm',
      size === 'lg' && 'px-6 py-3 text-base',
      variant === 'default' && 'bg-gray-800 text-white hover:bg-gray-700 focus:ring-gray-800',
      variant === 'primary' && 'bg-blue-500 text-white hover:bg-blue-600 focus:ring-blue-500',
      variant === 'secondary' && 'bg-gray-100 text-gray-700 hover:bg-gray-200 focus:ring-gray-400',
      variant === 'danger' && 'bg-red-500 text-white hover:bg-red-600 focus:ring-red-500',
      variant === 'ghost' && 'text-gray-600 hover:bg-gray-100 focus:ring-gray-400',
      disabled && 'opacity-50 cursor-not-allowed',
      className
    )"
  >
    <slot />
  </button>
</template>
