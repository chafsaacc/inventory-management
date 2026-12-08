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
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget.title') }}</h3>
          <span class="budget-value">{{ formatMoney(budget) }}</span>
        </div>
        <input
          v-model.number="budget"
          class="budget-slider"
          type="range"
          :min="0"
          :max="budgetMax"
          :step="budgetStep"
          :aria-label="t('restocking.budget.title')"
        />
        <div class="budget-scale">
          <span>{{ formatMoney(0) }}</span>
          <span>{{ t('restocking.budget.fullRestock') }}: {{ formatMoney(fullRestockCost) }}</span>
          <span>{{ formatMoney(budgetMax) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.stats.itemsToRestock') }}</div>
          <div class="stat-value">{{ recommendation.items.length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.stats.orderTotal') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.total_cost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.stats.remainingBudget') }}</div>
          <div class="stat-value">{{ formatMoney(recommendation.remaining_budget) }}</div>
        </div>
        <div class="stat-card danger">
          <div class="stat-label">{{ t('restocking.stats.leadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: maxLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommended') }}</h3>
          <button
            class="place-order-btn"
            :disabled="!recommendation.items.length || submitting"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="successOrder" class="notice success">
          {{ t('restocking.orderPlaced', { orderNumber: successOrder.order_number, days: successOrder.lead_time_days }) }}
          <router-link to="/orders">{{ t('restocking.viewOrders') }}</router-link>
        </div>
        <div v-if="submitError" class="notice danger">{{ submitError }}</div>

        <div v-if="!recommendation.items.length" class="empty-state">
          {{ t('restocking.empty') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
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
              <tr v-for="item in recommendation.items" :key="item.sku">
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.forecasted_demand }}</td>
                <td>{{ item.quantity_on_hand }}</td>
                <td>
                  <strong>{{ item.quantity }}</strong>
                  <span v-if="item.quantity < item.shortfall" class="partial">
                    / {{ item.shortfall }}
                  </span>
                </td>
                <td>{{ formatMoney(item.unit_cost, 2) }}</td>
                <td><strong>{{ formatMoney(item.line_cost) }}</strong></td>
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
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const BUDGET_STEP = 500

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const submitting = ref(false)
    const submitError = ref(null)
    const successOrder = ref(null)

    // Budget is always held in USD; only the display is converted
    const budget = ref(0)
    const fullRestockCost = ref(0)
    const recommendation = ref({ items: [], total_cost: 0, remaining_budget: 0 })

    // Slider tops out at the cost of restocking every short item, rounded up to a whole step
    const budgetMax = computed(() => Math.max(BUDGET_STEP, Math.ceil(fullRestockCost.value / BUDGET_STEP) * BUDGET_STEP))

    const maxLeadTime = computed(() => {
      return recommendation.value.items.reduce((max, item) => Math.max(max, item.lead_time_days), 0)
    })

    const formatMoney = (amount, decimals = 0) => formatCurrencyWithDecimals(amount, currentCurrency.value, decimals)

    const loadRecommendations = async () => {
      try {
        recommendation.value = await api.getRestockRecommendations(budget.value)
      } catch (err) {
        error.value = 'Failed to load restocking recommendations: ' + err.message
      }
    }

    const init = async () => {
      try {
        loading.value = true
        // Called without a budget, the API returns the full restock cost, which sets the slider range
        const full = await api.getRestockRecommendations()
        fullRestockCost.value = full.full_restock_cost
        budget.value = Math.round(full.full_restock_cost / 2 / BUDGET_STEP) * BUDGET_STEP
        await loadRecommendations()
      } catch (err) {
        error.value = 'Failed to load restocking recommendations: ' + err.message
      } finally {
        loading.value = false
      }
    }

    // Debounce so dragging the slider doesn't fire a request for every step
    let debounceTimer = null
    watch(budget, () => {
      successOrder.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 200)
    })
    onUnmounted(() => clearTimeout(debounceTimer))

    const placeOrder = async () => {
      try {
        submitting.value = true
        submitError.value = null
        successOrder.value = await api.createRestockOrder(budget.value)
      } catch (err) {
        submitError.value = t('restocking.orderFailed') + ': ' + (err.response?.data?.detail || err.message)
      } finally {
        submitting.value = false
      }
    }

    onMounted(init)

    return {
      t,
      translateProductName,
      loading,
      error,
      submitting,
      submitError,
      successOrder,
      budget,
      budgetMax,
      budgetStep: BUDGET_STEP,
      fullRestockCost,
      recommendation,
      maxLeadTime,
      formatMoney,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #94a3b8;
  cursor: not-allowed;
}

.notice {
  border-radius: 6px;
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
  font-size: 0.875rem;
}

.notice.success {
  background: #f0fdf4;
  color: #166534;
  border: 1px solid #bbf7d0;
}

.notice.success a {
  margin-left: 0.5rem;
  color: #166534;
  font-weight: 600;
}

.notice.danger {
  background: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
}

.partial {
  color: #94a3b8;
  font-size: 0.813rem;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}
</style>
