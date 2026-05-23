<template>
  <div class="documents-page">
    <div class="page-header">
      <h2>文档管理</h2>
      <p>上传和管理知识文档，系统将自动解析并构建向量索引</p>
    </div>

    <!-- Upload Card -->
    <div class="card-wrapper upload-card">
      <el-upload
        class="upload-area"
        drag
        :auto-upload="false"
        :show-file-list="false"
        :on-change="handleFileChange"
        accept=".pdf,.md,.markdown,.txt,.docx,.doc"
      >
        <div class="upload-content">
          <div class="upload-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" width="40" height="40">
              <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4"/>
              <polyline points="17 8 12 3 7 8"/>
              <line x1="12" y1="3" x2="12" y2="15"/>
            </svg>
          </div>
          <p class="upload-text">拖拽文件到此处，或 <em>点击选择</em></p>
          <p class="upload-hint">支持 PDF、Markdown、Word、TXT 格式，单文件最大 50MB</p>
        </div>
      </el-upload>

      <div v-if="pendingFile" class="pending-file">
        <div class="pending-info">
          <span class="pending-name">{{ pendingFile.name }}</span>
          <span class="pending-size">{{ formatSize(pendingFile.size) }}</span>
        </div>
        <div class="pending-actions">
          <el-select v-model="uploadCategoryId" placeholder="选择分类（可选）" clearable style="width: 200px">
            <el-option
              v-for="cat in categories"
              :key="cat.id"
              :label="cat.name"
              :value="cat.id"
            />
          </el-select>
          <el-button type="primary" :loading="uploading" @click="doUpload">
            <el-icon style="margin-right: 4px"><Upload /></el-icon>
            开始上传
          </el-button>
          <el-button @click="pendingFile = null">取消</el-button>
        </div>
      </div>
    </div>

    <!-- Document List -->
    <div class="card-wrapper" style="margin-top: 20px">
      <div class="toolbar">
        <div class="toolbar-left">
          <el-select
            v-model="filterCategoryId"
            placeholder="按分类筛选"
            clearable
            style="width: 200px"
            @change="loadList"
          >
            <el-option
              v-for="cat in categories"
              :key="cat.id"
              :label="cat.name"
              :value="cat.id"
            />
          </el-select>
        </div>
        <el-button text @click="loadList">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>

      <el-table :data="docs" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="title" label="标题" min-width="180" show-overflow-tooltip />
        <el-table-column prop="filename" label="原始文件名" min-width="200" show-overflow-tooltip />
        <el-table-column label="类型" width="80" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="fileTypeTag(row.file_type)">{{
              row.file_type.toUpperCase()
            }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="大小" width="100" align="center">
          <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="statusTag(row.status)"
              effect="plain"
              round
            >
              {{ statusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="chunk_count" label="分块数" width="80" align="center" />
        <el-table-column label="上传时间" width="170" align="center">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center" fixed="right">
          <template #default="{ row }">
            <el-popconfirm
              title="确定删除该文档？向量数据也将一并清除。"
              confirm-button-text="删除"
              cancel-button-text="取消"
              @confirm="handleDelete(row.id)"
            >
              <template #reference>
                <el-button link type="danger" size="small">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrap" v-if="total > 0">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @size-change="loadList"
          @current-change="loadList"
          small
        />
      </div>

      <div v-if="!loading && docs.length === 0" class="empty-state">
        <p>{{ filterCategoryId ? '该分类下暂无文档' : '暂无文档，请上传第一个文档' }}</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload, Refresh } from '@element-plus/icons-vue'
import { fetchDocuments, uploadDocument, deleteDocument } from '../api/documents'
import { fetchCategories } from '../api/categories'

const loading = ref(false)
const uploading = ref(false)
const docs = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const filterCategoryId = ref(null)
const categories = ref([])

const pendingFile = ref(null)
const uploadCategoryId = ref(null)

function formatSize(bytes) {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let n = bytes
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i++ }
  return `${n.toFixed(i === 0 ? 0 : 1)} ${units[i]}`
}

function formatDate(s) {
  if (!s) return '-'
  return new Date(s).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
  })
}

function fileTypeTag(type) {
  const map = { pdf: 'danger', md: '', markdown: '', txt: 'info', docx: 'warning', doc: 'warning' }
  return map[type] || ''
}

function statusTag(status) {
  const map = { pending: 'info', processing: 'warning', done: 'success', error: 'danger' }
  return map[status] || 'info'
}

function statusLabel(status) {
  const map = { pending: '等待中', processing: '处理中', done: '已完成', error: '失败' }
  return map[status] || status
}

async function loadList() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (filterCategoryId.value) params.category_id = filterCategoryId.value
    const { data } = await fetchDocuments(params)
    docs.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

async function loadCategories() {
  try {
    const { data } = await fetchCategories()
    categories.value = data
  } catch { /* ignore */ }
}

function handleFileChange(file) {
  pendingFile.value = file.raw
  uploadCategoryId.value = null
}

async function doUpload() {
  if (!pendingFile.value) return
  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', pendingFile.value)
    if (uploadCategoryId.value) fd.append('category_id', uploadCategoryId.value)
    const { data } = await uploadDocument(fd)
    if (data.status === 'done') {
      ElMessage.success(`上传成功，已生成 ${data.chunk_count} 个向量块`)
    } else if (data.status === 'error') {
      ElMessage.warning(`文档已创建但处理失败: ${data.error}`)
    }
    pendingFile.value = null
    await loadList()
  } finally {
    uploading.value = false
  }
}

async function handleDelete(id) {
  try {
    await deleteDocument(id)
    ElMessage.success('删除成功')
    await loadList()
  } catch { /* interceptor handles */ }
}

onMounted(() => {
  loadCategories()
  loadList()
})
</script>

<style scoped>
.upload-card {
  padding: 20px;
}

.upload-content {
  padding: 20px 0;
  text-align: center;
}

.upload-icon {
  color: var(--color-text-secondary);
  margin-bottom: 12px;
}

.upload-text {
  font-size: 15px;
  color: var(--color-text);
}

.upload-text em {
  color: var(--color-primary);
  font-style: normal;
  cursor: pointer;
}

.upload-hint {
  margin-top: 8px;
  font-size: 12px;
  color: var(--color-text-secondary);
}

.pending-file {
  margin-top: 16px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.pending-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.pending-name {
  font-size: 14px;
  font-weight: 500;
}

.pending-size {
  font-size: 12px;
  color: var(--color-text-secondary);
}

.pending-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.toolbar-left {
  display: flex;
  gap: 12px;
  align-items: center;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.empty-state {
  text-align: center;
  padding: 60px 0;
  color: var(--color-text-secondary);
  font-size: 14px;
}
</style>
