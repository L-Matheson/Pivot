<script setup lang="ts">
import UiInput from '@/components/ui/input.vue'
import UiLabel from '@/components/ui/label.vue'
import ConnectionSelect from './ConnectionSelect.vue'

defineProps<{
  config: Record<string, unknown>
  workspaceId: string
  nodeType: string
}>()

const emit = defineEmits<{
  'update-field': [key: string, value: unknown]
}>()
</script>

<template>
  <div class="p-4 space-y-4">
    <ConnectionSelect
      :connection-id="(config.connection_id as string) ?? ''"
      :workspace-id="workspaceId"
      :node-type="nodeType"
      @update="(id) => emit('update-field', 'connection_id', id)"
    />
    <div>
      <UiLabel for="label">Gmail Label</UiLabel>
      <UiInput
        id="label"
        :model-value="(config.label as string) ?? ''"
        placeholder="e.g. invoices, test-trigger"
        class="mt-1.5"
        @update:model-value="emit('update-field', 'label', $event)"
      />
      <p class="mt-1 text-xs text-muted-foreground">
        The workflow triggers when an email with this label arrives.
      </p>
    </div>
  </div>
</template>
