<template>
  <div>
    <!-- 头部信息 -->
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-2xl font-bold">今日背诵</h1>
        <p class="text-sm text-gray-500 mt-1" v-if="studyData">
          {{ studyData.word_list.display_name }} · {{ studyData.study_date }}
        </p>
      </div>
      <router-link
        :to="`/history/${wordListId}`"
        class="text-sm text-indigo-600 hover:underline"
      >
        学习历史
      </router-link>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="text-center py-12 text-gray-500">
      正在准备...
    </div>

    <!-- 选择学习数量 -->
    <div v-else-if="!started">
      <!-- 词表为空：显示上传界面 -->
      <div v-if="!hasWords" class="text-center py-12">
        <div class="text-4xl mb-4">📚</div>
        <h2 class="text-xl font-semibold mb-2">{{ studyData?.word_list?.display_name || '此词表' }} 还没有单词</h2>
        <p class="text-gray-500 mb-6">上传 JSON 文件添加词汇，格式如下：</p>
        <pre v-if="showExample" class="bg-gray-50 rounded p-3 text-xs text-gray-600 mb-4 text-left max-w-lg mx-auto overflow-x-auto">[
  {"word": "abandon", "phonetic": "/əˈbændən/", "meaning": "v. 放弃", "example": "He abandoned his plan."},
  {"word": "abstract", "phonetic": "/ˈæbstrækt/", "meaning": "adj. 抽象的", "example": "abstract art"}
]</pre>
        <p v-else class="mb-4">
          <a href="#" class="text-indigo-600 hover:underline text-sm" @click.prevent="showExample = true">查看 JSON 格式示例</a>
        </p>
        <div class="flex flex-col items-center gap-3">
          <input
            ref="fileInput"
            type="file"
            accept=".json"
            @change="handleUpload"
            class="text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
          />
          <span v-if="uploadMsg" :class="uploadOk ? 'text-green-600' : 'text-red-600'" class="text-sm">
            {{ uploadMsg }}
          </span>
        </div>
      </div>

      <!-- 词表有词：显示学习模式 + 数量选择 -->
      <div v-else class="text-center py-12">
        <!-- 模式选择 -->
        <h2 class="text-xl font-semibold mb-4">选择学习模式</h2>
        <div class="flex gap-3 justify-center mb-8">
          <button
            @click="selectMode('new')"
            class="px-6 py-3 rounded-lg border text-sm font-medium transition-colors"
            :class="selectedMode === 'new'
              ? 'bg-indigo-600 text-white border-indigo-600'
              : 'bg-white text-gray-700 border-gray-300 hover:border-indigo-400'"
          >
            学新词
            <span class="block text-xs mt-1 opacity-80">
              剩余 {{ studyData?.new_available ?? 0 }} 词
            </span>
          </button>
          <button
            @click="selectMode('review')"
            class="px-6 py-3 rounded-lg border text-sm font-medium transition-colors"
            :class="selectedMode === 'review'
              ? 'bg-indigo-600 text-white border-indigo-600'
              : 'bg-white text-gray-700 border-gray-300 hover:border-indigo-400'"
          >
            复习
            <span class="block text-xs mt-1 opacity-80">
              待复习 {{ studyData?.review_available ?? 0 }} 词
            </span>
          </button>
        </div>

        <!-- 空结果提示 -->
        <p v-if="emptyHint" class="text-red-500 text-sm mb-4">{{ emptyHint }}</p>

        <!-- 数量选择 -->
        <h2 class="text-xl font-semibold mb-2">本次学多少个？</h2>
        <p class="text-gray-500 mb-2" v-if="studyData">
          {{ studyData.word_list.display_name }} · 词表共 {{ studyData.total_available }} 词
        </p>
        <p class="text-sm text-gray-400 mb-4">每 5 个词一组，背完后 AI 生成小段检测你的理解</p>
        <div class="flex items-center justify-center gap-3 mb-4">
          <button
            v-for="n in quickOptions"
            :key="n"
            @click="selectedCount = n"
            class="px-4 py-2 rounded-lg border text-sm transition-colors"
            :class="selectedCount === n
              ? 'bg-indigo-600 text-white border-indigo-600'
              : 'bg-white text-gray-700 border-gray-300 hover:border-indigo-400'"
          >
            {{ n }}
          </button>
        </div>
        <div class="flex items-center justify-center gap-2 mb-6">
          <span class="text-sm text-gray-500">自定义:</span>
          <input
            v-model.number="selectedCount"
            type="number"
            min="1"
            max="200"
            class="w-20 px-3 py-2 border border-gray-300 rounded-lg text-center focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400 outline-none"
          />
          <span class="text-sm text-gray-500">个</span>
        </div>
        <button
          @click="startStudy"
          :disabled="!selectedCount || selectedCount < 1"
          class="bg-indigo-600 text-white px-8 py-3 rounded-lg hover:bg-indigo-700 disabled:opacity-50 transition-colors"
        >
          开始学习
        </button>
      </div>
    </div>

    <!-- 已完成状态 -->
    <div v-else-if="completed" class="text-center py-12">
      <div class="text-5xl mb-4">🎉</div>
      <h2 class="text-xl font-semibold mb-2">本轮学习完成！</h2>
      <p class="text-gray-500 mb-6">共学习 {{ allWords.length }} 个单词</p>
      <div class="flex gap-4 justify-center">
        <button
          @click="continueStudy"
          class="border border-indigo-300 text-indigo-600 px-6 py-3 rounded-lg hover:bg-indigo-50 transition-colors"
        >
          继续学习
        </button>
      </div>
    </div>

    <!-- 背诵/检测流程 -->
    <div v-else-if="started">
      <!-- 组进度条 -->
      <div class="mb-6">
        <div class="flex justify-between text-sm text-gray-500 mb-1">
          <span>第 {{ groupIndex + 1 }} / {{ groups.length }} 组（每组 5 词）</span>
          <span v-if="phase === 'studying'">{{ currentIndex + 1 }} / {{ currentGroupWords.length }}</span>
          <span v-else>{{ phaseLabel }}</span>
        </div>
        <div class="w-full bg-gray-200 rounded-full h-2">
          <div
            class="bg-indigo-600 h-2 rounded-full transition-all duration-300"
            :style="{ width: `${((groupIndex + (phase === 'studying' ? currentIndex / currentGroupWords.length : 0)) / groups.length) * 100}%` }"
          ></div>
        </div>
      </div>

      <!-- ============ 阶段1：背诵单词（翻卡片） ============ -->
      <template v-if="phase === 'studying'">
        <p v-if="reStudy" class="text-sm text-amber-600 text-center mb-4">
          重新背诵你不理解的 {{ currentGroupWords.length }} 个单词
        </p>
        <div
          class="bg-white rounded-2xl shadow-md border border-gray-100 p-8 mb-6 min-h-[280px] flex flex-col items-center justify-center cursor-pointer select-none"
          @click="flipCard"
        >
          <template v-if="!flipped">
            <h2 class="text-4xl font-bold text-gray-800 mb-3">{{ currentWord.word }}</h2>
            <p class="text-lg text-gray-400">{{ currentWord.phonetic }}</p>
            <p class="text-sm text-gray-400 mt-6">点击卡片查看释义</p>
          </template>
          <template v-else>
            <h2 class="text-3xl font-bold text-gray-800 mb-2">{{ currentWord.word }}</h2>
            <p class="text-sm text-gray-400 mb-4">{{ currentWord.phonetic }}</p>
            <p class="text-xl text-indigo-700 font-medium mb-4">{{ currentWord.meaning }}</p>
            <p class="text-sm text-gray-500 italic text-center" v-if="currentWord.example">
              "{{ currentWord.example }}"
            </p>
          </template>
        </div>

        <div v-if="flipped" class="flex gap-4 justify-center">
          <button
            @click="markAndNext(false)"
            class="px-8 py-3 rounded-lg bg-red-50 text-red-600 border border-red-200 hover:bg-red-100 transition-colors font-medium"
          >
            不认识
          </button>
          <button
            @click="markAndNext(true)"
            class="px-8 py-3 rounded-lg bg-green-50 text-green-600 border border-green-200 hover:bg-green-100 transition-colors font-medium"
          >
            认识
          </button>
        </div>
        <div v-else class="flex justify-center">
          <button
            @click="flipCard"
            class="px-8 py-3 rounded-lg bg-gray-100 text-gray-600 hover:bg-gray-200 transition-colors"
          >
            显示释义
          </button>
        </div>
      </template>

      <!-- ============ 阶段2：生成小段中 ============ -->
      <div v-else-if="phase === 'generating'" class="text-center py-16">
        <div class="flex flex-col items-center gap-3">
          <div class="w-10 h-10 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin"></div>
          <div class="text-gray-600 font-medium">AI 正在用本组单词生成小段...</div>
          <p class="text-sm text-gray-400">约 30 词，稍后需要你翻译它</p>
        </div>
      </div>

      <!-- ============ 阶段3：翻译小段 ============ -->
      <div v-else-if="phase === 'translating'" class="bg-white rounded-2xl shadow-md border border-gray-100 p-8">
        <h2 class="text-lg font-semibold mb-4">翻译下面这段英文（约30词）</h2>
        <div class="bg-gray-50 rounded-xl p-6 mb-6">
          <div class="whitespace-pre-wrap leading-relaxed text-gray-800 text-lg" v-html="renderedPassage"></div>
        </div>
        <textarea
          v-model="userTranslation"
          rows="5"
          class="w-full border border-gray-300 rounded-lg p-3 text-sm focus:ring-2 focus:ring-indigo-200 focus:border-indigo-400 outline-none"
          placeholder="把你的中文翻译写在这里..."
        ></textarea>
        <div class="flex items-center justify-between mt-4">
          <button
            @click="regeneratePassage"
            class="text-sm text-gray-500 hover:text-indigo-600 transition-colors"
          >
            换一段
          </button>
          <button
            @click="submitTranslation"
            :disabled="!userTranslation.trim()"
            class="bg-indigo-600 text-white px-8 py-2 rounded-lg hover:bg-indigo-700 disabled:opacity-50 transition-colors"
          >
            提交翻译
          </button>
        </div>
        <p v-if="translateError" class="text-red-500 text-sm mt-3">{{ translateError }}</p>
      </div>

      <!-- ============ 阶段4：AI 评估中 ============ -->
      <div v-else-if="phase === 'evaluating'" class="text-center py-16">
        <div class="flex flex-col items-center gap-3">
          <div class="w-10 h-10 border-4 border-emerald-200 border-t-emerald-600 rounded-full animate-spin"></div>
          <div class="text-gray-600 font-medium">AI 正在评估你的翻译...</div>
          <p class="text-sm text-gray-400">从单词准确度和句意理解两个维度检查</p>
        </div>
      </div>

      <!-- ============ 阶段5：AI 反馈 + 三个选项 ============ -->
      <div v-else-if="phase === 'feedback'" class="bg-white rounded-2xl shadow-md border border-gray-100 p-8">
        <h2 class="text-lg font-semibold mb-4">AI 评估反馈</h2>

        <!-- 评分 -->
        <div class="flex items-center gap-4 mb-6">
          <div
            class="w-20 h-20 rounded-full flex items-center justify-center text-2xl font-bold"
            :class="scoreClass"
          >
            {{ evaluation?.score ?? '--' }}
          </div>
          <div class="flex-1">
            <p class="text-gray-700 leading-relaxed">{{ evaluation?.feedback }}</p>
          </div>
        </div>

        <!-- 单词准确度 -->
        <div v-if="evaluation?.word_accuracy?.length" class="mb-4">
          <p class="text-sm font-medium text-gray-600 mb-2">单词翻译准确度</p>
          <div class="flex flex-wrap gap-2">
            <span
              v-for="acc in evaluation.word_accuracy"
              :key="acc.word"
              class="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm"
              :class="acc.correct ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-600'"
            >
              {{ acc.correct ? '✓' : '✗' }} {{ acc.word }}
            </span>
          </div>
          <ul class="mt-2 space-y-1 text-sm text-gray-500">
            <li v-for="acc in evaluation.word_accuracy" :key="'n' + acc.word">
              <span class="font-medium text-gray-700">{{ acc.word }}</span>: {{ acc.note }}
            </li>
          </ul>
        </div>

        <!-- 句意理解 -->
        <div v-if="evaluation?.understanding" class="mb-6 p-4 rounded-xl"
          :class="understandingClass">
          <div class="flex items-center justify-between mb-1">
            <p class="text-sm font-medium">句意理解（严格判定）</p>
            <span
              class="text-xs px-2 py-1 rounded-full font-medium"
              :class="understandingBadgeClass"
            >
              {{ understandingLabel }}
            </span>
          </div>
          <p class="text-sm mt-1">{{ evaluation.understanding }}</p>
        </div>

        <!-- 完整原句 + 参考翻译 -->
        <div class="mb-6 grid gap-4 sm:grid-cols-2">
          <div class="p-4 bg-gray-50 rounded-xl">
            <p class="text-sm font-medium text-gray-600 mb-2">原文（完整原句）</p>
            <div class="text-sm text-gray-800 leading-relaxed" v-html="renderedPassage"></div>
          </div>
          <div class="p-4 bg-indigo-50 rounded-xl">
            <p class="text-sm font-medium text-indigo-700 mb-2">参考翻译</p>
            <p class="text-sm text-indigo-900 leading-relaxed">{{ evaluation?.reference_translation }}</p>
          </div>
        </div>

        <!-- 三个选项 -->
        <div class="border-t border-gray-200 pt-6">
          <p class="text-sm font-medium text-gray-600 mb-4">选择下一步：</p>
          <div class="flex flex-col gap-3">
            <button
              @click="proceedByAI"
              class="px-6 py-3 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 transition-colors text-left"
            >
              1. 按 AI 评估进入下一轮
              <span class="block text-xs mt-1 opacity-80">AI 认为掌握的记为认识，不理解的记为不认识</span>
            </button>
            <button
              @click="enterSelectUnknown"
              class="px-6 py-3 rounded-lg border border-amber-300 text-amber-700 text-sm font-medium hover:bg-amber-50 transition-colors text-left"
            >
              2. 我点击不理解的单词
              <span class="block text-xs mt-1 text-gray-400">选中的单词重新背诵</span>
            </button>
            <button
              @click="markAllKnownAndNext"
              class="px-6 py-3 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700 transition-colors text-left"
            >
              3. 全部背会，进入下一轮
              <span class="block text-xs mt-1 opacity-80">本组 5 个词全部标记为认识</span>
            </button>
          </div>

          <!-- 选项2：选择不理解的单词 -->
          <div v-if="selectingUnknown" class="mt-6 p-4 bg-amber-50 rounded-xl">
            <p class="text-sm font-medium text-amber-700 mb-3">点击你不理解的单词：</p>
            <div class="flex flex-wrap gap-2 mb-4">
              <button
                v-for="w in currentFullGroup"
                :key="w.id"
                @click="toggleUnknown(w.id)"
                class="px-4 py-2 rounded-lg border text-sm transition-colors"
                :class="selectedUnknownIds.has(w.id)
                  ? 'bg-red-500 text-white border-red-500'
                  : 'bg-white text-gray-700 border-gray-300 hover:border-red-400'"
              >
                {{ w.word }}
              </button>
            </div>
            <div class="flex gap-3">
              <button
                @click="selectingUnknown = false"
                class="px-5 py-2 rounded-lg border border-gray-300 text-gray-600 hover:bg-white transition-colors text-sm"
              >
                取消
              </button>
              <button
                @click="restudySelected"
                :disabled="selectedUnknownIds.size === 0"
                class="px-5 py-2 rounded-lg bg-red-500 text-white text-sm hover:bg-red-600 disabled:opacity-50 transition-colors"
              >
                重新背诵选中的 {{ selectedUnknownIds.size }} 个词
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  getTodayWords,
  markWord,
  markWordsBatch,
  completeStudy,
  uploadWordList,
  generatePassage,
  evaluateTranslation,
} from '../api'

