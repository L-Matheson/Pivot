<script setup lang="ts">
import { reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useWorkspaceStore } from '@/stores/workspace'
import { useAuthStore } from '@/stores/auth'
import { useUpdateWorkspace, useDeleteWorkspace } from '@/composables/useWorkspaces'
import { useTheme } from '@/composables/useTheme'
import { ApiError } from '@/services/api/client'
import UiButton from '@/components/ui/button.vue'
import UiCard from '@/components/ui/card.vue'
import UiInput from '@/components/ui/input.vue'
import UiLabel from '@/components/ui/label.vue'
import UiSpinner from '@/components/ui/spinner.vue'
import { Palette, AlertTriangle, Sun, Moon, Check } from 'lucide-vue-next'

// routing & stores

const router = useRouter()
const workspaceStore = useWorkspaceStore()
const auth = useAuthStore()
const { isDark } = useTheme()

// mutations

const updateMutation = useUpdateWorkspace()
const deleteMutation = useDeleteWorkspace()

// ui state

const generalForm = reactive({ name: '', error: '', isSaved: false })
const themeForm = reactive({ primaryColor: '#4F46E5', accentColor: '#f0f0f4', error: '', isSaved: false })
const deleteForm = reactive({ confirmSlug: '', error: '' })

// computed

const isOwner = computed(
  () => workspaceStore.current?.owner_user_id === auth.user?.id,
)

const canDelete = computed(
  () => deleteForm.confirmSlug === workspaceStore.current?.slug,
)

// actions

async function saveName() {
  generalForm.error = ''
  generalForm.isSaved = false
  if (!generalForm.name.trim()) {
    generalForm.error = 'Name is required.'
    return
  }
  try {
    await updateMutation.mutateAsync({
      workspaceId: workspaceStore.current!.id,
      body: { name: generalForm.name.trim() },
    })
    generalForm.isSaved = true
    setTimeout(() => (generalForm.isSaved = false), 2000)
  } catch (e) {
    generalForm.error = e instanceof ApiError ? e.detail : 'Failed to save.'
  }
}

async function saveTheme() {
  themeForm.error = ''
  themeForm.isSaved = false
  try {
    await updateMutation.mutateAsync({
      workspaceId: workspaceStore.current!.id,
      body: {
        theme_config: {
          primary_color: themeForm.primaryColor,
          accent_color: themeForm.accentColor,
        },
      },
    })
    themeForm.isSaved = true
    setTimeout(() => (themeForm.isSaved = false), 2000)
  } catch (e) {
    themeForm.error = e instanceof ApiError ? e.detail : 'Failed to save theme.'
  }
}

async function handleDelete() {
  if (!canDelete.value) return
  deleteForm.error = ''
  try {
    await deleteMutation.mutateAsync(workspaceStore.current!.id)
    router.push('/workspaces')
  } catch (e) {
    deleteForm.error = e instanceof ApiError ? e.detail : 'Failed to delete workspace.'
  }
}

// constants

const colorModes = [
  { dark: false, label: 'Light', icon: Sun },
  { dark: true, label: 'Dark', icon: Moon },
]

const presetColors = [
  '#4F46E5',
  '#2563EB',
  '#0891B2',
  '#059669',
  '#D97706',
  '#DC2626',
  '#9333EA',
  '#DB2777',
]

// lifecycle

onMounted(() => {
  if (workspaceStore.current) {
    generalForm.name = workspaceStore.current.name
    const savedTheme = workspaceStore.current.theme_config
    if (savedTheme) {
      if (savedTheme.primary_color) themeForm.primaryColor = savedTheme.primary_color
      if (savedTheme.accent_color) themeForm.accentColor = savedTheme.accent_color
    }
  }
})
</script>

