<script setup>
import { cn } from '../../lib/utils'

defineProps({
  value: {
    type: Number,
    default: 0
  },
  options: {
    type: Array,
    default: () => []
  },
  className: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:value'])
</script>

<template>
  <div :class="cn('flex space-x-1 p-1 bg-gray-100 rounded-lg', className)">
    <button
      v-for="(option, index) in options"
      :key="index"
      :class="cn(
        'px-4 py-2 text-sm font-medium rounded-md transition-all duration-200',
        value === index
          ? 'bg-white text-blue-600 shadow-sm'
          : 'text-gray-600 hover:text-gray-800'
      )"
      @click="emit('update:value', index)"
    >
      {{ option }}
    </button>
  </div>
</template>
