<script setup lang="ts">
const route = useRoute()
const toast = useToast()
const config = useRuntimeConfig()

const { data: agent, error } = await useFetch(`/api/agents/${route.params.id}`)
if (error.value) {
  throw createError({ status: 404, message: 'Agent not found', fatal: true })
}

const snippet = computed(() =>
  agent.value ? buildEmbedSnippet(agent.value.publicId, config.public.widgetUrl) : ''
)

const saving = ref(false)
async function save(data: AgentData) {
  saving.value = true
  try {
    agent.value = await $fetch(`/api/agents/${route.params.id}`, { method: 'PUT', body: data })
    toast.add({ title: 'Changes saved', color: 'success' })
  } catch (error) {
    toast.add({ title: "Couldn't save your changes", description: serverErrorMessage(error), color: 'error' })
  } finally {
    saving.value = false
  }
}

async function copySnippet() {
  await navigator.clipboard.writeText(snippet.value)
  toast.add({ title: 'Script copied', color: 'success' })
}

const tabs = [
  { label: 'Settings', icon: 'i-lucide-settings', slot: 'settings' as const },
  { label: 'Leads', icon: 'i-lucide-inbox', slot: 'leads' as const }
]

const confirmDelete = ref(false)
async function remove() {
  await $fetch(`/api/agents/${route.params.id}`, { method: 'DELETE' })
  toast.add({ title: 'Agent deleted', color: 'success' })
  await navigateTo('/agents')
}
</script>

<template>
  <div v-if="agent" class="mx-auto flex w-full max-w-3xl flex-col gap-6">
    <div class="flex flex-col gap-2">
      <div class="flex items-center justify-between">
        <UButton to="/agents" variant="ghost" color="neutral" size="sm" icon="i-lucide-arrow-left" label="Back" class="-ml-2.5" />
        <!-- A new tab: the owner keeps this page open to edit, save and test again in the Playground -->
        <UButton
          :to="`/agents/${agent.id}/playground`"
          target="_blank"
          variant="soft"
          size="sm"
          icon="i-lucide-message-circle"
          label="Playground"
        />
      </div>
      <h1 class="text-2xl font-semibold">{{ agent.name }}</h1>
    </div>

    <!-- unmount-on-hide=false keeps unsaved form edits when switching tabs -->
    <UTabs :items="tabs" variant="link" :unmount-on-hide="false" class="w-full">
      <template #settings>
        <div class="flex flex-col gap-6 pt-4">
          <UCard>
            <template #header>
              <p class="font-medium">Install on your site</p>
              <p class="text-muted text-sm">Paste this script into your site's HTML, right before the closing &lt;/body&gt; tag.</p>
            </template>
            <div class="flex items-start gap-3">
              <code class="flex-1 text-sm break-all bg-elevated rounded-md p-3">{{ snippet }}</code>
              <UButton icon="i-lucide-copy" color="neutral" variant="outline" aria-label="Copy script" @click="copySnippet" />
            </div>
          </UCard>

          <UCard>
            <AgentForm :initial="agent" submit-label="Save changes" :loading="saving" @submit="save">
              <template #actions>
                <UButton color="error" variant="ghost" icon="i-lucide-trash" label="Delete" class="mr-auto" @click="confirmDelete = true" />
              </template>
            </AgentForm>
          </UCard>
        </div>
      </template>
      <template #leads>
        <div class="pt-4">
          <AgentLeads :agent-id="agent.id" />
        </div>
      </template>
    </UTabs>

    <UModal
      v-model:open="confirmDelete"
      title="Delete this agent?"
      description="The chat bubble will stop working on every site, and its usage history and leads will be deleted too."
    >
      <template #footer>
        <div class="flex justify-end gap-3 w-full">
          <UButton color="neutral" variant="ghost" label="Cancel" @click="confirmDelete = false" />
          <UButton color="error" label="Delete agent" @click="remove" />
        </div>
      </template>
    </UModal>
  </div>
</template>
