<template>
  <div class="strategy-container">
    <!-- 头部 -->
    <div class="header">
      <h2>网格策略管理</h2>
      <el-button type="primary" :icon="Plus" @click="openDialog">新建策略</el-button>
    </div>

    <!-- 策略列表 -->
    <el-card class="strategy-card" shadow="hover">
      <el-table :data="list" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="symbol" label="交易对" min-width="120" />
        <el-table-column prop="strategy_type" label="类型" min-width="100">
          <template #default="{ row }">
            <el-tag type="info">{{ row.strategy_type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="网格参数" min-width="280">
          <template #default="{ row }">
            <div v-if="row.params">
              <div v-if="row.params.init_qty !== null">初始委托数量：{{ row.params.init_qty }}</div>
              <div v-if="row.params.init_price !== null">初始委托价格：{{ row.params.init_price }}</div>
              <div>间距：{{ row.params.grid_spacing ?? '-' }} | 层数：{{ row.params.grid_count ?? '-' }}</div>
              <div v-if="row.params.investment !== undefined">投资额：{{ row.params.investment ?? '-' }}</div>
              <div v-if="row.params.lower_price !== undefined || row.params.upper_price !== undefined">
                价格区间：{{ row.params.lower_price ?? '-' }} ~ {{ row.params.upper_price ?? '-' }}
              </div>
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" min-width="100">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="230" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              size="small"
              :icon="Edit"
              @click="openDialog(row)"
            >编辑</el-button>
            <el-button
              v-if="row.status === 'stopped'"
              type="success"
              size="small"
              :icon="VideoPlay"
              @click="handleStart(row.id)"
            >启动</el-button>
            <el-button
              v-if="row.status === 'active'"
              type="warning"
              size="small"
              :icon="VideoPause"
              @click="handleStop(row.id)"
            >暂停</el-button>
            <el-button
              type="danger"
              size="small"
              :icon="Delete"
              @click="handleDelete(row.id)"
            >删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新建/编辑策略弹窗 -->
    <el-dialog v-model="visible" :title="dialogTitle" width="600px" destroy-on-close>
      <el-form :model="form" label-width="100px" :rules="rules" ref="formRef">
        <el-form-item label="交易对" prop="symbol">
          <el-input v-model="form.symbol" placeholder="例如: BTCUSDT" />
        </el-form-item>
        <el-form-item label="策略类型" prop="strategy_type">
          <el-select v-model="form.strategy_type" placeholder="请选择策略类型">
            <el-option label="网格策略" value="grid" />
          </el-select>
        </el-form-item>
        <el-form-item label="网格间距" prop="params.grid_spacing">
          <el-input-number
            v-model="form.params.grid_spacing"
            :precision="8"
            :step="0.0001"
            placeholder="请输入间距"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="网格层数" prop="params.grid_count">
          <el-input-number
            v-model="form.params.grid_count"
            :min="2"
            :step="1"
            placeholder="请输入层数"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="总投资额" prop="params.investment">
          <el-input-number
            v-model="form.params.investment"
            :min="0"
            :precision="2"
            :step="10"
            placeholder="可选"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="下限价" prop="params.lower_price">
          <el-input-number
            v-model="form.params.lower_price"
            :min="0"
            :precision="8"
            :step="0.0001"
            placeholder="可选"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="上限价" prop="params.upper_price">
          <el-input-number
            v-model="form.params.upper_price"
            :min="0"
            :precision="8"
            :step="0.0001"
            placeholder="可选"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="初始化数量" prop="params.init_qty">
        <el-input-number
          v-model="form.params.init_qty"
          :min="0"
          :precision="8"
          :step="0.0001"
          placeholder="可选"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="初始化价格" prop="params.init_price">
        <el-input-number
          v-model="form.params.init_price"
          :min="0"
          :precision="8"
          :step="0.0001"
          placeholder="可选（为空时自动用下限价）"
          style="width: 100%"
        />
      </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submit">提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, VideoPlay, VideoPause, Delete } from '@element-plus/icons-vue'
import { getStrategies, createStrategy, updateStrategy, deleteStrategy } from '../api/strategy'

interface GridParams {
  grid_spacing: number | null
  grid_count: number | null
  investment: number | null
  lower_price: number | null
  upper_price: number | null
  init_qty: number | null      // 新增
  init_price: number | null    // 新增
}

interface Strategy {
  id?: number
  symbol: string
  strategy_type: string
  params: GridParams
  status?: string
}

const list = ref<Strategy[]>([])
const visible = ref(false)
const loading = ref(false)
const submitting = ref(false)
const formRef = ref()
const isEdit = ref(false) // 是否为编辑模式

// 弹窗标题
const dialogTitle = computed(() => isEdit.value ? '编辑策略' : '新建策略')

// 表单初始值
const initForm = (): Strategy => ({
  symbol: '',
  strategy_type: 'grid',
  params: {
    grid_spacing: null,
    grid_count: null,
    investment: null,
    lower_price: null,
    upper_price: null,
    init_qty: null,
    init_price: null,
  },
})

const form = ref<Strategy>(initForm())

// 状态映射
const statusText = (status: string) => {
  switch (status) {
    case 'active': return '开启'
    case 'stopped': return '暂停'
    default: return '未知'
  }
}

const statusTagType = (status: string) => {
  switch (status) {
    case 'active': return 'success'
    case 'stopped': return 'info'
    default: return 'danger'
  }
}

// 表单校验规则
const rules = {
  symbol: [
    { required: true, message: '请输入交易对', trigger: 'blur' },
    { pattern: /^[A-Z]+USDT$/, message: '格式应为如 BTCUSDT', trigger: 'blur' }
  ],
  strategy_type: [{ required: true, message: '请选择策略类型', trigger: 'change' }],
  'params.grid_spacing': [
    { required: true, message: '请输入网格间距', trigger: 'blur' },
    { type: 'number', min: 0.00000001, message: '间距必须大于0', trigger: 'blur' }
  ],
  'params.grid_count': [
    { required: true, message: '请输入网格层数', trigger: 'blur' },
    { type: 'number', min: 2, max: 100, message: '层数需在2-100之间', trigger: 'blur' }
  ],
  'params.investment': [
    { type: 'number', min: 0, message: '投资额必须≥0', trigger: 'blur' }
  ],
  'params.lower_price': [
    { type: 'number', min: 0, message: '下限价必须≥0', trigger: 'blur' }
  ],
  'params.upper_price': [
    { type: 'number', min: 0, message: '上限价必须≥0', trigger: 'blur' },
    {
      validator: (_rule: any, value: number, callback: Function) => {
        if (form.value.params.lower_price !== null && value !== null && value <= form.value.params.lower_price) {
          callback(new Error('上限价必须大于下限价'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

const load = async () => {
  loading.value = true
  try {
    const res = await getStrategies()
    list.value = res.data.data || []
  } catch (error) {
    ElMessage.error('加载策略列表失败')
  } finally {
    loading.value = false
  }
}

// 打开弹窗，可选传入策略数据用于编辑
const openDialog = (strategy?: Strategy) => {
  if (strategy) {
    // 编辑模式：深拷贝策略数据
    form.value = JSON.parse(JSON.stringify(strategy))
    isEdit.value = true
  } else {
    // 新建模式：重置表单
    form.value = initForm()
    isEdit.value = false
  }
  visible.value = true
}

const submit = async () => {
  if (!formRef.value) return
  await formRef.value.validate()
  submitting.value = true
  try {
    if (isEdit.value && form.value.id) {
      // 编辑：调用更新接口，只传需要更新的字段（status 不在此处修改）
      const { id, ...updateData } = form.value
      await updateStrategy(id!, updateData)
      ElMessage.success('更新成功')
    } else {
      // 新建
      await createStrategy(form.value)
      ElMessage.success('创建成功')
    }
    visible.value = false
    load()
  } catch (error) {
    ElMessage.error(isEdit.value ? '更新失败' : '创建失败')
  } finally {
    submitting.value = false
  }
}

// 启动策略
const handleStart = async (id: number) => {
  try {
    await updateStrategy(id, { status: 'active' })
    ElMessage.success('已启动')
    load()
  } catch {
    ElMessage.error('启动失败')
  }
}

// 暂停策略
const handleStop = async (id: number) => {
  try {
    await updateStrategy(id, { status: 'stopped' })
    ElMessage.success('已暂停')
    load()
  } catch {
    ElMessage.error('暂停失败')
  }
}

// 删除策略
const handleDelete = async (id: number) => {
  await ElMessageBox.confirm('确认删除该策略吗？', '提示', { type: 'warning' })
  try {
    await deleteStrategy(id)
    ElMessage.success('删除成功')
    load()
  } catch {
    ElMessage.error('删除失败')
  }
}

onMounted(load)
</script>

<style scoped>
.strategy-container {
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

.strategy-card {
  border-radius: 12px;
  overflow: hidden;
}

:deep(.el-table th) {
  background-color: #fafbfc;
  font-weight: 600;
}
</style>