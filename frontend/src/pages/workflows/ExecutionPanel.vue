<script setup lang="ts">
import { ref, computed, type Ref } from 'vue'
import { useExecutionList, useExecutionDetail } from '@/composables/useExecutions'
import type { WorkflowRunResponse } from '@/types/execution'
import {
  Play, History, ChevronDown, ChevronUp, Clock,
  CheckCircle, XCircle, Loader2, SkipForward, AlertCircle,
} from 'lucide-vue-next'

const props = defineProps<{
  workspaceId: string
  workflowId: string
  runResult: WorkflowRunResponse | null
  runError: string | null
}>()

// data

const workspaceIdRef = computed(() => props.workspaceId)
const workflowIdRef = computed(() => props.workflowId)
const { data: executionHistory } = useExecutionList(
  workspaceIdRef as Ref<string>,
  workflowIdRef as Ref<string>,
)
const selectedExecutionId = ref<string | null>(null)
const { data: executionDetail } = useExecutionDetail(
  workspaceIdRef as Ref<string>,
  selectedExecutionId,
)

// ui state

const expanded = ref(false)
const activeTab = ref<'results' | 'history'>('results')

// computed

const visible = computed(() =>
  !!(props.runResult || props.runError || executionHistory.value?.length),
)

const activeExecution = computed(() => {
  if (activeTab.value === 'results' && props.runResult) {
    return {
      nodes: props.runResult.node_results.map((nr) => ({
        node_id: nr.node_id,
        node_type: '',
        status: nr.status,
        output_data: nr.output,
        error: nr.error,
        duration_ms: nr.duration_ms,
      })),
      status: props.runResult.status as string | null,
      error: props.runError,
    }
  }

  if (executionDetail.value) {
    return {
      nodes: executionDetail.value.nodes.map((n) => ({
        node_id: n.node_id,
        node_type: n.node_type,
        status: n.status,
        output_data: n.output_data,
        error: n.error,
        duration_ms: n.duration_ms,
      })),
      status: executionDetail.value.status as string | null,
      error: executionDetail.value.error,
    }
  }

  return { nodes: [] as any[], status: null as string | null, error: props.runError }
})

// actions

function viewExecution(executionId: string) {
  selectedExecutionId.value = executionId
  activeTab.value = 'results'
  expanded.value = true
}

function showLatestRun() {
  selectedExecutionId.value = null
  activeTab.value = 'results'
  expanded.value = true
}

defineExpose({ showLatestRun })

// helpers

function statusIcon(status: string) {
  if (status === 'completed') return CheckCircle
  if (status === 'failed') return XCircle
  if (status === 'running') return Loader2
  if (status === 'skipped') return SkipForward
  return Clock
}

function statusColor(status: string) {
  if (status === 'completed') return 'text-emerald-500'
  if (status === 'failed') return 'text-destructive'
  if (status === 'running') return 'text-blue-500'
  if (status === 'skipped') return 'text-muted-foreground'
  return 'text-amber-500'
}

function formatTime(iso: string | null) {
  if (!iso) return '-'
  return new Date(iso).toLocaleTimeString()
}
</script>

