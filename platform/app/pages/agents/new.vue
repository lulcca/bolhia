<script setup lang="ts">
const toast = useToast()
const saving = ref(false)

async function create(data: AgentData) {
  saving.value = true
  try {
    const agent = await $fetch('/api/agents', { method: 'POST', body: data })
    toast.add({ title: 'Agent created', color: 'success' })
    await navigateTo(`/agents/${agent.id}`)
  } catch (error) {
    toast.add({ title: "Couldn't create the agent", description: serverErrorMessage(error), color: 'error' })
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-3xl flex-col gap-6">
    <div class="flex flex-col items-start gap-2">
      <UButton to="/agents" variant="ghost" color="neutral" size="sm" icon="i-lucide-arrow-left" label="Back" class="-ml-2.5" />
      <h1 class="text-2xl font-semibold">New agent</h1>
    </div>
    <UCard>
      <AgentForm submit-label="Create agent" :loading="saving" @submit="create" />
    </UCard>
  </div>
</template>