const props = defineProps({
  wordListId: { type: [String, Number], required: true },
})

const loading = ref(true)
const started = ref(false)
const completed = ref(false)
const studyData = ref(null)

// 学习数据
const allWords = ref([])          // 本轮全部单词
const groups = ref([])            // 按 5 分组的词
const groupIndex = ref(0)
const currentGroupWords = ref([]) // 当前组单词（可能是重背子集）
const currentIndex = ref(0)
const flipped = ref(false)
const recordId = ref(null)
const selectedCount = ref(10)
const selectedMode = ref('new')
const emptyHint = ref('')
const quickOptions = [5, 10, 15, 20, 30, 50]
const showExample = ref(false)
const uploadMsg = ref('')
const uploadOk = ref(false)

// 流程阶段: studying / generating / translating / evaluating / feedback
const phase = ref('')
const reStudy = ref(false)

// 小段 + 翻译 + AI 评估
const passage = ref('')
const userTranslation = ref('')
const evaluation = ref(null)
const translateError = ref('')

// 选项2：点击不理解的单词
const selectingUnknown = ref(false)
const selectedUnknownIds = ref(new Set())

const hasWords = computed(() => {
  return studyData.value && studyData.value.total_available > 0
})

const currentWord = computed(() => currentGroupWords.value[currentIndex.value] || {})

