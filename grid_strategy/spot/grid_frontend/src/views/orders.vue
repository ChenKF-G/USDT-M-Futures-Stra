<template>
  <div class="order-container">
    <!-- 头部 -->
    <div class="header">
      <h2>订单管理</h2>
    </div>

    <!-- 筛选栏 -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filters">
        <el-form-item label="策略ID">
          <el-input-number v-model="filters.strategy_id" :min="1" placeholder="策略ID" />
        </el-form-item>
        <el-form-item label="交易对">
          <el-input v-model="filters.symbol" placeholder="例如 BTCUSDT" clearable />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部" clearable>
            <el-option label="新建" value="NEW" />
            <el-option label="部分成交" value="PARTIALLY_FILLED" />
            <el-option label="全部成交" value="FILLED" />
            <el-option label="已取消" value="CANCELED" />
          </el-select>
        </el-form-item>
        <el-form-item label="买卖方向">
          <el-select v-model="filters.side" placeholder="全部" clearable>
            <el-option label="买入" value="BUY" />
            <el-option label="卖出" value="SELL" />
          </el-select>
        </el-form-item>
        <el-form-item label="网格层数">
          <el-input-number v-model="filters.grid_index" :min="1" placeholder="网格层数" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">查询</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 订单列表 -->
    <el-card class="order-card" shadow="hover">
      <el-table :data="orders" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="id" label="订单ID" width="80" />
        <el-table-column prop="strategy_id" label="策略ID" width="80" />
        <el-table-column prop="symbol" label="交易对" min-width="120" />
        <el-table-column prop="side" label="方向" min-width="80">
          <template #default="{ row }">
            <el-tag :type="row.side === 'BUY' ? 'danger' : 'success'">
              {{ row.side === 'BUY' ? '买入' : '卖出' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="price" label="价格" min-width="120" />
        <el-table-column prop="number" label="数量" min-width="100" />
        <el-table-column prop="filled_number" label="成交数量" min-width="100" />
                <el-table-column label="成交价格" min-width="120">
        <template #default="{ row }">
            {{ formatPrice(row.trade_price) }}
        </template>
        </el-table-column>
        <el-table-column label="成交手续费" min-width="120">
        <template #default="{ row }">
            {{ formatPrice(row.trade_fee) }}
        </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" min-width="100">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="grid_index" label="网格层数" width="100" />
        <el-table-column prop="client_order_id" label="交易所ID" min-width="150" show-overflow-tooltip />
        <el-table-column prop="parent_order_id" label="配对单ID" width="100" />
        <el-table-column prop="created_at" label="创建时间" min-width="170">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="viewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.limit"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>

    <!-- 订单详情弹窗 -->
    <el-dialog v-model="detailVisible" title="订单详情" width="600px">
      <el-descriptions :column="2" border v-if="selectedOrder">
        <el-descriptions-item label="订单ID">{{ selectedOrder.id }}</el-descriptions-item>
        <el-descriptions-item label="策略ID">{{ selectedOrder.strategy_id }}</el-descriptions-item>
        <el-descriptions-item label="交易对">{{ selectedOrder.symbol }}</el-descriptions-item>
        <el-descriptions-item label="方向">{{ selectedOrder.side === 'BUY' ? '买入' : '卖出' }}</el-descriptions-item>
        <el-descriptions-item label="价格">{{ selectedOrder.price }}</el-descriptions-item>
        <el-descriptions-item label="数量">{{ selectedOrder.number }}</el-descriptions-item>
        <el-descriptions-item label="成交数量">{{ selectedOrder.filled_number }}</el-descriptions-item>
        <el-descriptions-item label="成交价格">{{ selectedOrder.trade_price }}</el-descriptions-item>
        <el-descriptions-item label="成交手续费">{{ formatPrice(selectedOrder.trade_fee) }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusTagType(selectedOrder.status)">{{ statusText(selectedOrder.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="网格层数">{{ selectedOrder.grid_index ?? '-' }}</el-descriptions-item>
        <el-descriptions-item label="交易所订单ID">{{ selectedOrder.client_order_id ?? '-' }}</el-descriptions-item>
        <el-descriptions-item label="配对单ID">{{ selectedOrder.parent_order_id ?? '-' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(selectedOrder.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="更新时间">{{ formatDate(selectedOrder.updated_at) }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getOrders, getOrder, type Order, type GetOrdersParams } from '../api/trades'

const orders = ref<Order[]>([])
const loading = ref(false)
const detailVisible = ref(false)
const selectedOrder = ref<Order | null>(null)

const formatPrice = (value: number | undefined | null) => {
  if (value === undefined || value === null) return '-'
  return value.toFixed(5)
}

// 筛选条件
const filters = reactive({
  strategy_id: undefined as number | undefined,
  symbol: '',
  status: '',
  side: '',
  grid_index: undefined as number | undefined,
})

// 分页
const pagination = reactive({
  page: 1,
  limit: 20,
  total: 0,
})

// 状态映射
const statusText = (status: string) => {
  switch (status) {
    case 'NEW': return '新建'
    case 'PARTIALLY_FILLED': return '部分成交'
    case 'FILLED': return '全部成交'
    case 'CANCELED': return '已取消'
    default: return status
  }
}

const statusTagType = (status: string) => {
  switch (status) {
    case 'NEW': return 'info'
    case 'PARTIALLY_FILLED': return 'warning'
    case 'FILLED': return 'success'
    case 'CANCELED': return 'danger'
    default: return 'info'
  }
}

// 格式化日期
const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString()
}

// 加载订单列表
const loadOrders = async () => {
  loading.value = true
  try {
    const params: GetOrdersParams = {
      skip: (pagination.page - 1) * pagination.limit,
      limit: pagination.limit,
    }
    if (filters.strategy_id) params.strategy_id = filters.strategy_id
    if (filters.symbol) params.symbol = filters.symbol
    if (filters.status) params.status = filters.status
    if (filters.side) params.side = filters.side
    if (filters.grid_index) params.grid_index = filters.grid_index

    const res = await getOrders(params)
    orders.value = res.data.data || []
    // 注意：后端没有返回 total，需要修改后端或手动计算。简单起见我们直接取当前返回数量，后续可优化
    pagination.total = orders.value.length < pagination.limit ? 
      (pagination.page - 1) * pagination.limit + orders.value.length : 
      (pagination.page + 1) * pagination.limit // 粗略估计，最好后端返回总数
  } catch (error) {
    ElMessage.error('加载订单列表失败')
    orders.value = []
  } finally {
    loading.value = false
  }
}

// 查询
const handleSearch = () => {
  pagination.page = 1
  loadOrders()
}

// 重置筛选
const resetFilters = () => {
  filters.strategy_id = undefined
  filters.symbol = ''
  filters.status = ''
  filters.side = ''
  filters.grid_index = undefined
  handleSearch()
}

// 分页事件
const handleSizeChange = (size: number) => {
  pagination.limit = size
  pagination.page = 1
  loadOrders()
}

const handlePageChange = (page: number) => {
  pagination.page = page
  loadOrders()
}

// 查看详情
const viewDetail = async (row: Order) => {
  try {
    // 也可以直接使用 row，但为了获取最新数据，从后端重新获取
    const res = await getOrder(row.id)
    selectedOrder.value = res.data.data
    detailVisible.value = true
  } catch {
    ElMessage.error('获取订单详情失败')
  }
}

onMounted(() => {
  loadOrders()
})
</script>

<style scoped>
.order-container {
  padding: 24px;
  background-color: #f5f7fa;
  min-height: 100vh;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.header h2 {
  margin: 0;
  font-weight: 500;
  color: #1f2f3d;
}

.filter-card {
  margin-bottom: 20px;
  border-radius: 12px;
}

.order-card {
  border-radius: 12px;
  overflow: hidden;
}

.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

:deep(.el-table th) {
  background-color: #fafbfc;
  font-weight: 600;
}
</style>