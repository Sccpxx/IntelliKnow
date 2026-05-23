import http from './index'

export function searchChunks(data) {
  return http.post('/qa/search', data)
}

export function askQuestion(data) {
  return http.post('/qa/ask', data, {
    responseType: 'stream',
    headers: { Accept: 'text/plain' },
  })
}

export function askQuestionStream(data, onToken, onDone, onError) {
  return fetch('/api/v1/qa/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/plain' },
    body: JSON.stringify(data),
  })
    .then(async (response) => {
      if (!response.ok) {
        const err = await response.json().catch(() => ({ detail: '请求失败' }))
        throw new Error(err.detail || '请求失败')
      }
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        // yield tokens incrementally
        const sourceIdx = buffer.indexOf('<!-- SOURCES:')
        if (sourceIdx !== -1) {
          if (sourceIdx > 0) {
            onToken(buffer.slice(0, sourceIdx))
          }
          const sourceEnd = buffer.indexOf('-->', sourceIdx)
          if (sourceEnd !== -1) {
            const json = buffer.slice(sourceIdx + 13, sourceEnd)
            try {
              const sources = JSON.parse(json)
              onDone(sources)
            } catch {
              onDone([])
            }
            return
          }
        } else {
          // check if the last char could start <!--
          const safeLen = buffer.length - 6
          if (safeLen > 0) {
            onToken(buffer.slice(0, safeLen))
            buffer = buffer.slice(safeLen)
          }
        }
      }
      if (buffer) onToken(buffer)
      onDone([])
    })
    .catch((err) => {
      onError(err)
    })
}
