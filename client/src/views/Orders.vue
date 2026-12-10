<template>
  <div class="orders">
    <div class="page-header">
      <h2>{{ t('orders.title') }}</h2>
      <p>{{ t('orders.description') }}</p>
    </div>

    <!-- Submitted supplier orders: independent of the customer-order loading/error state and filters -->
    <div class="card">
      <div class="card-header po-card-header">
        <div>
          <h3 class="card-title">{{ t('orders.submittedOrders.title') }} ({{ purchaseOrders.length }})</h3>
          <p class="card-subtitle">{{ t('orders.submittedOrders.subtitle') }}</p>
        </div>
      </div>
      <div v-if="poLoading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="poError" class="error">{{ poError }}</div>
      <div v-else-if="purchaseOrders.length === 0" class="empty-state">{{ t('orders.submittedOrders.empty') }}</div>
      <div v-else class="table-container">
        <table class="po-table">
          <thead>
            <tr>
              <th>{{ t('orders.submittedOrders.poId') }}</th>
              <th>{{ t('orders.submittedOrders.source') }}</th>
              <th>{{ t('orders.submittedOrders.items') }}</th>
              <th>{{ t('orders.submittedOrders.supplier') }}</th>
              <th>{{ t('orders.submittedOrders.totalCost') }}</th>
              <th>{{ t('orders.submittedOrders.created') }}</th>
              <th>{{ t('orders.submittedOrders.leadTime') }}</th>
              <th>{{ t('orders.submittedOrders.expectedDelivery') }}</th>
              <th>{{ t('orders.submittedOrders.status') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="po in purchaseOrders" :key="po.id">
              <td class="po-id"><strong>{{ po.id }}</strong></td>
              <td>{{ po.source === 'restock' ? t('orders.submittedOrders.sourceRestock') : t('orders.submittedOrders.sourceBacklog') }}</td>
              <td :title="poItemsTitle(po)">
                <span v-if="po.items.length">{{ translateProductName(po.items[0].item_name) }}</span>
                <span v-if="po.items.length > 1" class="more-items">
                  {{ t('orders.submittedOrders.moreItems', { count: po.items.length - 1 }) }}
                </span>
              </td>
              <td>{{ po.supplier_name || t('orders.submittedOrders.multipleSuppliers') }}</td>
              <td><strong>{{ formatMoney(po.total_cost) }}</strong></td>
              <td>{{ formatDate(po.created_date) }}</td>
              <td>{{ t(po.lead_time_days === 1 ? 'orders.submittedOrders.leadTimeDayOne' : 'orders.submittedOrders.leadTimeDays', { days: po.lead_time_days }) }}</td>
              <td>{{ formatDate(po.expected_delivery_date) }}</td>
              <td>
                <span :class="['badge', po.status === 'pending' ? 'warning' : 'info']">
                  {{ po.status === 'pending' ? t('orders.submittedOrders.statusPending') : po.status }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card success">
          <div class="stat-label">{{ t('status.delivered') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Delivered').length }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('status.shipped') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Shipped').length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('status.processing') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Processing').length }}</div>
        </div>
        <div class="stat-card danger">
          <div class="stat-label">{{ t('status.backordered') }}</div>
          <div class="stat-value">{{ getOrdersByStatus('Backordered').length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('orders.allOrders') }} ({{ orders.length }})</h3>
        </div>
        <div class="table-container">
          <table class="orders-table">
            <thead>
              <tr>
                <th class="col-order-number">{{ t('orders.table.orderNumber') }}</th>
                <th class="col-customer">{{ t('orders.table.customer') }}</th>
                <th class="col-items">{{ t('orders.table.items') }}</th>
                <th class="col-status">{{ t('orders.table.status') }}</th>
                <th class="col-date">{{ t('orders.table.orderDate') }}</th>
                <th class="col-date">{{ t('orders.table.expectedDelivery') }}</th>
                <th class="col-value">{{ t('orders.table.totalValue') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="order in orders" :key="order.id">
                <td class="col-order-number"><strong>{{ order.order_number }}</strong></td>
                <td class="col-customer">{{ translateCustomerName(order.customer) }}</td>
                <td class="col-items">
                  <details class="items-details">
                    <summary class="items-summary">
                      {{ t('orders.itemsCount', { count: order.items.length }) }}
                    </summary>
                    <div class="items-dropdown">
                      <div v-for="(item, idx) in order.items" :key="idx" class="item-entry">
                        <span class="item-name">{{ translateProductName(item.name) }}</span>
                        <span class="item-meta">{{ t('orders.quantity') }}: {{ item.quantity }} @ {{ currencySymbol }}{{ item.unit_price }}</span>
                      </div>
                    </div>
                  </details>
                </td>
                <td class="col-status">
                  <span :class="['badge', getOrderStatusClass(order.status)]">
                    {{ t(`status.${order.status.toLowerCase()}`) }}
                  </span>
                </td>
                <td class="col-date">{{ formatDate(order.order_date) }}</td>
                <td class="col-date">{{ formatDate(order.expected_delivery) }}</td>
                <td class="col-value"><strong>{{ currencySymbol }}{{ order.total_value.toLocaleString() }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, watch, computed } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Orders',
  setup() {
    const { t, currentCurrency, translateProductName, translateCustomerName } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })
    const loading = ref(true)
    const error = ref(null)
    const orders = ref([])

    // Submitted supplier orders have their own state so a failure here doesn't hide customer orders
    const purchaseOrders = ref([])
    const poLoading = ref(true)
    const poError = ref(null)

    const loadPurchaseOrders = async () => {
      try {
        poLoading.value = true
        poError.value = null
        purchaseOrders.value = await api.getPurchaseOrders()
      } catch (err) {
        poError.value = t('orders.submittedOrders.loadError')
        console.error('Failed to load purchase orders:', err)
      } finally {
        poLoading.value = false
      }
    }

    const formatMoney = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

    // Tooltip listing every line as "SKU - name x qty"
    const poItemsTitle = (po) => po.items
      .map(i => `${i.item_sku} - ${translateProductName(i.item_name)} x ${i.quantity}`)
      .join('\n')

    // Use shared filters
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    const loadOrders = async () => {
      try {
        loading.value = true
        const filters = getCurrentFilters()
        const fetchedOrders = await api.getOrders(filters)

        // Sort orders by order_date (earliest first)
        orders.value = fetchedOrders.sort((a, b) => {
          const dateA = new Date(a.order_date)
          const dateB = new Date(b.order_date)
          return dateA - dateB
        })
      } catch (err) {
        error.value = 'Failed to load orders: ' + err.message
      } finally {
        loading.value = false
      }
    }

    // Watch for filter changes and reload data
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      loadOrders()
    })

    const getOrdersByStatus = (status) => {
      return orders.value.filter(order => order.status === status)
    }

    const getOrderStatusClass = (status) => {
      const statusMap = {
        'Delivered': 'success',
        'Shipped': 'info',
        'Processing': 'warning',
        'Backordered': 'danger'
      }
      return statusMap[status] || 'info'
    }

    const formatDate = (dateString) => {
      if (!dateString) return 'N/A'
      const { currentLocale } = useI18n()
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      // Date-only strings parse as UTC; add a time part to keep the calendar day in local time
      const date = new Date(/^\d{4}-\d{2}-\d{2}$/.test(dateString) ? `${dateString}T00:00:00` : dateString)
      if (isNaN(date.getTime())) return 'N/A'
      return date.toLocaleDateString(locale, {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    onMounted(() => {
      loadOrders()
      loadPurchaseOrders()
    })

    return {
      t,
      loading,
      error,
      orders,
      getOrdersByStatus,
      getOrderStatusClass,
      formatDate,
      purchaseOrders,
      poLoading,
      poError,
      formatMoney,
      poItemsTitle,
      currencySymbol,
      translateProductName,
      translateCustomerName
    }
  }
}
</script>

<style scoped>
/* Fixed table layout to prevent column shifting */
.orders-table {
  table-layout: fixed;
  width: 100%;
}

/* Column widths (table geometry, intentionally fixed px) */
.col-order-number { width: 130px; }
.col-customer { width: 180px; }
.col-items { width: 200px; }
.col-status { width: 130px; }
.col-date { width: 140px; }
.col-value { width: 120px; }

.card-subtitle {
  margin-top: var(--space-1);
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

.empty-state {
  padding: var(--space-8);
  text-align: center;
  color: var(--color-text-muted);
}

.more-items {
  margin-left: var(--space-2);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
}

.po-table td {
  vertical-align: top;
}

.po-id {
  white-space: nowrap;
}

/* Items details styling */
.items-details {
  position: relative;
}

.items-summary {
  cursor: pointer;
  color: var(--color-primary);
  font-weight: 500;
  list-style: none;
  user-select: none;
  display: inline-block;
}

.items-summary::-webkit-details-marker {
  display: none;
}

.items-summary::before {
  content: '▶';
  display: inline-block;
  margin-right: var(--space-2);
  font-size: var(--text-xs);
  transition: transform 0.2s;
}

.items-details[open] .items-summary::before {
  transform: rotate(90deg);
}

.items-summary:hover {
  text-decoration: underline;
}

/* Dropdown container */
.items-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  margin-top: var(--space-2);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  padding: var(--space-3);
  z-index: 10;
  min-width: 300px;
  max-width: 400px;
}

.item-entry {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2);
  border-bottom: 1px solid var(--color-hover);
}

.item-entry:last-child {
  border-bottom: none;
}

.item-name {
  font-size: var(--text-base);
  font-weight: 500;
  color: var(--color-text);
}

.item-meta {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}
</style>
