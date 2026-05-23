import http from './index'

export function fetchDocuments(params) {
  return http.get('/documents', { params })
}

export function getDocument(id) {
  return http.get(`/documents/${id}`)
}

export function uploadDocument(formData) {
  return http.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function deleteDocument(id) {
  return http.delete(`/documents/${id}`)
}