<template>
  <div v-if="visible" class="border-t bg-background">
    <!-- tab bar -->
    <div class="flex items-center justify-between border-b px-2">
      <div class="flex">
        <button
          :class="[
            'px-3 py-1.5 text-xs font-medium transition-colors',
            activeTab === 'results'
              ? 'border-b-2 border-primary text-foreground'
              : 'text-muted-foreground hover:text-foreground',
          ]"
          @click="activeTab = 'results'; expanded = true"
        >
          <span class="flex items-center gap-1.5">
            <Play class="h-3 w-3" />
            Run Results
          </span>
        </button>
        <button
          :class="[
            'px-3 py-1.5 text-xs font-medium transition-colors',
            activeTab === 'history'
              ? 'border-b-2 border-primary text-foreground'
              : 'text-muted-foreground hover:text-foreground',
          ]"
          @click="activeTab = 'history'; expanded = true"
        >
          <span class="flex items-center gap-1.5">
            <History class="h-3 w-3" />
            History
            <span
              v-if="executionHistory?.length"
              class="rounded-full bg-muted px-1.5 py-0.5 text-[10px]"
            >
              {{ executionHistory.length }}
            </span>
          </span>
        </button>
      </div>
      <button
        class="p-1.5 text-muted-foreground hover:text-foreground"
        @click="expanded = !expanded"
      >
        <ChevronUp v-if="expanded" class="h-3.5 w-3.5" />
        <ChevronDown v-else class="h-3.5 w-3.5" />
      </button>
    </div>

    <div v-if="expanded" class="max-h-64 overflow-y-auto">
      <!-- results tab -->
      <div v-if="activeTab === 'results'" class="px-4 py-3 space-y-2">
        <div v-if="activeExecution.error && !activeExecution.nodes.length" class="flex items-center gap-2 text-sm text-destructive">
          <AlertCircle class="h-4 w-4 shrink-0" />
          {{ activeExecution.error }}
        </div>

        <div v-if="activeExecution.status" class="flex items-center gap-2 mb-3">
          <component
            :is="statusIcon(activeExecution.status)"
            :class="['h-4 w-4', statusColor(activeExecution.status), activeExecution.status === 'running' ? 'animate-spin' : '']"
          />
          <span class="text-sm font-medium capitalize">{{ activeExecution.status }}</span>
        </div>

        <div v-if="activeExecution.nodes.length" class="relative pl-6">
          <div class="absolute left-[11px] top-2 bottom-2 w-px bg-border" />

          <div
            v-for="(step, idx) in activeExecution.nodes"
            :key="step.node_id"
            class="relative mb-3 last:mb-0"
          >
            <div
              :class="[
                'absolute -left-6 top-1 flex h-5 w-5 items-center justify-center rounded-full border-2 bg-background',
                step.status === 'completed' ? 'border-emerald-500' : '',
                step.status === 'failed' ? 'border-destructive' : '',
                step.status === 'running' ? 'border-blue-500' : '',
                step.status === 'skipped' ? 'border-muted-foreground' : '',
                step.status === 'pending' ? 'border-amber-500' : '',
              ]"
            >
              <component
                :is="statusIcon(step.status)"
                :class="[
                  'h-3 w-3',
                  statusColor(step.status),
                  step.status === 'running' ? 'animate-spin' : '',
                ]"
              />
            </div>

            <div class="rounded-md border p-3">
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-2">
                  <span class="text-xs font-mono text-muted-foreground">{{ idx + 1 }}</span>
                  <span class="text-sm font-medium">{{ step.node_id }}</span>
                  <span v-if="step.node_type" class="text-xs text-muted-foreground">{{ step.node_type }}</span>
                </div>
                <div class="flex items-center gap-2">
                  <span :class="['text-xs font-medium capitalize', statusColor(step.status)]">
                    {{ step.status }}
                  </span>
                  <span v-if="step.duration_ms > 0" class="text-xs text-muted-foreground">
                    {{ step.duration_ms }}ms
                  </span>
                </div>
              </div>

              <p v-if="step.error" class="mt-2 rounded bg-destructive/10 px-2 py-1 text-xs text-destructive">
                {{ step.error }}
              </p>

              <details
                v-if="step.output_data && Object.keys(step.output_data).length > 0"
                class="mt-2"
              >
                <summary class="cursor-pointer text-xs text-muted-foreground hover:text-foreground">
                  Output
                </summary>
                <pre class="mt-1 max-h-24 overflow-auto rounded bg-muted p-2 text-[11px] font-mono">{{ JSON.stringify(step.output_data, null, 2) }}</pre>
              </details>
            </div>
          </div>
        </div>

        <div
          v-if="!activeExecution.nodes.length && !activeExecution.error"
          class="text-center text-sm text-muted-foreground py-6"
        >
          Run a workflow to see step-by-step results here.
        </div>
      </div>

      <!-- history tab -->
      <div v-if="activeTab === 'history'" class="px-4 py-3">
        <div
          v-if="!executionHistory?.length"
          class="text-center text-sm text-muted-foreground py-6"
        >
          No execution history yet. Click Run to test your workflow.
        </div>

        <div v-else class="space-y-1">
          <button
            v-for="exec in executionHistory"
            :key="exec.id"
            :class="[
              'flex w-full items-center justify-between rounded-md border px-3 py-2 text-left text-sm transition-colors',
              selectedExecutionId === exec.id
                ? 'border-primary bg-primary/5'
                : 'hover:border-primary/40',
            ]"
            @click="viewExecution(exec.id)"
          >
            <div class="flex items-center gap-2">
              <component
                :is="statusIcon(exec.status)"
                :class="['h-3.5 w-3.5', statusColor(exec.status)]"
              />
              <span class="font-medium capitalize">{{ exec.status }}</span>
            </div>
            <span class="text-xs text-muted-foreground">
              {{ formatTime(exec.started_at) }}
            </span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
