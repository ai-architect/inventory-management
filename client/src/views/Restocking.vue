<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="initializing" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="initError" class="error">{{ initError }}</div>
    <div v-else>
      <!-- Budget control -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}: {{ budgetWithUsd }}</h3>
        </div>
        <div class="budget-controls">
          <input
            id="budget-range"
            v-model.number="budget"
            type="range"
            class="budget-range"
            min="0"
            :max="sliderMax"
            step="100"
            :disabled="placing"
            :aria-label="t('restocking.budgetSlider')"
            :aria-valuetext="budgetWithUsd"
          />
          <!-- The input is always in USD (the server currency), whatever the display locale -->
          <input
            v-model.number="budget"
            type="number"
            class="input budget-number"
            min="0"
            :max="sliderMax"
            step="100"
            :disabled="placing"
            :aria-label="t('restocking.budgetInput')"
            @change="normalizeBudget"
          />
          <span class="usd-suffix" aria-hidden="true">USD</span>
        </div>
        <p class="hint">
          {{ t('restocking.budgetHint', { amount: formatCurrency(fullNeedCost, currentCurrency) }) }}
        </p>
        <p class="hint">{{ t('restocking.recalcNote') }}</p>
      </div>

      <!-- Confirmation of the last placed order -->
      <div v-if="confirmation" class="card confirmation" role="status">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.confirmation.title') }}</h3>
        </div>
        <div class="confirmation-grid">
          <div>
            <div class="stat-label">{{ t('restocking.confirmation.poId') }}</div>
            <div class="confirmation-value">{{ confirmation.id }}</div>
          </div>
          <div>
            <div class="stat-label">{{ t('restocking.confirmation.total') }}</div>
            <div class="confirmation-value">{{ formatCurrencyWithDecimals(confirmation.total_cost, currentCurrency, 2) }}</div>
          </div>
          <div>
            <div class="stat-label">{{ t('restocking.confirmation.leadTime') }}</div>
            <div class="confirmation-value">{{ daysLabel(confirmation.lead_time_days) }}</div>
          </div>
          <div>
            <div class="stat-label">{{ t('restocking.confirmation.expectedDelivery') }}</div>
            <div class="confirmation-value">{{ formatDate(confirmation.expected_delivery_date) }}</div>
          </div>
        </div>
        <router-link to="/orders" class="confirmation-link">{{ t('restocking.confirmation.viewOrders') }}</router-link>
      </div>

      <!-- Summary -->
      <div class="stats-grid">
        <div :class="['stat-card', { danger: overBudget }]">
          <div class="stat-label">{{ t('restocking.orderTotal') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(orderTotal, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(budgetNum, currentCurrency) }}</div>
        </div>
        <div :class="['stat-card', { danger: overBudget }]">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(budgetNum - orderTotal, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
          <div class="stat-value">{{ selectedRows.length ? daysLabel(longestLeadTime) : '-' }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
        </div>

        <div v-if="loadError" class="error">{{ loadError }}</div>

        <div v-if="items.length === 0 && !loadError" class="empty-state">
          {{ t('restocking.empty') }}
        </div>

        <div v-else-if="items.length > 0" :class="['table-container', { refreshing: recalculating }]">
          <table class="restock-table">
            <thead>
              <tr>
                <th class="col-check"><span class="sr-only">{{ t('restocking.table.select') }}</span></th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.gap') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.item_sku" :class="{ deselected: !selected[item.item_sku] }">
                <td class="col-check">
                  <input
                    v-model="selected[item.item_sku]"
                    type="checkbox"
                    :aria-label="`${t('restocking.table.select')}: ${item.item_sku}`"
                  />
                </td>
                <td class="mono">{{ item.item_sku }}</td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td>
                  <span :class="['badge', trendClass(item.trend)]">{{ trendLabel(item.trend) }}</span>
                </td>
                <td class="num">{{ item.forecasted_demand - item.current_demand }}</td>
                <td class="num">
                  <input
                    v-model.number="quantities[item.item_sku]"
                    type="number"
                    class="input qty-input"
                    min="1"
                    step="1"
                    :aria-label="`${t('restocking.table.quantity')}: ${item.item_sku}`"
                  />
                </td>
                <td class="num">{{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</td>
                <td class="num">{{ daysLabel(item.lead_time_days) }}</td>
                <td class="num">
                  <strong>{{ formatCurrencyWithDecimals(lineTotal(item), currentCurrency, 2) }}</strong>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="order-actions">
          <div v-if="overBudget" class="error inline-error" role="alert">{{ t('restocking.overBudget') }}</div>
          <div v-if="orderError" class="error inline-error" role="alert">{{ orderError }}</div>
          <button type="button" class="btn-primary" :disabled="!canPlaceOrder" @click="placeOrder">
            {{ placing ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const DEBOUNCE_MS = 250

export default {
  name: 'Restocking',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const initializing = ref(true)
    const initError = ref(null)
    const fullNeedCost = ref(0)
    // Raw model of the budget field: v-model.number leaves '' when the field is cleared,
    // so everything else uses the sanitised budgetNum below
    const budget = ref(0)

    const items = ref([])
    const loadError = ref(null)
    // Editable copies keyed by SKU; replaced wholesale whenever fresh recommendations arrive
    const quantities = reactive({})
    const selected = reactive({})
    // True from a budget change until its recommendations are applied
    const recalculating = ref(false)

    const placing = ref(false)
    const orderError = ref(null)
    const confirmation = ref(null)

    // Slider max: full need rounded UP to the next $1,000 (at least $1,000 so the slider is usable)
    const sliderMax = computed(() => Math.max(1000, Math.ceil(fullNeedCost.value / 1000) * 1000))

    // Clamp to [0, sliderMax]; empty / non-numeric / negative input counts as 0
    const budgetNum = computed(() => {
      const value = budget.value === '' ? 0 : Number(budget.value)
      if (!Number.isFinite(value) || value < 0) return 0
      return Math.min(value, sliderMax.value)
    })

    // Budget is entered in USD; in Japanese mode show the yen conversion plus the USD amount
    const budgetWithUsd = computed(() => {
      const shown = formatCurrency(budgetNum.value, currentCurrency.value)
      if (currentCurrency.value === 'USD') return shown
      return `${shown} (USD ${formatCurrency(budgetNum.value, 'USD').replace('$', '')})`
    })

    // The translations have no plural support, so pick the singular key for exactly 1 day
    const daysLabel = (days) => t(days === 1 ? 'restocking.dayOne' : 'restocking.days', { days })

    let timer = null
    // Monotonic counter: only the response of the latest request may be applied
    let requestCounter = 0

    const applyRecommendations = (data) => {
      items.value = data.items
      for (const key of Object.keys(quantities)) delete quantities[key]
      for (const key of Object.keys(selected)) delete selected[key]
      for (const item of data.items) {
        quantities[item.item_sku] = item.recommended_quantity
        selected[item.item_sku] = true
      }
    }

    // Returns the data when it was the latest request, otherwise null (stale)
    const fetchRecommendations = async () => {
      const current = ++requestCounter
      const requestedBudget = budgetNum.value
      try {
        const data = await api.getRestockRecommendations(requestedBudget)
        if (current !== requestCounter) return null
        loadError.value = null
        applyRecommendations(data)
        return data
      } catch (err) {
        if (current !== requestCounter) return null
        loadError.value = t('restocking.loadError')
        console.error('Failed to load recommendations:', err)
        return null
      } finally {
        if (current === requestCounter) recalculating.value = false
      }
    }

    // Write the sanitised value back into the field on blur/enter. budgetNum is unchanged by
    // this (it already applied the same clamp), so it never triggers a second fetch.
    const normalizeBudget = () => {
      budget.value = budgetNum.value
    }

    // Watch the sanitised value: clearing the field or typing out of range doesn't refetch
    // with an invalid budget, and each real change yields exactly one debounced request
    watch(budgetNum, () => {
      if (initializing.value) return
      recalculating.value = true
      clearTimeout(timer)
      timer = setTimeout(() => {
        fetchRecommendations()
      }, DEBOUNCE_MS)
    })

    const init = async () => {
      try {
        // Budget 0 yields no items but reports full_need_cost, which sizes the slider
        const probe = await api.getRestockRecommendations(0)
        fullNeedCost.value = probe.full_need_cost
        // Start around half the full need (rounded to $100) so the first view shows a partial fill
        budget.value = Math.round(probe.full_need_cost / 2 / 100) * 100
        await fetchRecommendations()
      } catch (err) {
        initError.value = t('restocking.loadError')
        console.error('Failed to initialise restocking:', err)
      } finally {
        initializing.value = false
      }
    }

    const lineTotal = (item) => {
      const q = Number(quantities[item.item_sku])
      return Number.isFinite(q) ? q * item.unit_cost : 0
    }

    const selectedRows = computed(() => items.value.filter(i => selected[i.item_sku]))
    const orderTotal = computed(() => selectedRows.value.reduce((sum, i) => sum + lineTotal(i), 0))
    // The order arrives after its slowest line, so the longest lead time governs delivery
    const longestLeadTime = computed(() => Math.max(0, ...selectedRows.value.map(i => i.lead_time_days)))
    // Cent-level tolerance against floating point noise in sums
    const overBudget = computed(() => orderTotal.value > budgetNum.value + 0.005)
    const quantitiesValid = computed(() => selectedRows.value.every(i => {
      const q = Number(quantities[i.item_sku])
      return Number.isInteger(q) && q >= 1
    }))
    const canPlaceOrder = computed(() =>
      selectedRows.value.length > 0 &&
      quantitiesValid.value &&
      !overBudget.value &&
      !placing.value &&
      // Rows from a failed refresh are stale for the current budget
      !loadError.value &&
      !recalculating.value
    )

    // FastAPI returns detail as a string or (422) a list of {msg} objects
    const errorMessage = (err) => {
      const detail = err?.response?.data?.detail
      if (typeof detail === 'string') return detail
      if (Array.isArray(detail)) return detail.map(d => d.msg || String(d)).join('; ')
      return t('restocking.orderFailed')
    }

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      placing.value = true
      orderError.value = null
      try {
        const po = await api.placeRestockOrder({
          budget: budgetNum.value,
          items: selectedRows.value.map(i => ({
            item_sku: i.item_sku,
            quantity: Number(quantities[i.item_sku])
          }))
        })
        confirmation.value = po
        await fetchRecommendations()
      } catch (err) {
        orderError.value = errorMessage(err)
      } finally {
        placing.value = false
      }
    }

    const trendClass = (trend) => ({ increasing: 'success', stable: 'info', decreasing: 'neutral' }[trend] || 'neutral')
    const trendLabel = (trend) => t(`trends.${trend}`)

    const formatDate = (value) => {
      if (!value) return 'N/A'
      // Date-only strings parse as UTC; add a time part to keep the calendar day in local time
      const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T00:00:00` : value)
      if (isNaN(date.getTime())) return 'N/A'
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
      })
    }

    onMounted(init)
    onUnmounted(() => clearTimeout(timer))

    return {
      t, currentCurrency, translateProductName, formatCurrency, formatCurrencyWithDecimals,
      initializing, initError, fullNeedCost, budget, budgetNum, budgetWithUsd, daysLabel, sliderMax, normalizeBudget,
      items, loadError, quantities, selected, recalculating,
      placing, orderError, confirmation,
      selectedRows, orderTotal, longestLeadTime, overBudget, canPlaceOrder,
      lineTotal, placeOrder, trendClass, trendLabel, formatDate
    }
  }
}
</script>

<style scoped>
.budget-controls {
  display: flex;
  align-items: center;
  gap: var(--space-6);
}

.budget-range {
  flex: 1;
  min-width: 0;
  accent-color: var(--color-primary);
}

.budget-number {
  width: 120px;
}

.usd-suffix {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-muted);
}

.hint {
  margin-top: var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

.input {
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
}

.input:focus {
  outline: none;
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px var(--color-primary-soft);
}

.qty-input {
  width: 80px;
  text-align: right;
}

.num {
  text-align: right;
}

.mono {
  font-family: 'Monaco', 'Courier New', monospace;
}

.col-check {
  width: 40px;
}

.deselected td {
  color: var(--color-text-subtle);
}

/* Dim the table while a debounced recalculation is pending */
.refreshing {
  opacity: 0.6;
  transition: opacity 0.15s ease;
}

/* Neutral (gray) trend badge for "decreasing" */
.badge.neutral {
  background: var(--color-hover);
  color: var(--color-text-muted);
}

.empty-state {
  padding: var(--space-8);
  text-align: center;
  color: var(--color-text-muted);
}

.order-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: var(--space-3);
  margin-top: var(--space-4);
}

.inline-error {
  margin: 0;
  align-self: stretch;
}

.btn-primary {
  padding: var(--space-3) var(--space-6);
  background: var(--color-primary);
  border: 1px solid var(--color-primary);
  border-radius: var(--radius-md);
  color: var(--color-surface);
  font-size: var(--text-base);
  font-weight: 600;
  font-family: inherit;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-primary:hover:not(:disabled) {
  filter: brightness(0.9);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.confirmation {
  border-color: var(--color-success);
  background: var(--color-success-soft);
}

.confirmation-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-4);
}

.confirmation-value {
  font-size: var(--text-md);
  font-weight: 700;
  color: var(--color-text);
}

.confirmation-link {
  color: var(--color-primary);
  font-weight: 600;
  text-decoration: none;
}

.confirmation-link:hover {
  text-decoration: underline;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}

@media (max-width: 640px) {
  .budget-controls {
    flex-direction: column;
    align-items: stretch;
  }

  .budget-number {
    width: 100%;
  }
}
</style>
