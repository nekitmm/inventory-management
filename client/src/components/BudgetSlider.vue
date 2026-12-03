<template>
  <div class="budget-slider">
    <div class="slider-readout">{{ formatter(modelValue) }}</div>
    <input
      type="range"
      class="slider-input"
      :min="min"
      :max="max"
      :step="step"
      :value="modelValue"
      :style="{ '--fill': fillPercent + '%' }"
      :aria-label="ariaLabel"
      @input="$emit('update:modelValue', Number($event.target.value))"
    />
    <div class="slider-bounds">
      <span>{{ formatter(min) }}</span>
      <span>{{ formatter(max) }}</span>
    </div>
  </div>
</template>

<script>
import { computed } from 'vue'

export default {
  name: 'BudgetSlider',
  props: {
    modelValue: { type: Number, required: true },
    min: { type: Number, default: 0 },
    max: { type: Number, default: 100 },
    step: { type: Number, default: 1 },
    formatter: { type: Function, default: (v) => String(v) },
    ariaLabel: { type: String, default: '' }
  },
  emits: ['update:modelValue'],
  setup(props) {
    // Percentage of the track to paint blue; guard against max === min (divide by zero).
    const fillPercent = computed(() => {
      const range = props.max - props.min
      if (range <= 0) return 0
      return Math.min(100, Math.max(0, ((props.modelValue - props.min) / range) * 100))
    })
    return { fillPercent }
  }
}
</script>

<style scoped>
.budget-slider {
  display: grid;
  gap: 0.5rem;
}

.slider-readout {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.slider-bounds {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.slider-input {
  -webkit-appearance: none;
  appearance: none;
  width: 100%;
  height: 8px;
  border-radius: 4px;
  outline: none;
  cursor: pointer;
  /* Two-tone track: blue up to --fill, slate after it */
  background: linear-gradient(to right, var(--color-chart-blue) 0%, var(--color-chart-blue) var(--fill), var(--color-border) var(--fill), var(--color-border) 100%);
}

.slider-input::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--color-surface);
  border: 3px solid var(--color-accent);
  box-shadow: var(--shadow-sm);
  transition: transform 0.15s;
}

.slider-input::-moz-range-thumb {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--color-surface);
  border: 3px solid var(--color-accent);
  box-shadow: var(--shadow-sm);
}

.slider-input:hover::-webkit-slider-thumb {
  transform: scale(1.1);
}

.slider-input:focus-visible {
  box-shadow: 0 0 0 3px var(--color-info-soft);
}
</style>
