import { ref, type Ref } from 'vue'

export type AutoSaveStatus = 'idle' | 'saving' | 'saved' | 'error'

export function useAutoSave(
  persist: () => Promise<void>,
) {
  const status = ref<AutoSaveStatus>('idle')
  let timer: ReturnType<typeof setTimeout> | null = null
  let version = 0

  async function doSave() {
    timer = null
    const v = ++version
    status.value = 'saving'
    try {
      await persist()
      if (version === v) {
        status.value = 'saved'
        setTimeout(() => {
          if (status.value === 'saved') status.value = 'idle'
        }, 3000)
      }
    } catch {
      if (version === v) status.value = 'error'
    }
  }

  function schedule() {
    if (timer) clearTimeout(timer)
    status.value = 'idle'
    timer = setTimeout(() => doSave(), 1500)
  }

  function flush() {
    if (timer) {
      clearTimeout(timer)
      timer = null
      doSave()
    }
  }

  async function saveNow() {
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
    await doSave()
  }

  return { status, schedule, flush, saveNow }
}
