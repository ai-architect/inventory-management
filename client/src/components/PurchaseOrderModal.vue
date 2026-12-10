<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div
          class="modal-container"
          role="dialog"
          aria-modal="true"
          aria-labelledby="po-modal-title"
          @click.stop
        >
          <div class="modal-header">
            <h3 id="po-modal-title" class="modal-title">
              {{ mode === 'create' ? t('purchaseOrder.createTitle') : t('purchaseOrder.viewTitle') }}
            </h3>
            <button class="close-button" type="button" :aria-label="t('purchaseOrder.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <!-- Create mode -->
          <form v-if="mode === 'create'" class="modal-form" novalidate @submit.prevent="submit">
            <div class="modal-body">
              <div class="info-grid">
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.orderId') }}</div>
                  <div class="info-value mono">{{ backlogItem.order_id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.sku') }}</div>
                  <div class="info-value mono">{{ backlogItem.item_sku }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.itemName') }}</div>
                  <div class="info-value">{{ translateProductName(backlogItem.item_name) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t('purchaseOrder.shortage') }}</div>
                  <div class="info-value danger">{{ t('purchaseOrder.units', { count: shortage }) }}</div>
                </div>
              </div>

              <div class="form-grid">
                <label class="field field-wide">
                  <span class="field-label">{{ t('purchaseOrder.supplierName') }}</span>
                  <input v-model="form.supplier_name" type="text" class="input" required maxlength="120" />
                </label>
                <label class="field">
                  <span class="field-label">{{ t('purchaseOrder.quantity') }}</span>
                  <input v-model.number="form.quantity" type="number" class="input" min="1" step="1" required />
                </label>
                <label class="field">
                  <span class="field-label">{{ t('purchaseOrder.unitCostUsd') }}</span>
                  <input v-model.number="form.unit_cost" type="number" class="input" min="0.01" step="0.01" required />
                </label>
                <label class="field field-wide">
                  <span class="field-label">{{ t('purchaseOrder.expectedDelivery') }}</span>
                  <input v-model="form.expected_delivery_date" type="date" class="input" :min="minDate" required />
                </label>
                <label class="field field-wide">
                  <span class="field-label">{{ t('purchaseOrder.notes') }}</span>
                  <textarea v-model="form.notes" class="input" rows="3" maxlength="500"></textarea>
                </label>
              </div>

              <div class="total-row">
                <span>{{ t('purchaseOrder.total') }}</span>
                <strong>{{ liveTotalLabel }}</strong>
              </div>

              <div v-if="submitError" class="error" role="alert">{{ submitError }}</div>
            </div>

            <div class="modal-footer">
              <button type="button" class="btn-secondary" @click="close">{{ t('purchaseOrder.cancel') }}</button>
              <button type="submit" class="btn-primary" :disabled="!isValid || submitting">
                {{ submitting ? t('purchaseOrder.submitting') : t('purchaseOrder.submit') }}
              </button>
            </div>
          </form>

          <!-- View mode -->
          <template v-else>
            <div class="modal-body">
              <div v-if="loadingPO" class="loading">{{ t('common.loading') }}</div>
              <div v-else-if="loadError" class="error" role="alert">{{ loadError }}</div>
              <template v-else-if="po">
                <div class="info-grid">
                  <div class="info-item">
                    <div class="info-label">{{ t('purchaseOrder.poId') }}</div>
                    <div class="info-value mono">{{ po.id }}</div>
                  </div>
                  <div class="info-item">
                    <div class="info-label">{{ t('purchaseOrder.status') }}</div>
                    <div class="info-value">
                      <span class="badge warning">{{ t('purchaseOrder.statusPending') }}</span>
                    </div>
                  </div>
                  <div class="info-item">
                    <div class="info-label">{{ t('purchaseOrder.supplier') }}</div>
                    <div class="info-value">{{ po.supplier_name || t('purchaseOrder.multipleSuppliers') }}</div>
                  </div>
                  <div class="info-item">
                    <div class="info-label">{{ t('purchaseOrder.created') }}</div>
                    <div class="info-value">{{ formatDate(po.created_date) }}</div>
                  </div>
                  <div class="info-item">
                    <div class="info-label">{{ t('purchaseOrder.expectedDelivery') }}</div>
                    <div class="info-value">{{ formatDate(po.expected_delivery_date) }}</div>
                  </div>
                  <div class="info-item">
                    <div class="info-label">{{ t('purchaseOrder.leadTime') }}</div>
                    <div class="info-value">{{ t(po.lead_time_days === 1 ? 'purchaseOrder.leadTimeDayOne' : 'purchaseOrder.leadTimeDays', { days: po.lead_time_days }) }}</div>
                  </div>
                </div>

                <h4 class="section-title">{{ t('purchaseOrder.lineItems') }}</h4>
                <div class="table-container">
                  <table>
                    <thead>
                      <tr>
                        <th>{{ t('purchaseOrder.sku') }}</th>
                        <th>{{ t('purchaseOrder.itemName') }}</th>
                        <th class="num">{{ t('purchaseOrder.quantity') }}</th>
                        <th class="num">{{ t('purchaseOrder.unitCost') }}</th>
                        <th class="num">{{ t('purchaseOrder.lineTotal') }}</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr v-for="line in po.items" :key="line.item_sku">
                        <td class="mono">{{ line.item_sku }}</td>
                        <td>{{ translateProductName(line.item_name) }}</td>
                        <td class="num">{{ line.quantity }}</td>
                        <td class="num">{{ money(line.unit_cost) }}</td>
                        <td class="num">{{ money(line.line_total) }}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>

                <div class="total-row">
                  <span>{{ t('purchaseOrder.total') }}</span>
                  <strong>{{ money(po.total_cost) }}</strong>
                </div>

                <div class="info-item notes">
                  <div class="info-label">{{ t('purchaseOrder.notesTitle') }}</div>
                  <div class="info-value">{{ po.notes || t('purchaseOrder.noNotes') }}</div>
                </div>
              </template>
            </div>

            <div class="modal-footer">
              <button type="button" class="btn-secondary" @click="close">{{ t('purchaseOrder.close') }}</button>
            </div>
          </template>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

// YYYY-MM-DD for a local Date (toISOString would shift the day in non-UTC timezones)
const toInputDate = (date) => {
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export default {
  name: 'PurchaseOrderModal',
  props: {
    isOpen: { type: Boolean, default: false },
    backlogItem: { type: Object, default: null },
    mode: { type: String, default: 'create' }
  },
  emits: ['close', 'po-created', 'po-exists'],
  setup(props, { emit }) {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    const form = reactive({
      supplier_name: '',
      quantity: 1,
      unit_cost: null,
      expected_delivery_date: '',
      notes: ''
    })
    const submitting = ref(false)
    const submitError = ref(null)

    const po = ref(null)
    const loadingPO = ref(false)
    const loadError = ref(null)
    // Guards against a slow response for a previously opened item overwriting the current one
    let loadCounter = 0

    const shortage = computed(() => {
      if (!props.backlogItem) return 0
      return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 1)
    })

    // Delivery must be strictly after today (server rule), so the earliest choice is tomorrow
    const minDate = computed(() => {
      const d = new Date()
      d.setDate(d.getDate() + 1)
      return toInputDate(d)
    })

    const liveTotal = computed(() => {
      const q = Number(form.quantity)
      const c = Number(form.unit_cost)
      return Number.isFinite(q) && Number.isFinite(c) ? q * c : 0
    })

    const isValid = computed(() => {
      const q = Number(form.quantity)
      const c = Number(form.unit_cost)
      return (
        form.supplier_name.trim().length > 0 &&
        Number.isInteger(q) && q >= 1 &&
        Number.isFinite(c) && c > 0 &&
        form.expected_delivery_date !== '' &&
        // ISO date strings compare correctly as text
        form.expected_delivery_date >= minDate.value
      )
    })

    // Unit cost is entered in USD; in Japanese mode show yen plus the USD amount so the
    // total next to the input stays unambiguous
    const liveTotalLabel = computed(() => {
      if (currentCurrency.value === 'USD') return money(liveTotal.value)
      return `${money(liveTotal.value)} (USD ${formatCurrencyWithDecimals(liveTotal.value, 'USD', 2).replace('$', '')})`
    })

    const money = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

    const formatDate = (value) => {
      if (!value) return 'N/A'
      // Date-only strings are parsed as UTC by Date; add a time part to keep the calendar day
      const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(value) ? `${value}T00:00:00` : value)
      if (isNaN(date.getTime())) return 'N/A'
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric', month: 'short', day: 'numeric'
      })
    }

    // FastAPI returns detail as a string (400/404/409) or a list of {msg} objects (422)
    const errorMessage = (err, fallback) => {
      const detail = err?.response?.data?.detail
      if (typeof detail === 'string') return detail
      if (Array.isArray(detail)) return detail.map(d => d.msg || String(d)).join('; ')
      return fallback
    }

    const resetForm = () => {
      form.supplier_name = ''
      form.quantity = shortage.value
      form.unit_cost = null
      form.expected_delivery_date = ''
      form.notes = ''
      submitError.value = null
      submitting.value = false
    }

    const loadPO = async () => {
      const current = ++loadCounter
      po.value = null
      loadError.value = null
      loadingPO.value = true
      try {
        const result = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
        if (current === loadCounter) po.value = result
      } catch (err) {
        if (current === loadCounter) loadError.value = errorMessage(err, t('purchaseOrder.loadFailed'))
      } finally {
        if (current === loadCounter) loadingPO.value = false
      }
    }

    // Reset / fetch every time the modal opens (or is reopened for another item)
    watch(
      () => [props.isOpen, props.backlogItem?.id, props.mode],
      () => {
        if (!props.isOpen || !props.backlogItem) return
        if (props.mode === 'create') resetForm()
        else loadPO()
      },
      { immediate: true }
    )

    const submit = async () => {
      if (!isValid.value || submitting.value) return
      submitting.value = true
      submitError.value = null
      try {
        const payload = {
          backlog_item_id: props.backlogItem.id,
          supplier_name: form.supplier_name.trim(),
          quantity: Number(form.quantity),
          unit_cost: Number(form.unit_cost),
          expected_delivery_date: form.expected_delivery_date
        }
        const notes = form.notes.trim()
        if (notes) payload.notes = notes
        const created = await api.createPurchaseOrder(payload)
        emit('po-created', created)
      } catch (err) {
        submitError.value = errorMessage(err, t('purchaseOrder.createFailed'))
        // 409: the item already has a PO, so let the parent flip its button to "View PO"
        if (err?.response?.status === 409) emit('po-exists', props.backlogItem.id)
      } finally {
        submitting.value = false
      }
    }

    const close = () => emit('close')

    const onKeydown = (event) => {
      if (event.key === 'Escape' && props.isOpen) close()
    }
    onMounted(() => document.addEventListener('keydown', onKeydown))
    onUnmounted(() => document.removeEventListener('keydown', onKeydown))

    return {
      t, translateProductName, form, submitting, submitError, po, loadingPO, loadError,
      shortage, minDate, liveTotal, liveTotalLabel, isValid, money, formatDate, submit, close
    }
  }
}
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--space-4);
}

