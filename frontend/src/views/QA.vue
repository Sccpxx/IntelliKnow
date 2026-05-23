<template>
  <div class="qa-page">
    <div class="page-header">
      <h2>智能问答</h2>
      <p>基于企业知识库的 RAG 智能问答，回答将引用相关文档来源</p>
    </div>

    <div class="qa-layout">
      <!-- Chat Panel -->
      <div class="chat-panel card-wrapper">
        <div class="chat-messages" ref="chatRef">
          <div v-if="messages.length === 0" class="welcome">
            <div class="welcome-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" width="48" height="48">
                <path d="M12 2a10 10 0 100 20 10 10 0 000-20z"/>
                <path d="M9.09 9a3 3 0 015.83 1c0 2-3 3-3 3"/>
                <line x1="12" y1="17" x2="12.01" y2="17"/>
              </svg>
            </div>
            <h3>有什么可以帮你？</h3>
            <p>尝试基于已上传的知识文档提问，AI 将从企业知识库中检索并回答</p>
            <div class="suggestions">
              <span
                v-for="q in suggestions"
                :key="q"
                class="suggestion-tag"
                @click="askSuggested(q)"
              >{{ q }}</span>
            </div>
          </div>

          <div
            v-for="(msg, idx) in messages"
            :key="idx"
            class="message"
            :class="msg.role"
          >
            <div class="msg-avatar">
              <template v-if="msg.role === 'user'">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="18" height="18">
                  <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2"/>
                  <circle cx="12" cy="7" r="4"/>
                </svg>
              </template>
              <template v-else>
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="18" height="18">
                  <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
                </svg>
              </template>
            </div>
            <div class="msg-body">
              <div class="msg-content" v-html="msg.html"></div>
              <div v-if="msg.sources && msg.sources.length" class="msg-sources">
                <div class="sources-title">参考来源</div>
                <div class="source-item" v-for="(s, si) in msg.sources" :key="si">
                  <span class="source-id">文档 #{{ s.document_id }}</span>
                  <span class="source-score">相关度 {{ (s.score * 100).toFixed(0) }}%</span>
                  <p class="source-text">{{ s.text }}</p>
                </div>
              </div>
              <div v-if="msg.streaming" class="typing-indicator">
                <span></span><span></span><span></span>
              </div>
            </div>
          </div>
        </div>

        <div class="chat-input-area">
          <div class="input-filters" v-if="categories.length > 0">
            <el-select
              v-model="selectedCategoryIds"
              multiple
              collapse-tags
              collapse-tags-tooltip
              placeholder="筛选分类（可选）"
              size="small"
              style="width: 100%"
            >
              <el-option
                v-for="cat in categories"
                :key="cat.id"
                :label="cat.name"
                :value="cat.id"
              />
            </el-select>
          </div>
          <div class="input-row">
            <el-input
              v-model="question"
              placeholder="输入你的问题..."
              :disabled="isStreaming"
              @keydown.enter.exact="doAsk"
              resize="none"
              class="input-field"
            >
              <template #suffix>
                <el-button
                  type="primary"
                  :disabled="!question.trim() || isStreaming"
                  :loading="isStreaming"
                  @click="doAsk"
                  size="small"
                  circle
                  class="send-btn"
                >
                  <template v-if="!isStreaming">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="16" height="16">
                      <line x1="22" y1="2" x2="11" y2="13"/>
                      <polygon points="22 2 15 22 11 13 2 9 22 2"/>
                    </svg>
                  </template>
                </el-button>
              </template>
            </el-input>
          </div>
        </div>
      </div>

      <!-- Side Info Panel -->
      <div class="info-panel">
        <div class="card-wrapper">
          <h4 class="panel-title">知识库状态</h4>
          <div class="stat-item">
            <span class="stat-label">分类数量</span>
            <span class="stat-value">{{ categories.length }}</span>
          </div>
          <div class="stat-item">
            <span class="stat-label">已选分类</span>
            <span class="stat-value">{{ selectedCategoryIds.length || '全部' }}</span>
          </div>
          <el-divider style="margin: 16px 0" />
          <el-button
            text
            size="small"
            @click="showSearchPanel = !showSearchPanel"
            style="width: 100%"
          >
            <el-icon style="margin-right: 4px"><Search /></el-icon>
            检索调试面板
          </el-button>
        </div>

        <!-- Search Debug Panel -->
        <div v-if="showSearchPanel" class="card-wrapper search-panel">
          <h4 class="panel-title">向量检索调试</h4>
          <el-input
            v-model="searchQuery"
            placeholder="输入检索词..."
            size="small"
            style="margin-bottom: 12px"
            @keydown.enter="doSearch"
          />
          <el-button
            type="primary"
            size="small"
            :loading="searchLoading"
            @click="doSearch"
            style="width: 100%"
          >
            检索
          </el-button>
          <div v-if="searchResults.length" class="search-results">
            <div
              v-for="(chunk, ci) in searchResults"
              :key="ci"
              class="search-chunk"
            >
              <div class="chunk-header">
                <span>文档 #{{ chunk.document_id }}</span>
                <el-tag size="small" type="success">相关度 {{ (chunk.score * 100).toFixed(0) }}%</el-tag>
              </div>
              <p class="chunk-text">{{ chunk.text }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted, watch } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { askQuestionStream, searchChunks } from '../api/qa'