// 当前组的完整 5 个词（重背时 currentGroupWords 只是子集，选项1/3 应作用于整组）
const currentFullGroup = computed(() => groups.value[groupIndex.value] || [])

const phaseLabel = computed(() => {
  const map = {
    generating: 'AI 生成小段中',
    translating: '翻译小段',
    evaluating: 'AI 评估中',
    feedback: '评估反馈',
  }
  return map[phase.value] || ''
})

const renderedPassage = computed(() => {
  if (!passage.value) return ''
  return passage.value.replace(/\*\*(.*?)\*\*/g, '<strong class="text-indigo-700">$1</strong>')
})

const scoreClass = computed(() => {
  const s = evaluation.value?.score ?? 0
  if (s >= 80) return 'bg-green-50 text-green-700'
  if (s >= 60) return 'bg-yellow-50 text-yellow-700'
  return 'bg-red-50 text-red-600'
})

// 严格句意理解等级
const understandingLabel = computed(() => {
  const map = { accurate: '理解准确', partial: '部分理解', poor: '理解有误' }
  return map[evaluation.value?.understanding_level] || '未判定'
})

const understandingClass = computed(() => {
  const map = {
    accurate: 'bg-green-50 text-green-800',
    partial: 'bg-yellow-50 text-yellow-800',
    poor: 'bg-red-50 text-red-700',
  }
  return map[evaluation.value?.understanding_level] || 'bg-blue-50 text-blue-800'
})

