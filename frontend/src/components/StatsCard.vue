<script setup>
import { computed } from 'vue'
import { cn } from '../lib/utils'

const props = defineProps({
  title: {
    type: String,
    required: true
  },
  value: {
    type: [Number, String],
    required: true
  },
  trend: {
    type: Number,
    default: null
  },
  icon: {
    type: Object,
    default: null
  },
  variant: {
    type: String,
    default: 'default',
    validator: (value) => ['default', 'positive', 'negative', 'neutral', 'blue'].includes(value)
  },
  subtitle: {
    type: String,
    default: ''
  }
})

const variantClasses = computed(() => {
  const variants = {
    default: 'bg-gradient-to-br from-gray-50 to-gray-100',
    positive: 'bg-gradient-to-br from-emerald-50 to-emerald-100',
    negative: 'bg-gradient-to-br from-red-50 to-red-100',
    neutral: 'bg-gradient-to-br from-slate-50 to-slate-100',
    blue: 'bg-gradient-to-br from-blue-50 to-blue-100'
  }
  return variants[props.variant] || variants.default
})

const iconBgClasses = computed(() => {
  const variants = {
    default: 'bg-gray-200 text-gray-600',
    positive: 'bg-emerald-200 text-emerald-700',
    negative: 'bg-red-200 text-red-700',
    neutral: 'bg-slate-200 text-slate-700',
    blue: 'bg-blue-200 text-blue-700'
  }
  return variants[props.variant] || variants.default
})

const valueClasses = computed(() => {
  const variants = {
    default: 'text-gray-900',
    positive: 'text-emerald-600',
    negative: 'text-red-600',
    neutral: 'text-slate-600',
    blue: 'text-blue-600'
  }
  return variants[props.variant] || variants.default
})
</script>

<template>
  <div :class="cn('rounded-xl p-6 transition-all duration-300 hover:shadow-lg', variantClasses)">
    <div class="flex items-start justify-between">
      <div class="flex-1">
        <p class="text-sm font-medium text-gray-500 mb-1">{{ title }}</p>
        <p :class="cn('text-3xl font-bold', valueClasses)">{{ value }}</p>
        <div v-if="subtitle" class="text-xs text-gray-500 mt-1">{{ subtitle }}</div>
        <div v-if="trend !== null" class="flex items-center gap-1 mt-2">
          <svg
            v-if="trend >= 0"
            class="w-4 h-4 text-emerald-500"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 10l7-7m0 0l7 7m-7-7v18" />
          </svg>
          <svg
            v-else
            class="w-4 h-4 text-red-500"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 14l-7 7m0 0l-7-7m7 7V3" />
          </svg>
          <span :class="cn('text-sm font-medium', trend >= 0 ? 'text-emerald-600' : 'text-red-600')">
            {{ trend >= 0 ? '+' : '' }}{{ trend }}%
          </span>
        </div>
      </div>
      <div v-if="icon" :class="cn('p-3 rounded-xl', iconBgClasses)">
        <component :is="icon" class="w-6 h-6" />
      </div>
    </div>
  </div>
</template>
