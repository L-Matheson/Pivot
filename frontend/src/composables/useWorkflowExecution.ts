import { ref, computed, watch, type Ref } from 'vue'
import { useQuery, useQueryClient } from '@tanstack/vue-query'
import { runWorkflow, getExecution } from '@/services/api/executions'
import type { AutoSaveStatus } from '@/composables/useAutoSave'
import type { WorkflowRunResponse, ExecutionDetail } from '@/types/execution'

export function useWorkflowExecution(
  workspaceId: Ref<string>,
  workflowId: Ref<string>,
  autoSaveStatus: Ref<AutoSaveStatus>,
  flushSave: () => void,
) {
  const queryClient = useQueryClient()
  const isRunning = ref(false)
  const runResult = ref<WorkflowRunResponse | null>(null)
  const runError = ref<string | null>(null)
  const pollingExecutionId = ref<string | null>(null)

  const { data: pollingResult } = useQuery({
    queryKey: computed(() => ['execution-poll', workspaceId.value, pollingExecutionId.value]),
    queryFn: () => getExecution(workspaceId.value, pollingExecutionId.value!),
    enabled: computed(() => !!pollingExecutionId.value),
    refetchInterval: computed(() => (pollingExecutionId.value ? 2000 : false)),
  })

  watch(pollingResult, (detail: ExecutionDetail | undefined) => {
    if (!detail || detail.status === 'queued' || detail.status === 'running') return

    pollingExecutionId.value = null
    isRunning.value = false
    queryClient.invalidateQueries({ queryKey: ['executions', workspaceId.value, workflowId.value] })

    if (detail.status === 'failed') {
      runError.value = detail.error ?? 'Execution failed.'
      return
    }

    runResult.value = {
      execution_id: detail.id,
      status: detail.status,
      node_results: detail.nodes.map((n) => ({
        node_id: n.node_id,
        status: n.status as 'completed' | 'failed' | 'skipped',
        output: n.output_data,
        error: n.error,
        duration_ms: n.duration_ms,
      })),
      started_at: detail.started_at ?? '',
      finished_at: detail.finished_at ?? '',
    }
  })

  async function executeRun() {
    flushSave()

    if (autoSaveStatus.value === 'saving') {
      await new Promise<void>((resolve) => {
        const unwatch = watch(autoSaveStatus, (val) => {
          if (val !== 'saving') {
            unwatch()
            resolve()
          }
        })
      })
    }

    isRunning.value = true
    runResult.value = null
    runError.value = null
    try {
      const queued = await runWorkflow(workspaceId.value, workflowId.value)
      pollingExecutionId.value = queued.execution_id
    } catch (err: unknown) {
      runError.value = err instanceof Error ? err.message : 'Execution failed.'
      isRunning.value = false
    }
  }

  return { isRunning, runResult, runError, executeRun }
}