.modal-container {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.15);
  max-width: 700px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-form {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: var(--space-2);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--color-hover);
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-6) var(--space-8);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: var(--space-5);
  margin-bottom: var(--space-6);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.info-label,
.field-label {
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.info-value {
  font-size: var(--text-base);
  color: var(--color-text);
  font-weight: 500;
}

.info-value.danger {
  color: var(--color-danger);
  font-weight: 700;
}

.mono {
  font-family: 'Monaco', 'Courier New', monospace;
}

.info-value.mono {
  color: var(--color-primary);
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}

.field {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.field-wide {
  grid-column: 1 / -1;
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

textarea.input {
  resize: vertical;
}

.total-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: var(--space-5);
  padding: var(--space-4);
  background: var(--color-bg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
}

.total-row strong {
  font-size: var(--text-md);
  color: var(--color-text);
}

.section-title {
  font-size: var(--text-base);
  font-weight: 600;
  color: var(--color-text);
  margin-bottom: var(--space-2);
}

.num {
  text-align: right;
}

.notes {
  margin-top: var(--space-5);
}

.modal-footer {
  padding: var(--space-6);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

.btn-secondary,
.btn-primary {
  padding: var(--space-3) var(--space-5);
  border-radius: var(--radius-md);
  font-weight: 500;
  font-size: var(--text-base);
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: var(--color-hover);
  border: 1px solid var(--color-border);
  color: var(--color-text-body);
}

.btn-secondary:hover {
  background: var(--color-border);
}

.btn-primary {
  background: var(--color-primary);
  border: 1px solid var(--color-primary);
  color: var(--color-surface);
}

.btn-primary:hover:not(:disabled) {
  filter: brightness(0.9);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}

@media (max-width: 520px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
}
</style>
