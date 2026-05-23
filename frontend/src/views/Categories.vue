<template>
  <div class="categories-page">
    <div class="page-header">
      <h2>分类管理</h2>
      <p>管理知识资产的分类标签，用于文档归类和问答筛选</p>
    </div>

    <div class="card-wrapper">
      <div class="toolbar">
        <el-input
          v-model="searchText"
          placeholder="搜索分类名称..."
          clearable
          :prefix-icon="SearchIcon"
          style="width: 260px"
        />
        <el-button type="primary" @click="openCreate">
          <el-icon style="margin-right: 4px"><Plus /></el-icon>
          新建分类
        </el-button>
      </div>

      <el-table :data="filteredList" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" align="center" />
        <el-table-column prop="name" label="分类名称" min-width="180">
          <template #default="{ row }">
            <el-tag type="primary" effect="plain" round size="small">{{ row.name }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="280" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" width="180" align="center">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="160" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
            <el-popconfirm
              title="确定删除该分类？关联的文档将不会被删除。"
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

      <div v-if="!loading && filteredList.length === 0" class="empty-state">
        <p>暂无分类数据</p>
        <el-button type="primary" @click="openCreate">创建第一个分类</el-button>
      </div>
    </div>

    <el-dialog
      v-model="dialogVisible"
      :title="isEditing ? '编辑分类' : '新建分类'"
      width="480px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        @submit.prevent="handleSubmit"
      >
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="form.name" placeholder="例如：技术文档、财务制度、行政公告" maxlength="50" show-word-limit />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="可选，简要描述该分类的用途"
            maxlength="200"
            show-word-limit
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Search as SearchIcon, Plus } from '@element-plus/icons-vue'
import { fetchCategories, createCategory, updateCategory, deleteCategory } from '../api/categories'

const loading = ref(false)
const submitting = ref(false)
const list = ref([])
const searchText = ref('')
const dialogVisible = ref(false)
const isEditing = ref(false)
const editingId = ref(null)
const formRef = ref(null)

const form = ref({ name: '', description: '' })
const rules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
}

const filteredList = computed(() => {
  if (!searchText.value) return list.value
  const kw = searchText.value.toLowerCase()
  return list.value.filter(
    (c) => c.name.toLowerCase().includes(kw) || (c.description || '').toLowerCase().includes(kw),
  )
})

function formatDate(s) {
  if (!s) return '-'
  return new Date(s).toLocaleString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
  })
}

async function loadList() {
  loading.value = true
  try {
    const { data } = await fetchCategories()
    list.value = data
  } finally {
    loading.value = false
  }
}

function openCreate() {
  isEditing.value = false
  editingId.value = null
  form.value = { name: '', description: '' }
  dialogVisible.value = true
}

function openEdit(row) {
  isEditing.value = true
  editingId.value = row.id
  form.value = { name: row.name, description: row.description || '' }
  dialogVisible.value = true
}

async function handleSubmit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    if (isEditing.value) {
      await updateCategory(editingId.value, form.value)
      ElMessage.success('更新成功')
    } else {
      await createCategory(form.value)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await loadList()
  } finally {
    submitting.value = false
  }
}

async function handleDelete(id) {
  try {
    await deleteCategory(id)
    ElMessage.success('删除成功')
    await loadList()
  } catch { /* interceptor handles */ }
}

onMounted(loadList)
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.empty-state {
  text-align: center;
  padding: 60px 0;
  color: var(--color-text-secondary);
}

.empty-state p {
  margin-bottom: 16px;
  font-size: 14px;
}
</style>
