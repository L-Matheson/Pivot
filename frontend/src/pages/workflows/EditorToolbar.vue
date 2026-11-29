<script setup lang="ts">
import UiButton from '@/components/ui/button.vue'
import UiInput from '@/components/ui/input.vue'
import type { AutoSaveStatus } from '@/composables/useAutoSave'
import {
  ArrowLeft, Save, Check, Loader2, Cloud, CloudOff, Play,
} from 'lucide-vue-next'

defineProps<{
  workflowName: string
  editingName: boolean
  autoSaveStatus: AutoSaveStatus
  isRunning: boolean
}>()

const emit = defineEmits<{
  'navigate-back': []
  'start-edit-name': []
  'finish-edit-name': []
  'update:workflowName': [value: string]
  save: []
  run: []
}>()
</script>

<template>
  <header class="flex items-center justify-between border-b bg-background px-4 py-2">
    <div class="flex items-center gap-3">
      <UiButton variant="ghost" size="icon" @click="emit('navigate-back')">
        <ArrowLeft class="h-4 w-4" />
      </UiButton>

      <template v-if="editingName">
        <UiInput
          :model-value="workflowName"
          class="h-7 w-56 text-sm font-medium"
          @update:model-value="emit('update:workflowName', $event ?? '')"
          @keyup.enter="emit('finish-edit-name')"
          @blur="emit('finish-edit-name')"
          autofocus
        />
      </template>
      <button
        v-else
        class="text-sm font-medium hover:text-primary"
        @click="emit('start-edit-name')"
      >
        {{ workflowName || 'Untitled Workflow' }}
      </button>

      <div class="flex items-center gap-1.5 text-[11px] text-muted-foreground">
        <template v-if="autoSaveStatus === 'saving'">
          <Loader2 class="h-3 w-3 animate-spin" />
          <span>Saving...</span>
        </template>
        <template v-else-if="autoSaveStatus === 'saved'">
          <Cloud class="h-3 w-3 text-emerald-500" />
          <span class="text-emerald-600 dark:text-emerald-400">Saved</span>
        </template>
        <template v-else-if="autoSaveStatus === 'error'">
          <CloudOff class="h-3 w-3 text-destructive" />
          <span class="text-destructive">Save failed</span>
        </template>
      </div>
    </div>

    <div class="flex items-center gap-2">
      <UiButton
        size="sm"
        variant="outline"
        :disabled="autoSaveStatus === 'saving'"
        @click="emit('save')"
      >
        <Loader2 v-if="autoSaveStatus === 'saving'" class="mr-1 h-4 w-4 animate-spin" />
        <Check v-else-if="autoSaveStatus === 'saved'" class="mr-1 h-4 w-4 text-emerald-500" />
        <Save v-else class="mr-1 h-4 w-4" />
        {{ autoSaveStatus === 'saved' ? 'Saved' : 'Save' }}
      </UiButton>
      <UiButton
        size="sm"
        :disabled="isRunning"
        @click="emit('run')"
      >
        <Loader2 v-if="isRunning" class="mr-1 h-4 w-4 animate-spin" />
        <Play v-else class="mr-1 h-4 w-4" />
        {{ isRunning ? 'Running...' : 'Run' }}
      </UiButton>
    </div>
  </header>
</template>
