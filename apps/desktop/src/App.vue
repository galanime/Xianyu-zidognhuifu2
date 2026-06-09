<script setup lang="ts">
import axios from 'axios'
import { computed, onMounted, reactive, ref } from 'vue'

type HealthResponse = {
  app_name: string
  status: string
  environment: string
  timestamp: string
}

type QuotaItem = {
  key: string
  label: string
  used: number
  limit: number | null
  remaining: number | null
  unit: string
}

type SystemOverviewResponse = {
  app_name: string
  environment: string
  status: string
  ai_provider: string
  automation_mode: string
  database_path: string
  vip_type: number
  vip_label: string
  quotas: QuotaItem[]
}

type ProductItem = {
  id?: number | null
  title: string
  price: number
  sell_count: number
  compete_level: string
  score_label: string
  ai_suggest: string
  update_time: string
}

type ProductListResponse = {
  total: number
  items: ProductItem[]
}

type CopyCandidate = {
  title: string
  detail: string
}

type CopyGenerateResponse = {
  keyword: string
  style: 'plain' | 'traffic' | 'professional'
  candidates: CopyCandidate[]
  suggestions: string[]
  generated_at: string
}

type CopyRecordItem = {
  id: number
  keyword: string
  style: string
  title_content: string
  detail_content: string
  create_time: string
}

type CopyHistoryResponse = {
  total: number
  items: CopyRecordItem[]
}

type ChatRecordItem = {
  id: number
  buyer_id: string
  question: string
  reply: string
  is_auto: number
  intent?: string | null
  reason?: string | null
  create_time: string
}

type ChatHistoryResponse = {
  total: number
  items: ChatRecordItem[]
}

type ChatOverviewResponse = {
  enabled: boolean
  current_account: string
  time_range: string
  recent_total: number
  automation_mode: string
  scheduled_hours: number
  daily_hour_limit: number
  reply_rule_total: number
}

type ReplyRuleItem = {
  id: number
  name: string
  intent: string
  trigger_keyword: string
  reply_template: string
  enabled: number
  create_time: string
}

type ReplyRuleListResponse = {
  total: number
  items: ReplyRuleItem[]
}

type ChatMockMessageResponse = {
  buyer_id: string
  question: string
  intent: string
  reply: string
  is_auto: number
  reason: string
  create_time: string
}

type SectionKey = 'dashboard' | 'product' | 'copy' | 'chat'

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'
const api = axios.create({
  baseURL: `${apiBaseUrl}/api`,
  timeout: 10000,
})

const activeSection = ref<SectionKey>('dashboard')
const loading = reactive({
  health: false,
  overview: false,
  product: false,
  copy: false,
  copyHistory: false,
  chatOverview: false,
  chatHistory: false,
  replyRules: false,
  chatSwitch: false,
  mockMessage: false,
})
const errors = reactive({
  health: '',
  overview: '',
  product: '',
  copy: '',
  copyHistory: '',
  chatOverview: '',
  chatHistory: '',
  replyRules: '',
  chatSwitch: '',
  mockMessage: '',
})

const health = ref<HealthResponse | null>(null)
const systemOverview = ref<SystemOverviewResponse | null>(null)
const productList = ref<ProductListResponse>({ total: 0, items: [] })
const copyResult = ref<CopyGenerateResponse | null>(null)
const copyHistory = ref<CopyHistoryResponse>({ total: 0, items: [] })
const chatOverview = ref<ChatOverviewResponse | null>(null)
const chatHistory = ref<ChatHistoryResponse>({ total: 0, items: [] })
const replyRules = ref<ReplyRuleListResponse>({ total: 0, items: [] })
const latestMockMessage = ref<ChatMockMessageResponse | null>(null)