const understandingBadgeClass = computed(() => {
  const map = {
    accurate: 'bg-green-100 text-green-700',
    partial: 'bg-yellow-100 text-yellow-700',
    poor: 'bg-red-100 text-red-600',
  }
  return map[evaluation.value?.understanding_level] || 'bg-gray-100 text-gray-600'
})

onMounted(async () => {
  try {
    // 获取词表信息（不创建学习记录）
    const res = await getTodayWords(props.wordListId, 0)
    studyData.value = res.data
  } catch (e) {
    console.error('获取词表信息失败:', e)
  } finally {
    loading.value = false
  }
})

const startStudy = async () => {
  loading.value = true
  try {
    const res = await getTodayWords(props.wordListId, selectedCount.value, selectedMode.value)
    studyData.value = res.data
    // 空结果提示：该模式没有可学的词
    if (!res.data.words || res.data.words.length === 0) {
      if (selectedMode.value === 'review') {
        emptyHint.value = '暂无可复习的词，请先学新词'
      } else {
        emptyHint.value = '新词已全部学完，去复习吧'
      }
      loading.value = false
      return
    }
    emptyHint.value = ''
    allWords.value = res.data.words
    recordId.value = res.data.record_id
    // 按 5 个一组分组
    groups.value = []
    for (let i = 0; i < allWords.value.length; i += 5) {
      groups.value.push(allWords.value.slice(i, i + 5))
    }
    groupIndex.value = 0
    started.value = true
    completed.value = false
    await startGroup(0)
  } catch (e) {
    console.error('获取今日单词失败:', e)
    emptyHint.value = e.response?.data?.detail || e.message || '请求失败，请检查后端是否启动'
  } finally {
    loading.value = false
  }
}

