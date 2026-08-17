import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000, // LLM 生成可能较慢
})

// 词表 API
export const getWordLists = () => api.get('/wordlists')
export const getWords = (name, page = 1, size = 20) =>
  api.get(`/wordlists/${name}/words`, { params: { page, size } })
export const uploadWordList = (file, name = '') => {
  const formData = new FormData()
  formData.append('file', file)
  const params = name ? { name } : {}
  return api.post('/wordlists/upload', formData, {
    params,
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
export const deleteWordList = (name) => api.delete(`/wordlists/${name}`)

// 学习 API
export const getTodayWords = (wordListId, count = 0, mode = 'new') =>
  api.get('/study/today', { params: { word_list_id: wordListId, count, mode } })
export const markWord = (wordId, wordListId, known) =>
  api.post('/study/mark', { word_id: wordId, word_list_id: wordListId, known })
export const markWordsBatch = (wordListId, marks) =>
  api.post('/study/mark-batch', { word_list_id: wordListId, marks })
export const completeStudy = (recordId) =>
  api.post('/study/complete', { record_id: recordId })
export const getHistory = (wordListId) =>
  api.get('/study/history', { params: { word_list_id: wordListId } })

// AI 生成 API（小段 + 翻译评估）
export const generatePassage = (words, target = '') =>
  api.post('/generate/passage', { words, target })
export const evaluateTranslation = (passage, userTranslation, words) =>
  api.post('/generate/evaluate', {
    passage,
    user_translation: userTranslation,
    words,
  })

export default api