const productForm = reactive({
  category: '数码配件',
  keyword_filter: '推荐',
})
const copyForm = reactive({
  keyword: 'iPhone 手机壳',
  style: 'plain' as 'plain' | 'traffic' | 'professional',
  price: 39,
  condition: '九成新，无明显瑕疵',
  details: '支持同城面交，可当天发货',
})
const chatSwitchForm = reactive({
  status: 'off' as 'on' | 'off',
  time_range: '09:00-18:00',
})
const mockMessageForm = reactive({
  buyer_id: 'buyer-001',
  question: '这个还能便宜点吗？',
})
const replyRuleForm = reactive({
  name: '同城交易说明',
  intent: 'general',
  trigger_keyword: '同城',
  reply_template: '支持同城当面交易，时间地点可以私聊确认。',
})

const quotaCards = computed(() => systemOverview.value?.quotas ?? [])

const setError = (key: keyof typeof errors, error: unknown, fallback: string) => {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail
    if (typeof detail === 'string') {
      errors[key] = detail
      return
    }
    if (Array.isArray(detail)) {
      errors[key] = detail
        .map((item) => item?.msg ?? item?.message ?? '输入参数不合法')
        .join('；')
      return
    }
    errors[key] = fallback
    return
  }
  errors[key] = fallback
}

const fetchHealth = async () => {
  loading.health = true
  errors.health = ''
  try {
    const { data } = await api.get<HealthResponse>('/system/health')
    health.value = data
  } catch (error) {
    setError('health', error, '后端未启动，或接口暂不可用。')
  } finally {
    loading.health = false
  }
}

const fetchOverview = async () => {
  loading.overview = true
  errors.overview = ''
  try {
    const { data } = await api.get<SystemOverviewResponse>('/system/overview')
    systemOverview.value = data
  } catch (error) {
    setError('overview', error, '系统概览加载失败。')
  } finally {
    loading.overview = false
  }
}

const refreshProducts = async () => {
  loading.product = true
  errors.product = ''
  try {
    const { data } = await api.post<ProductListResponse>('/product/refresh', productForm)
    productList.value = data
    await fetchOverview()
  } catch (error) {
    setError('product', error, '选品刷新失败。')
  } finally {
    loading.product = false
  }
}

const fetchProducts = async () => {
  loading.product = true
  errors.product = ''
  try {
    const { data } = await api.get<ProductListResponse>('/product/list', {
      params: { category: productForm.category },
    })
    productList.value = data
  } catch (error) {
    setError('product', error, '选品列表加载失败。')
  } finally {
    loading.product = false
  }
}

const generateCopy = async () => {
  loading.copy = true
  errors.copy = ''
  try {
    const { data } = await api.post<CopyGenerateResponse>('/copy/generate', copyForm)
    copyResult.value = data
    await Promise.all([fetchCopyHistory(), fetchOverview()])
  } catch (error) {
    setError('copy', error, '文案生成失败。')
  } finally {
    loading.copy = false
  }
}

const fetchCopyHistory = async (keyword?: string) => {
  loading.copyHistory = true
  errors.copyHistory = ''
  try {
    const { data } = await api.get<CopyHistoryResponse>('/copy/history', {
      params: { keyword: keyword || undefined },
    })
    copyHistory.value = data
  } catch (error) {
    setError('copyHistory', error, '文案历史加载失败。')
  } finally {
    loading.copyHistory = false
  }
}

const switchChat = async () => {
  loading.chatSwitch = true
  errors.chatSwitch = ''
  try {
    await api.post('/chat/switch', chatSwitchForm)
    await Promise.all([fetchChatOverview(), fetchChatHistory(), fetchOverview()])
  } catch (error) {
    setError('chatSwitch', error, '客服状态切换失败。')
  } finally {
    loading.chatSwitch = false
  }
}

const fetchChatOverview = async () => {
  loading.chatOverview = true
  errors.chatOverview = ''
  try {
    const { data } = await api.get<ChatOverviewResponse>('/chat/overview')
    chatOverview.value = data
    chatSwitchForm.status = data.enabled ? 'on' : 'off'
    chatSwitchForm.time_range = data.time_range
  } catch (error) {
    setError('chatOverview', error, '客服概览加载失败。')
  } finally {
    loading.chatOverview = false
  }
}