// 开始一组背诵（normal=true 正常组；reStudy=true 重背不理解的词）
const startGroup = async (idx, restudy = false) => {
  groupIndex.value = idx
  const source = restudy
    ? groups.value[idx].filter(w => selectedUnknownIds.value.has(w.id))
    : groups.value[idx]
  currentGroupWords.value = source
  reStudy.value = restudy
  currentIndex.value = 0
  flipped.value = false
  phase.value = 'studying'
}

const flipCard = () => {
  flipped.value = !flipped.value
}

const markAndNext = async (known) => {
  const word = currentGroupWords.value[currentIndex.value]
  try {
    await markWord(word.id, Number(props.wordListId), known)
  } catch (e) {
    console.error('标记失败:', e)
  }

  if (currentIndex.value < currentGroupWords.value.length - 1) {
    currentIndex.value++
    flipped.value = false
  } else {
    // 本组背完
    flipped.value = false
    if (reStudy.value) {
      // 重背完成 → 回到本组选项
      selectingUnknown.value = false
      selectedUnknownIds.value = new Set()
      phase.value = 'feedback'
    } else {
      // 正常背完 5 个 → 立即生成小段
      await generatePassageForGroup()
    }
  }
}

const generatePassageForGroup = async () => {
  phase.value = 'generating'
  translateError.value = ''
  try {
    const target = studyData.value?.word_list?.target || ''
    const wordsData = currentGroupWords.value.map(w => ({ word: w.word, meaning: w.meaning }))
    const res = await generatePassage(wordsData, target)
    if (!res.data.passage || !res.data.passage.trim()) {
      throw new Error('AI 返回内容为空')
    }
    passage.value = res.data.passage
    userTranslation.value = ''
    phase.value = 'translating'
  } catch (e) {
    console.error('生成小段失败:', e)
    translateError.value = e.response?.data?.detail || e.message || '小段生成失败，请检查 LLM 配置'
    phase.value = 'generating'
  }
}