import { fetchCategories } from '../api/categories'

const messages = ref([])
const question = ref('')
const isStreaming = ref(false)
const selectedCategoryIds = ref([])
const chatRef = ref(null)

const categories = ref([])
const showSearchPanel = ref(false)
const searchQuery = ref('')
const searchLoading = ref(false)
const searchResults = ref([])

const suggestions = [
  '这份文档的核心内容是什么？',
  '请总结关键要点',
  '有哪些重要的注意事项？',
  '请用表格对比不同方案的优劣',
]

function escapeHtml(text) {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

function renderMarkdown(text) {
  // Simple markdown-like rendering
  let html = escapeHtml(text)
  // bold
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  // code blocks
  html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre class="code-block"><code>$2</code></pre>')
  // inline code
  html = html.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>')
  // line breaks
  html = html.replace(/\n\n/g, '</p><p>')
  html = html.replace(/\n/g, '<br/>')
  return '<p>' + html + '</p>'
}

function scrollToBottom() {
  nextTick(() => {
    if (chatRef.value) {
      chatRef.value.scrollTop = chatRef.value.scrollHeight
    }
  })
}

function askSuggested(q) {
  question.value = q
  doAsk()
}

async function doAsk() {
  const q = question.value.trim()
  if (!q || isStreaming.value) return

  question.value = ''
  isStreaming.value = true

  messages.value.push({ role: 'user', html: renderMarkdown(q) })
  const assistantMsg = { role: 'assistant', html: '', sources: [], streaming: true }
  messages.value.push(assistantMsg)
  scrollToBottom()

  let tokenBuffer = ''

  await askQuestionStream(
    {
      question: q,
      category_ids: selectedCategoryIds.value.length ? selectedCategoryIds.value : null,
      top_k: 3,
    },
    (token) => {
      tokenBuffer += token
      // Only render complete characters to avoid garbled text
      assistantMsg.html = renderMarkdown(tokenBuffer)
      scrollToBottom()
    },
    (sources) => {
      assistantMsg.streaming = false
      assistantMsg.sources = sources
      assistantMsg.html = renderMarkdown(tokenBuffer)
      scrollToBottom()
    },
    (err) => {
      assistantMsg.streaming = false
      assistantMsg.html = renderMarkdown(tokenBuffer + `\n\n> 请求失败: ${err.message}`)
      scrollToBottom()
    },
  )

  isStreaming.value = false
}

async function doSearch() {
  const q = searchQuery.value.trim()
  if (!q) return
  searchLoading.value = true
  try {
    const { data } = await searchChunks({
      question: q,
      category_ids: selectedCategoryIds.value.length ? selectedCategoryIds.value : null,
      top_k: 5,
    })
    searchResults.value = data.chunks
  } finally {
    searchLoading.value = false
  }
}

onMounted(async () => {
  try {
    const { data } = await fetchCategories()
    categories.value = data
  } catch { /* ignore */ }
})
</script>

<style scoped>
.qa-layout {
  display: flex;
  gap: 20px;
  height: calc(100vh - 140px);
}

.chat-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 0;
  overflow: hidden;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.welcome {
  text-align: center;
  padding: 60px 20px;
}

.welcome-icon {
  color: var(--color-text-secondary);
  margin-bottom: 16px;
}

.welcome h3 {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 8px;
}

.welcome p {
  font-size: 14px;
  color: var(--color-text-secondary);
  max-width: 400px;
  margin: 0 auto 24px;
}

.suggestions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.suggestion-tag {
  display: inline-block;
  padding: 6px 14px;
  background: #f0f5ff;
  color: var(--color-primary);
  border-radius: 20px;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.2s;
}

.suggestion-tag:hover {
  background: #d9ecff;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}

.message.user {
  flex-direction: row-reverse;
}

.msg-avatar {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message.user .msg-avatar {
  background: #ecf5ff;
  color: var(--color-primary);
}

.message.assistant .msg-avatar {
  background: #f0f9eb;
  color: #67c23a;
}

.msg-body {
  max-width: 80%;
}

.message.user .msg-body {
  display: flex;
  justify-content: flex-end;
}

.message.user .msg-content {
  background: #ecf5ff;
  color: var(--color-text);
  border-radius: 12px 4px 12px 12px;
  padding: 12px 16px;
  font-size: 14px;
  line-height: 1.6;
}

.message.assistant .msg-content {
  font-size: 14px;
  line-height: 1.7;
  color: var(--color-text);
}

.message.assistant .msg-content :deep(p) {
  margin-bottom: 8px;
}

.message.assistant .msg-content :deep(pre.code-block) {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 12px 16px;
  overflow-x: auto;
  margin: 8px 0;
  font-size: 13px;
  line-height: 1.5;
}

.message.assistant .msg-content :deep(code.inline-code) {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
  color: #e6a23c;
}

.msg-sources {
  margin-top: 12px;
  padding: 12px;
  background: #fafafa;
  border-radius: 8px;
  border: 1px solid var(--color-border);
}

.sources-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--color-text-secondary);
  margin-bottom: 8px;
}

.source-item {
  margin-bottom: 8px;
}

.source-item:last-child {
  margin-bottom: 0;
}

.source-id {
  font-size: 12px;
  color: var(--color-primary);
  font-weight: 500;
}

.source-score {
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-left: 8px;
}

.source-text {
  font-size: 12px;
  color: var(--color-text-secondary);
  margin-top: 4px;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 8px 0;
}

.typing-indicator span {
  width: 6px;
  height: 6px;
  background: var(--color-text-secondary);
  border-radius: 50%;
  animation: typing 1.4s infinite ease-in-out both;
}

.typing-indicator span:nth-child(1) { animation-delay: 0s; }
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
  0%, 80%, 100% { opacity: 0.3; transform: scale(0.8); }
  40% { opacity: 1; transform: scale(1); }
}

.chat-input-area {
  padding: 16px 24px 20px;
  border-top: 1px solid var(--color-border);
  background: #fafafa;
}

.input-filters {
  margin-bottom: 10px;
}

.input-row {
  display: flex;
  align-items: center;
}

.input-field {
  flex: 1;
}

.input-field :deep(.el-input__wrapper) {
  border-radius: 12px;
  padding-right: 8px;
}

.send-btn {
  width: 34px !important;
  height: 34px !important;
  padding: 0 !important;
}

/* Info Panel */
.info-panel {
  width: 260px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}

.panel-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 12px;
}

.stat-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
}

.stat-label {
  font-size: 13px;
  color: var(--color-text-secondary);
}

.stat-value {
  font-size: 16px;
  font-weight: 600;
  color: var(--color-primary);
}

.search-results {
  margin-top: 12px;
}

.search-chunk {
  padding: 10px;
  background: #fafafa;
  border-radius: 6px;
  margin-bottom: 8px;
}

.chunk-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  font-size: 12px;
  color: var(--color-text-secondary);
}

.chunk-text {
  font-size: 12px;
  color: var(--color-text);
  line-height: 1.5;
  max-height: 80px;
  overflow: hidden;
}
</style>