const fetchChatHistory = async () => {
  loading.chatHistory = true
  errors.chatHistory = ''
  try {
    const { data } = await api.get<ChatHistoryResponse>('/chat/history')
    chatHistory.value = data
  } catch (error) {
    setError('chatHistory', error, '对话历史加载失败。')
  } finally {
    loading.chatHistory = false
  }
}

const fetchReplyRules = async () => {
  loading.replyRules = true
  errors.replyRules = ''
  try {
    const { data } = await api.get<ReplyRuleListResponse>('/chat/reply-rules')
    replyRules.value = data
  } catch (error) {
    setError('replyRules', error, '回复规则加载失败。')
  } finally {
    loading.replyRules = false
  }
}

const createReplyRule = async () => {
  loading.replyRules = true
  errors.replyRules = ''
  try {
    await api.post('/chat/reply-rules', replyRuleForm)
    await fetchReplyRules()
  } catch (error) {
    setError('replyRules', error, '新增回复规则失败。')
  } finally {
    loading.replyRules = false
  }
}

const sendMockMessage = async () => {
  loading.mockMessage = true
  errors.mockMessage = ''
  try {
    const { data } = await api.post<ChatMockMessageResponse>('/chat/mock-message', mockMessageForm)
    latestMockMessage.value = data
    await fetchChatHistory()
  } catch (error) {
    setError('mockMessage', error, '模拟消息处理失败。')
  } finally {
    loading.mockMessage = false
  }
}

const refreshAll = async () => {
  await Promise.all([
    fetchHealth(),
    fetchOverview(),
    fetchProducts(),
    fetchCopyHistory(),
    fetchChatOverview(),
    fetchChatHistory(),
    fetchReplyRules(),
  ])
}

const formatDateTime = (value: string) => new Date(value).toLocaleString('zh-CN')
const formatQuota = (item: QuotaItem) => (item.limit == null ? `${item.used}/${item.unit}` : `${item.used}/${item.limit} ${item.unit}`)

onMounted(refreshAll)
</script>