const regeneratePassage = () => {
  generatePassageForGroup()
}

const submitTranslation = async () => {
  if (!userTranslation.value.trim()) return
  phase.value = 'evaluating'
  translateError.value = ''
  try {
    const wordsData = currentGroupWords.value.map(w => ({ word: w.word, meaning: w.meaning }))
    const res = await evaluateTranslation(passage.value, userTranslation.value.trim(), wordsData)
    evaluation.value = res.data
    phase.value = 'feedback'
  } catch (e) {
    console.error('评估翻译失败:', e)
    translateError.value = e.response?.data?.detail || e.message || '翻译评估失败，请检查 LLM 配置'
    phase.value = 'translating'
  }
}

// 选项1：按 AI 判定批量标记，进入下一轮（作用于整组 5 个词）
const proceedByAI = async () => {
  const verdicts = evaluation.value?.verdicts || {}
  const marks = currentFullGroup.value.map(w => ({
    word_id: w.id,
    known: verdicts[w.word] === true,
  }))
  try {
    await markWordsBatch(Number(props.wordListId), marks)
  } catch (e) {
    console.error('批量标记失败:', e)
  }
  await goNextGroup()
}

// 选项3：全部背会（作用于整组 5 个词）
const markAllKnownAndNext = async () => {
  const marks = currentFullGroup.value.map(w => ({ word_id: w.id, known: true }))
  try {
    await markWordsBatch(Number(props.wordListId), marks)
  } catch (e) {
    console.error('批量标记失败:', e)
  }
  await goNextGroup()
}

// 选项2：进入选词
const enterSelectUnknown = () => {
  selectedUnknownIds.value = new Set()
  selectingUnknown.value = true
}

const toggleUnknown = (id) => {
  const next = new Set(selectedUnknownIds.value)
  if (next.has(id)) {
    next.delete(id)
  } else {
    next.add(id)
  }
  selectedUnknownIds.value = next
}

// 选项2确认：把选中的词标记为不认识，然后重新背诵
const restudySelected = async () => {
  const marks = currentFullGroup.value
    .filter(w => selectedUnknownIds.value.has(w.id))
    .map(w => ({ word_id: w.id, known: false }))
  try {
    await markWordsBatch(Number(props.wordListId), marks)
  } catch (e) {
    console.error('批量标记失败:', e)
  }
  await startGroup(groupIndex.value, true)
}

const goNextGroup = async () => {
  if (groupIndex.value < groups.value.length - 1) {
    await startGroup(groupIndex.value + 1, false)
  } else {
    // 全部完成
    try {
      await completeStudy(recordId.value)
    } catch (e) {
      console.error('完成学习失败:', e)
    }
    completed.value = true
  }
}

const continueStudy = () => {
  started.value = false
  completed.value = false
  allWords.value = []
  groups.value = []
  currentGroupWords.value = []
  currentIndex.value = 0
  flipped.value = false
  emptyHint.value = ''
  passage.value = ''
  userTranslation.value = ''
  evaluation.value = null
  phase.value = ''
  reStudy.value = false
  selectingUnknown.value = false
  selectedUnknownIds.value = new Set()
}

const selectMode = (m) => {
  selectedMode.value = m
  emptyHint.value = ''
}

const refreshWordList = async () => {
  try {
    const res = await getTodayWords(props.wordListId, 0)
    studyData.value = res.data
  } catch (e) {
    console.error('获取词表信息失败:', e)
  }
}

const handleUpload = async (event) => {
  const file = event.target.files[0]
  if (!file) return

  uploadMsg.value = ''
  try {
    // 传入当前词表名称，确保上传到当前词表
    const listName = studyData.value?.word_list?.name || ''
    const res = await uploadWordList(file, listName)
    uploadOk.value = true
    uploadMsg.value = `上传成功！共 ${res.data.word_count} 个单词`
    // 刷新词表信息，会自动切换到学习选择界面
    await refreshWordList()
  } catch (e) {
    uploadOk.value = false
    uploadMsg.value = e.response?.data?.detail || '上传失败，请检查文件格式'
  }
  event.target.value = ''
}
</script>
