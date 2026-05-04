<template>
  <audio ref="audioRef" preload="auto">
    <source src="data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdH2Onp6dn5yXkYuDc2RjbHuHj5qen52YlZGMh3tsaGdyfYqXm56alZOOiH5zaGVrfYmXm56blpSQjIZ9cGtpb3+JlpeXlpSSj4yGfnFsbHGDiJeXl5WTj4yGfnJub3OChpaWlZSPjoZ/cW1wd4KHlpaVk4+Nh39ybW5zg4aWlpaUkY6GgHFtcnN+g4aWlpaUkI2FgHFtcXN+g4aWlpeUkI2FgHFtcXN+g4aWlpeUkI2FgHFtcXN+g4aWlpeUkI2FgHFtcXN+g4aWlpeUkI2FgHFtcXN+g4aWlpeUkI2F" type="audio/wav" />
  </audio>
</template>

<script setup>
import { ref } from 'vue'

const audioRef = ref(null)

const play = () => {
  if (audioRef.value) {
    audioRef.value.play().catch(() => {})
  }
}

defineExpose({ play })
</script>
