// @ts-nocheck — VueFlow generics cause TS2589 deep recursion with vue-tsc
import { ref, computed, watch, reactive, type Ref } from 'vue'
import { useVueFlow, type Node, type Edge } from '@vue-flow/core'
import { useWorkflow, useUpdateWorkflow } from '@/composables/useWorkflows'
import { useAutoSave } from '@/composables/useAutoSave'
import { useWorkflowExecution } from '@/composables/useWorkflowExecution'
import { SLUG_TO_COMPONENT, SLUG_TO_LABEL } from '@/features/workflows/registry'

export function useWorkflowEditor(workspaceId: Ref<string>, workflowId: Ref<string>) {
  const { data: workflow, isLoading } = useWorkflow(workspaceId, workflowId)
  const updateMutation = useUpdateWorkflow(workspaceId, workflowId)

  // graph state

  const nodes = ref<Node[]>([])
  const edges = ref<Edge[]>([])
  const loaded = ref(false)

  // name editing

  const editingName = ref(false)
  const workflowName = ref('')

  function startEditName() {
    editingName.value = true
  }

  function finishEditName() {
    editingName.value = false
    if (!workflowName.value.trim() && workflow.value) {
      workflowName.value = workflow.value.name
    }
    autoSave.schedule()
  }

  // serialization

  function buildDefinition() {
    return {
      schema_version: 1,
      nodes: nodes.value.map((n) => ({
        id: n.id,
        type: (n.data?.nodeType as string) ?? n.type,
        position: { x: n.position.x, y: n.position.y },
        config: (n.data?.config as Record<string, unknown>) ?? {},
      })),
      edges: edges.value.map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
        source_handle: e.sourceHandle ?? null,
      })),
    }
  }

  // auto-save

  const autoSave = useAutoSave(async () => {
    await updateMutation.mutateAsync({
      name: workflowName.value,
      definition: buildDefinition(),
    })
  })

  // execution

  const execution = useWorkflowExecution(
    workspaceId,
    workflowId,
    autoSave.status,
    autoSave.flush,
  )

  // selection

  const selectedNodeId = ref<string | null>(null)
  const selectedNode = computed(() =>
    selectedNodeId.value ? nodes.value.find((n) => n.id === selectedNodeId.value) ?? null : null,
  )

  // vueflow event handlers

  const {
    onConnect,
    addEdges,
    onNodesChange,
    onEdgesChange,
    applyNodeChanges,
    applyEdgeChanges,
    project,
  } = useVueFlow()

  onNodesChange((changes) => applyNodeChanges(changes))
  onEdgesChange((changes) => applyEdgeChanges(changes))
  onConnect((params) => addEdges(params))

  let nodeClickedThisTick = false

  function onNodeClick(nodeEvent: { event: MouseEvent; node: Node }) {
    selectedNodeId.value = nodeEvent.node.id
    nodeClickedThisTick = true
    requestAnimationFrame(() => { nodeClickedThisTick = false })
  }

  function onPaneClick() {
    if (nodeClickedThisTick) return
    selectedNodeId.value = null
  }

  function handleUpdateConfig(nodeId: string, config: Record<string, unknown>) {
    const node = nodes.value.find((n) => n.id === nodeId)
    if (node) {
      node.data = { ...node.data, config }
      autoSave.schedule()
    }
  }

  function handleRemoveNode(nodeId: string) {
    if (selectedNodeId.value === nodeId) selectedNodeId.value = null
    edges.value = edges.value.filter((e) => e.source !== nodeId && e.target !== nodeId)
    nodes.value = nodes.value.filter((n) => n.id !== nodeId)
    autoSave.schedule()
  }

  function onDrop(event: DragEvent) {
    const nodeType = event.dataTransfer?.getData('application/pivot-node-type')
    const nodeLabel = event.dataTransfer?.getData('application/pivot-node-label')
    const nodeSlug = event.dataTransfer?.getData('application/pivot-node-slug')
    if (!nodeType || !nodeLabel) return

    const flowContainer = document.querySelector('.vue-flow') as HTMLElement
    if (!flowContainer) return

    const bounds = flowContainer.getBoundingClientRect()
    const position = project({
      x: event.clientX - bounds.left,
      y: event.clientY - bounds.top,
    })

    const newNode: Node = {
      id: `${nodeType}-${Date.now()}`,
      type: nodeType,
      position,
      data: {
        label: nodeLabel,
        nodeType: nodeSlug ?? nodeType,
        config: {},
      },
    }
    nodes.value.push(newNode)
    selectedNodeId.value = newNode.id
    autoSave.schedule()
  }

  function onDragOver(event: DragEvent) {
    event.preventDefault()
    if (event.dataTransfer) event.dataTransfer.dropEffect = 'move'
  }

  // watchers

  watch(
    () => edges.value.length,
    (newLen, oldLen) => {
      if (loaded.value && newLen !== oldLen) autoSave.schedule()
    },
  )

  watch(
    () => nodes.value.map((n) => `${n.id}:${Math.round(n.position.x)},${Math.round(n.position.y)}`).join('|'),
    () => {
      if (loaded.value) autoSave.schedule()
    },
  )

  watch(
    () => workflow.value,
    (wf) => {
      if (!wf || loaded.value) return
      workflowName.value = wf.name

      const def = wf.definition
      if (def?.nodes?.length) {
        nodes.value = def.nodes.map((n: any) => ({
          id: n.id,
          type: SLUG_TO_COMPONENT[n.type] ?? 'action',
          position: { x: n.position.x, y: n.position.y },
          data: {
            label: SLUG_TO_LABEL[n.type] ?? n.type,
            nodeType: n.type,
            config: n.config ?? {},
          },
        }))
      }
      if (def?.edges?.length) {
        edges.value = def.edges.map((e: any) => ({
          id: e.id,
          source: e.source,
          target: e.target,
          sourceHandle: e.source_handle ?? undefined,
        }))
      }
      loaded.value = true
    },
    { immediate: true },
  )

  return {
    nodes,
    edges,
    isLoading,
    selection: reactive({
      nodeId: selectedNodeId,
      node: selectedNode,
      onNodeClick,
      onPaneClick,
      updateConfig: handleUpdateConfig,
      removeNode: handleRemoveNode,
    }),
    nameEditor: reactive({
      editing: editingName,
      name: workflowName,
      start: startEditName,
      finish: finishEditName,
    }),
    autoSave: reactive({
      status: autoSave.status,
      save: autoSave.saveNow,
      flush: autoSave.flush,
    }),
    execution: reactive({
      isRunning: execution.isRunning,
      result: execution.runResult,
      error: execution.runError,
      run: execution.executeRun,
    }),
    onDrop,
    onDragOver,
  }
}
