<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <BudgetSlider
          v-model="budget"
          :min="0"
          :max="maxBudget"
          :step="sliderStep"
          :formatter="formatUsd"
          :aria-label="t('restocking.budgetSlider')"
        />
        <div class="full-cost">{{ t('restocking.fullRestockCost', { amount: formatUsd(maxBudget) }) }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatUsd(budget) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ formatUsd(result.total_cost) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatUsd(result.remaining) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsToOrder') }}</div>
          <div class="stat-value">{{ result.items.length }}</div>
        </div>
      </div>

      <div v-if="loadError" class="error">{{ loadError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }}</h3>
          <button class="place-order-btn" :disabled="!canSubmit" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="successMessage" class="notice notice-success">{{ successMessage }}</div>
        <div v-if="submitError" class="notice notice-error">{{ submitError }}</div>

        <div v-if="result.items.length === 0" class="empty-state">
          <strong>{{ t('restocking.emptyTitle') }}</strong>
          <span>{{ t('restocking.emptyHint') }}</span>
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.forecast') }}</th>
                <th>{{ t('restocking.table.onHand') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in result.items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.forecasted_demand }}</td>
                <td>{{ item.on_hand }}</td>
                <td><strong>{{ item.quantity }}</strong></td>
                <td>{{ formatUsd(item.unit_cost, 2) }}</td>
                <td><strong>{{ formatUsd(item.line_cost, 2) }}</strong></td>
                <td>{{ t('restocking.days', { count: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'
import BudgetSlider from '../components/BudgetSlider.vue'

export default {
  name: 'Restocking',
  components: { BudgetSlider },
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const loadError = ref(null)
    const maxBudget = ref(0)
    const budget = ref(0) // always USD (API base currency); only converted for display
    const result = ref({ total_cost: 0, remaining: 0, items: [] })

    const submitting = ref(false)
    const successMessage = ref('')
    const submitError = ref('')

    // Display helper: amounts are USD, converted to the active currency for display only.
    const formatUsd = (amount, decimals = 0) =>
      formatCurrencyWithDecimals(amount || 0, currentCurrency.value, decimals)

    const formatDate = (dateString) => {
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return new Date(dateString).toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    // ~200 slider positions regardless of catalogue size.
    const sliderStep = computed(() => Math.max(1, Math.round(maxBudget.value / 200)))

    const canSubmit = computed(() => result.value.items.length > 0 && !submitting.value)

    // Each fetch gets an id; only the latest response is applied, so a slow
    // earlier response can't overwrite the result for the current budget.
    let requestId = 0
    const fetchRecommendations = async () => {
      const id = ++requestId
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        if (id !== requestId) return
        result.value = data
        loadError.value = null
      } catch (err) {
        if (id !== requestId) return
        loadError.value = t('restocking.loadFailed', { message: err.response?.data?.detail || err.message })
      }
    }

    // Debounce slider drags so we don't fire a request per pixel.
    let debounceTimer = null
    watch(budget, () => {
      // Budget changed: any previous success/error message is about a stale plan.
      successMessage.value = ''
      submitError.value = ''
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(fetchRecommendations, 250)
    })

    const placeOrder = async () => {
      if (!canSubmit.value) return
      submitting.value = true
      successMessage.value = ''
      submitError.value = ''
      try {
        const order = await api.placeRestockingOrder({
          items: result.value.items.map(i => ({ sku: i.sku, quantity: i.quantity })),
          budget: budget.value
        })
        successMessage.value = t('restocking.orderPlaced', {
          number: order.order_number,
          date: formatDate(order.expected_delivery)
        })
        // Refetch since on-hand/need may have changed after the order.
        clearTimeout(debounceTimer)
        await fetchRecommendations()
      } catch (err) {
        submitError.value = t('restocking.orderFailed', {
          message: err.response?.data?.detail || err.message
        })
      } finally {
        submitting.value = false
      }
    }

    onMounted(async () => {
      try {
        // Probe with budget 0 just to learn full_restock_cost (the slider max).
        const probe = await api.getRestockingRecommendations(0)
        maxBudget.value = probe.full_restock_cost
        // Setting budget triggers the watcher, which fetches after the debounce.
        // Fetch immediately instead so the first render has data.
        budget.value = Math.round(maxBudget.value * 0.5)
        clearTimeout(debounceTimer)
        await fetchRecommendations()
      } catch (err) {
        error.value = t('restocking.loadFailed', { message: err.response?.data?.detail || err.message })
      } finally {
        loading.value = false
      }
    })

    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t, loading, error, loadError, maxBudget, budget, result, sliderStep,
      submitting, successMessage, submitError, canSubmit,
      formatUsd, placeOrder, translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 1.5rem;
}

.full-cost {
  margin-top: 0.75rem;
  font-size: 0.875rem;
  color: var(--color-text-muted);
}

.card-header {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: center;
  gap: 1rem;
}

.place-order-btn {
  padding: 0.625rem 1.25rem;
  border: none;
  border-radius: 8px;
  background: var(--color-accent-solid-hover);
  color: var(--color-on-accent);
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-accent-solid-hover);
}

.place-order-btn:disabled {
  background: var(--color-border-strong);
  cursor: not-allowed;
}

.notice {
  margin: 0 0 1rem;
  padding: 0.75rem 1rem;
  border-radius: 8px;
  font-size: 0.875rem;
  font-weight: 500;
}

.notice-success {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.notice-error {
  background: var(--color-danger-border);
  color: var(--color-danger-text);
}

.empty-state {
  display: grid;
  gap: 0.375rem;
  justify-items: center;
  padding: 2.5rem 1rem;
  color: var(--color-text-muted);
}

.empty-state strong {
  color: var(--color-text);
}
</style>