<template>
  <div class="mx-auto max-w-2xl p-8">
    <div class="mb-8">
      <h1 class="text-xl font-semibold tracking-tight">Settings</h1>
      <p class="mt-1 text-sm text-muted-foreground">
        Manage workspace configuration and appearance
      </p>
    </div>

    <!-- General -->
    <UiCard class="p-5">
      <h2 class="mb-4 font-semibold">General</h2>
      <form @submit.prevent="saveName" class="space-y-4">
        <div class="space-y-2">
          <UiLabel for="ws-name">Workspace name</UiLabel>
          <UiInput id="ws-name" v-model="generalForm.name" required />
        </div>
        <div class="space-y-2">
          <UiLabel for="ws-slug">URL slug</UiLabel>
          <UiInput id="ws-slug" :model-value="workspaceStore.current?.slug ?? ''" disabled />
          <p class="text-xs text-muted-foreground">The URL slug cannot be changed after creation.</p>
        </div>
        <p v-if="generalForm.error" class="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {{ generalForm.error }}
        </p>
        <UiButton size="sm" :disabled="updateMutation.isPending.value">
          <UiSpinner v-if="updateMutation.isPending.value" class="h-4 w-4" />
          <Check v-else-if="generalForm.isSaved" class="mr-1 h-4 w-4" />
          <span>{{ generalForm.isSaved ? 'Saved' : 'Save changes' }}</span>
        </UiButton>
      </form>
    </UiCard>

    <!-- Appearance -->
    <UiCard class="mt-6 p-5">
      <div class="flex items-center gap-2 mb-4">
        <div class="rounded-md bg-primary/10 p-1.5">
          <Palette class="h-4 w-4 text-primary" />
        </div>
        <h2 class="font-semibold">Appearance</h2>
      </div>

      <div class="mb-6">
        <UiLabel class="mb-2 block">Color mode</UiLabel>
        <p class="mb-3 text-xs text-muted-foreground">Defaults to your system preference. Choose below to override.</p>
        <div class="flex gap-2">
          <button
            v-for="mode in colorModes"
            :key="mode.label"
            :class="[
              'flex items-center gap-2 rounded-md border px-3 py-2 text-sm transition-colors',
              isDark === mode.dark
                ? 'border-primary bg-primary/15 text-foreground'
                : 'border-input text-muted-foreground hover:bg-secondary hover:text-foreground',
            ]"
            @click="isDark = mode.dark"
          >
            <component :is="mode.icon" class="h-4 w-4" />
            {{ mode.label }}
          </button>
        </div>
      </div>

      <div>
        <UiLabel class="mb-2 block">Brand colors</UiLabel>
        <p class="mb-3 text-xs text-muted-foreground">
          Applied to all workspace members
        </p>

        <div class="space-y-4">
          <div class="space-y-2">
            <UiLabel>Primary color</UiLabel>
            <div class="flex items-center gap-3">
              <label class="relative cursor-pointer">
                <div
                  class="h-9 w-9 rounded-md border shadow-sm"
                  :style="{ backgroundColor: themeForm.primaryColor }"
                />
                <input
                  type="color"
                  v-model="themeForm.primaryColor"
                  class="absolute inset-0 h-full w-full cursor-pointer opacity-0"
                />
              </label>
              <UiInput v-model="themeForm.primaryColor" class="max-w-28 font-mono text-xs" />
            </div>
            <div class="flex gap-1.5 mt-1">
              <button
                v-for="color in presetColors"
                :key="color"
                class="h-6 w-6 rounded-md border transition-transform hover:scale-110"
                :class="themeForm.primaryColor === color ? 'ring-2 ring-ring ring-offset-2' : ''"
                :style="{ backgroundColor: color }"
                @click="themeForm.primaryColor = color"
              />
            </div>
          </div>

          <div class="space-y-2">
            <UiLabel>Accent color</UiLabel>
            <div class="flex items-center gap-3">
              <label class="relative cursor-pointer">
                <div
                  class="h-9 w-9 rounded-md border shadow-sm"
                  :style="{ backgroundColor: themeForm.accentColor }"
                />
                <input
                  type="color"
                  v-model="themeForm.accentColor"
                  class="absolute inset-0 h-full w-full cursor-pointer opacity-0"
                />
              </label>
              <UiInput v-model="themeForm.accentColor" class="max-w-28 font-mono text-xs" />
            </div>
          </div>
        </div>

        <p v-if="themeForm.error" class="mt-3 rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {{ themeForm.error }}
        </p>
        <UiButton class="mt-4" size="sm" :disabled="updateMutation.isPending.value" @click="saveTheme">
          <UiSpinner v-if="updateMutation.isPending.value" class="h-4 w-4" />
          <Check v-else-if="themeForm.isSaved" class="mr-1 h-4 w-4" />
          <span>{{ themeForm.isSaved ? 'Saved' : 'Save theme' }}</span>
        </UiButton>
      </div>
    </UiCard>

    <!-- Danger zone -->
    <UiCard v-if="isOwner" class="mt-6 border-destructive/30 p-5">
      <div class="flex items-center gap-2 mb-4">
        <div class="rounded-md bg-destructive/10 p-1.5">
          <AlertTriangle class="h-4 w-4 text-destructive" />
        </div>
        <h2 class="font-semibold text-destructive">Danger zone</h2>
      </div>
      <p class="mb-4 text-sm text-muted-foreground">
        Deleting this workspace removes all workflows, connections, and member data permanently.
        This action cannot be undone.
      </p>
      <div class="space-y-3">
        <div class="space-y-2">
          <UiLabel for="delete-confirm">
            Type <span class="font-mono font-semibold text-foreground">{{ workspaceStore.current?.slug }}</span> to confirm
          </UiLabel>
          <UiInput
            id="delete-confirm"
            v-model="deleteForm.confirmSlug"
            :placeholder="workspaceStore.current?.slug"
          />
        </div>
        <p v-if="deleteForm.error" class="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {{ deleteForm.error }}
        </p>
        <UiButton
          variant="destructive"
          size="sm"
          :disabled="!canDelete || deleteMutation.isPending.value"
          @click="handleDelete"
        >
          <UiSpinner v-if="deleteMutation.isPending.value" class="h-4 w-4" />
          <span v-else>Delete workspace</span>
        </UiButton>
      </div>
    </UiCard>
  </div>
</template>
