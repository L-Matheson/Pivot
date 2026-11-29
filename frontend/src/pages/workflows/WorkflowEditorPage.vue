<script setup lang="ts">
// @ts-nocheck — VueFlow generics cause TS2589 deep recursion with vue-tsc
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { VueFlow } from '@vue-flow/core'
import { MiniMap } from '@vue-flow/minimap'
import { Controls } from '@vue-flow/controls'
import { Background } from '@vue-flow/background'
import NodePalette from '@/features/workflows/components/NodePalette.vue'
import NodeConfigPanel from '@/features/workflows/components/NodeConfigPanel.vue'
import EditorToolbar from './EditorToolbar.vue'
import ExecutionPanel from './ExecutionPanel.vue'
import { useTheme } from '@/composables/useTheme'
import { useWorkflowEditor } from '@/composables/useWorkflowEditor'
import { buildVueFlowNodeTypes } from '@/features/workflows/registry'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/minimap/dist/style.css'
import '@vue-flow/controls/dist/style.css'

// routing

const route = useRoute()
const router = useRouter()
const workspaceId = computed(() => route.params.workspaceId as string)
const workflowId = computed(() => route.params.workflowId as string)

// canvas configuration

const { isDark } = useTheme()
const backgroundDotColor = computed(() => (isDark.value ? '#1a1a2e' : '#aaaaaa'))
const nodeTypes = buildVueFlowNodeTypes()

// editor state

const {
  nodes,
  edges,
  isLoading,
  selection,
  nameEditor,
  autoSave,
  execution,
  onDrop,
  onDragOver,
} = useWorkflowEditor(workspaceId, workflowId)

// ui refs

const executionPanelRef = ref<InstanceType<typeof ExecutionPanel> | null>(null)

// actions

function navigateBack() {
  autoSave.flush()
  router.push({ name: 'workflows', params: { workspaceId: workspaceId.value } })
}

async function handleRun() {
  await execution.run()
  executionPanelRef.value?.showLatestRun()
}
</script>

<template>
  <div class="flex h-full flex-col">
    <EditorToolbar
      :workflow-name="nameEditor.name"
      :editing-name="nameEditor.editing"
      :auto-save-status="autoSave.status"
      :is-running="execution.isRunning"
      @navigate-back="navigateBack"
      @start-edit-name="nameEditor.start"
      @finish-edit-name="nameEditor.finish"
      @update:workflow-name="nameEditor.name = $event"
      @save="autoSave.save"
      @run="handleRun"
    />

    <div v-if="isLoading" class="flex flex-1 items-center justify-center">
      <div class="h-6 w-6 animate-spin rounded-full border-2 border-primary border-t-transparent" />
    </div>

    <div v-else class="flex flex-1 overflow-hidden">
      <NodePalette />

      <div class="flex-1" @drop="onDrop" @dragover="onDragOver">
        <VueFlow
          v-model:nodes="nodes"
          v-model:edges="edges"
          :node-types="nodeTypes"
          :default-viewport="{ zoom: 1, x: 0, y: 0 }"
          :snap-to-grid="true"
          :snap-grid="[16, 16]"
          fit-view-on-init
          class="h-full"
          @node-click="selection.onNodeClick"
          @pane-click="selection.onPaneClick"
        >
          <Background :color="backgroundDotColor" :gap="16" />
          <MiniMap />
          <Controls />
        </VueFlow>
      </div>

      <NodeConfigPanel
        v-if="selection.node"
        :node="selection.node"
        @close="selection.nodeId = null"
        @update-config="selection.updateConfig"
        @remove-node="selection.removeNode"
      />
    </div>

    <ExecutionPanel
      ref="executionPanelRef"
      :workspace-id="workspaceId"
      :workflow-id="workflowId"
      :run-result="execution.result"
      :run-error="execution.error"
    />
  </div>
</template>