<template>
  <main class="shell">
    <header class="hero">
      <div>
        <p class="eyebrow">Local-first MVP</p>
        <h1>闲鱼 AI 智能运营助手</h1>
        <p class="subtitle">
          基于 Electron + Vue + FastAPI + SQLite 的本地运营工作台。当前版本优先打通选品、文案、客服三大模块的可演示 MVP，自动化部分默认以 mock 模式运行。
        </p>
      </div>
      <div class="hero-actions">
        <span class="badge">API: {{ apiBaseUrl }}</span>
        <button class="primary" :disabled="loading.health || loading.overview" @click="refreshAll">
          {{ loading.health || loading.overview ? '刷新中...' : '刷新系统状态' }}
        </button>
      </div>
    </header>

    <section class="top-grid">
      <article class="card status-card">
        <div class="card-header">
          <h2>运行状态</h2>
          <span class="status-dot" :class="health?.status === 'ok' ? 'ok' : 'off'" />
        </div>
        <p v-if="loading.health">检测中...</p>
        <template v-else-if="health">
          <p><strong>应用：</strong>{{ health.app_name }}</p>
          <p><strong>环境：</strong>{{ health.environment }}</p>
          <p><strong>最后检测：</strong>{{ formatDateTime(health.timestamp) }}</p>
        </template>
        <p v-else class="error">{{ errors.health || '暂无数据' }}</p>
      </article>

      <article class="card status-card">
        <div class="card-header">
          <h2>系统概览</h2>
          <span class="pill">{{ systemOverview?.vip_label || '加载中' }}</span>
        </div>
        <p v-if="loading.overview">加载中...</p>
        <template v-else-if="systemOverview">
          <p><strong>AI Provider：</strong>{{ systemOverview.ai_provider }}</p>
          <p><strong>自动化模式：</strong>{{ systemOverview.automation_mode }}</p>
          <p><strong>数据库：</strong>{{ systemOverview.database_path }}</p>
        </template>
        <p v-else class="error">{{ errors.overview || '暂无数据' }}</p>
      </article>

      <article v-for="quota in quotaCards" :key="quota.key" class="card quota-card">
        <div class="card-header">
          <h2>{{ quota.label }}</h2>
          <span class="pill">{{ quota.remaining == null ? '不限' : `剩余 ${quota.remaining}` }}</span>
        </div>
        <p class="quota-value">{{ formatQuota(quota) }}</p>
      </article>
    </section>

    <nav class="tabs">
      <button :class="['tab', { active: activeSection === 'dashboard' }]" @click="activeSection = 'dashboard'">总览</button>
      <button :class="['tab', { active: activeSection === 'product' }]" @click="activeSection = 'product'">选品雷达</button>
      <button :class="['tab', { active: activeSection === 'copy' }]" @click="activeSection = 'copy'">文案生成</button>
      <button :class="['tab', { active: activeSection === 'chat' }]" @click="activeSection = 'chat'">自动客服</button>
    </nav>

    <section v-if="activeSection === 'dashboard'" class="grid two-column">
      <article class="card">
        <h2>当前版本已落地</h2>
        <ul>
          <li>选品刷新 + 历史列表 + 本地额度控制</li>
          <li>文案生成 + 三套候选 + 历史记录</li>
          <li>客服开关、概览、对话历史、模拟消息处理</li>
          <li>本地回复规则库与敏感词拦截逻辑</li>
        </ul>
      </article>
      <article class="card">
        <h2>仍为 mock / 安全占位</h2>
        <ul>
          <li>真实闲鱼抓取仍未接入，仅保留结构与冷却限制</li>
          <li>自动客服默认使用 mock driver，不进行真实设备操作</li>
          <li>AI Provider 默认 mock，可后续切换真实模型</li>
          <li>导出 Excel、真实授权校验仍待后续接入</li>
        </ul>
      </article>
    </section>

    <section v-else-if="activeSection === 'product'" class="grid two-column">
      <article class="card">
        <h2>选品雷达</h2>
        <div class="form-grid">
          <label>
            <span>品类</span>
            <input v-model="productForm.category" type="text" placeholder="如：数码配件" />
          </label>
          <label>
            <span>筛选条件</span>
            <input v-model="productForm.keyword_filter" type="text" placeholder="如：推荐 低竞争" />
          </label>
        </div>
        <div class="actions">
          <button class="primary" :disabled="loading.product" @click="refreshProducts">
            {{ loading.product ? '刷新中...' : '刷新选品数据' }}
          </button>
          <button class="secondary" :disabled="loading.product" @click="fetchProducts">加载历史结果</button>
        </div>
        <p class="hint">同一品类存在 10 分钟冷却；免费版每日最多刷新 10 条结果。</p>
        <p v-if="errors.product" class="error">{{ errors.product }}</p>
      </article>

      <article class="card">
        <div class="card-header">
          <h2>选品结果</h2>
          <span class="pill">{{ productList.total }} 条</span>
        </div>
        <div v-if="loading.product" class="muted">选品结果加载中...</div>
        <div v-else-if="productList.items.length" class="list-stack">
          <article v-for="item in productList.items" :key="`${item.title}-${item.update_time}`" class="result-card">
            <div class="result-top">
              <h3>{{ item.title }}</h3>
              <span :class="['score-tag', item.score_label]">{{ item.score_label }}</span>
            </div>
            <p>价格：¥{{ item.price }} · 成交：{{ item.sell_count }} · 竞争：{{ item.compete_level }}</p>
            <p>{{ item.ai_suggest }}</p>
            <p class="muted">更新时间：{{ formatDateTime(item.update_time) }}</p>
          </article>
        </div>
        <p v-else class="muted">暂无选品结果，先刷新一轮。</p>
      </article>
    </section>

    <section v-else-if="activeSection === 'copy'" class="grid two-column">
      <article class="card">
        <h2>文案生成</h2>
        <div class="form-grid">
          <label>
            <span>关键词</span>
            <input v-model="copyForm.keyword" type="text" />
          </label>
          <label>
            <span>风格</span>
            <select v-model="copyForm.style">
              <option value="plain">朴实刚需</option>
              <option value="traffic">吸睛引流</option>
              <option value="professional">专业靠谱</option>
            </select>
          </label>
          <label>
            <span>价格</span>
            <input v-model.number="copyForm.price" type="number" min="0" />
          </label>
          <label>
            <span>成色</span>
            <input v-model="copyForm.condition" type="text" />
          </label>
          <label class="full-width">
            <span>补充说明</span>
            <textarea v-model="copyForm.details" rows="3" />
          </label>
        </div>
        <div class="actions">
          <button class="primary" :disabled="loading.copy" @click="generateCopy">
            {{ loading.copy ? '生成中...' : '生成文案' }}
          </button>
          <button class="secondary" :disabled="loading.copyHistory" @click="fetchCopyHistory">刷新历史</button>
        </div>
        <p class="hint">免费版每日最多生成 5 次文案，返回内容会自动过滤敏感营销词。</p>
        <p v-if="errors.copy" class="error">{{ errors.copy }}</p>
      </article>

      <article class="card">
        <h2>生成结果</h2>
        <template v-if="copyResult">
          <div class="list-stack">
            <article v-for="(candidate, index) in copyResult.candidates" :key="`${candidate.title}-${index}`" class="result-card">
              <h3>方案 {{ index + 1 }}</h3>
              <p><strong>标题：</strong>{{ candidate.title }}</p>
              <p><strong>详情：</strong>{{ candidate.detail }}</p>
            </article>
          </div>
          <h3>优化建议</h3>
          <ul>
            <li v-for="suggestion in copyResult.suggestions" :key="suggestion">{{ suggestion }}</li>
          </ul>
        </template>
        <p v-else class="muted">先填写参数并生成一版文案。</p>
      </article>

      <article class="card full-span">
        <div class="card-header">
          <h2>文案历史</h2>
          <span class="pill">{{ copyHistory.total }} 条</span>
        </div>
        <p v-if="errors.copyHistory" class="error">{{ errors.copyHistory }}</p>
        <p v-if="loading.copyHistory" class="muted">文案历史加载中...</p>
        <div v-else-if="copyHistory.items.length" class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>关键词</th>
                <th>风格</th>
                <th>标题</th>
                <th>时间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in copyHistory.items" :key="item.id">
                <td>{{ item.keyword }}</td>
                <td>{{ item.style }}</td>
                <td>{{ item.title_content }}</td>
                <td>{{ formatDateTime(item.create_time) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="muted">暂无文案历史。</p>
      </article>
    </section>

    <section v-else class="grid two-column">
      <article class="card">
        <h2>自动客服控制台</h2>
        <div class="form-grid">
          <label>
            <span>状态</span>
            <select v-model="chatSwitchForm.status">
              <option value="off">关闭</option>
              <option value="on">开启</option>
            </select>
          </label>
          <label>
            <span>自动回复时段</span>
            <input v-model="chatSwitchForm.time_range" type="text" placeholder="09:00-18:00" />
          </label>
        </div>
        <div class="actions">
          <button class="primary" :disabled="loading.chatSwitch" @click="switchChat">
            {{ loading.chatSwitch ? '提交中...' : '更新客服状态' }}
          </button>
          <button class="secondary" :disabled="loading.chatOverview" @click="fetchChatOverview">刷新概览</button>
        </div>
        <p class="hint">默认运行于 mock 自动化模式；命中敏感词的消息会被人工接管。</p>
        <p v-if="errors.chatSwitch" class="error">{{ errors.chatSwitch }}</p>
      </article>

      <article class="card">
        <h2>客服概览</h2>
        <p v-if="loading.chatOverview">加载中...</p>
        <template v-else-if="chatOverview">
          <p><strong>当前账号：</strong>{{ chatOverview.current_account }}</p>
          <p><strong>运行模式：</strong>{{ chatOverview.automation_mode }}</p>
          <p><strong>状态：</strong>{{ chatOverview.enabled ? '已开启' : '已关闭' }}</p>
          <p><strong>时段：</strong>{{ chatOverview.time_range }}</p>
          <p><strong>今日已排班：</strong>{{ chatOverview.scheduled_hours }}/{{ chatOverview.daily_hour_limit }} 小时</p>
          <p><strong>启用规则数：</strong>{{ chatOverview.reply_rule_total }}</p>
          <p><strong>历史记录数：</strong>{{ chatOverview.recent_total }}</p>
        </template>
        <p v-else class="error">{{ errors.chatOverview || '暂无数据' }}</p>
      </article>

      <article class="card">
        <h2>模拟买家消息</h2>
        <div class="form-grid">
          <label>
            <span>买家 ID</span>
            <input v-model="mockMessageForm.buyer_id" type="text" />
          </label>
          <label class="full-width">
            <span>消息内容</span>
            <textarea v-model="mockMessageForm.question" rows="3" />
          </label>
        </div>
        <div class="actions">
          <button class="primary" :disabled="loading.mockMessage" @click="sendMockMessage">
            {{ loading.mockMessage ? '处理中...' : '提交模拟消息' }}
          </button>
        </div>
        <p v-if="errors.mockMessage" class="error">{{ errors.mockMessage }}</p>
        <article v-if="latestMockMessage" class="result-card top-gap">
          <h3>最近一次处理结果</h3>
          <p><strong>意图：</strong>{{ latestMockMessage.intent }}</p>
          <p><strong>回复：</strong>{{ latestMockMessage.reply }}</p>
          <p><strong>模式：</strong>{{ latestMockMessage.is_auto ? '自动回复' : '人工接管' }}</p>
          <p><strong>原因：</strong>{{ latestMockMessage.reason }}</p>
        </article>
      </article>

      <article class="card">
        <h2>回复规则库</h2>
        <div class="form-grid">
          <label>
            <span>规则名称</span>
            <input v-model="replyRuleForm.name" type="text" />
          </label>
          <label>
            <span>意图</span>
            <input v-model="replyRuleForm.intent" type="text" placeholder="general / shipping ..." />
          </label>
          <label>
            <span>触发关键词</span>
            <input v-model="replyRuleForm.trigger_keyword" type="text" />
          </label>
          <label class="full-width">
            <span>回复模板</span>
            <textarea v-model="replyRuleForm.reply_template" rows="3" />
          </label>
        </div>
        <div class="actions">
          <button class="primary" :disabled="loading.replyRules" @click="createReplyRule">新增规则</button>
          <button class="secondary" :disabled="loading.replyRules" @click="fetchReplyRules">刷新规则</button>
        </div>
        <p v-if="errors.replyRules" class="error">{{ errors.replyRules }}</p>
        <ul v-if="loading.replyRules" class="muted">
          <li>回复规则加载中...</li>
        </ul>
        <ul v-else-if="replyRules.items.length" class="rule-list">
          <li v-for="rule in replyRules.items" :key="rule.id">
            <strong>{{ rule.name }}</strong>（{{ rule.intent }} / {{ rule.trigger_keyword }}）
            <div class="muted">{{ rule.reply_template }}</div>
          </li>
        </ul>
        <p v-else class="muted">暂无规则。</p>
      </article>

      <article class="card full-span">
        <div class="card-header">
          <h2>对话历史</h2>
          <span class="pill">{{ chatHistory.total }} 条</span>
        </div>
        <p v-if="errors.chatHistory" class="error">{{ errors.chatHistory }}</p>
        <p v-if="loading.chatHistory" class="muted">对话历史加载中...</p>
        <div v-else-if="chatHistory.items.length" class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>买家</th>
                <th>问题</th>
                <th>回复</th>
                <th>意图</th>
                <th>模式</th>
                <th>时间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in chatHistory.items" :key="item.id">
                <td>{{ item.buyer_id }}</td>
                <td>{{ item.question }}</td>
                <td>{{ item.reply }}</td>
                <td>{{ item.intent || '-' }}</td>
                <td>{{ item.is_auto ? '自动' : '人工' }}</td>
                <td>{{ formatDateTime(item.create_time) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="muted">暂无对话记录。</p>
      </article>
    </section>
  </main>
</template>
