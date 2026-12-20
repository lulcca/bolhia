<script setup lang="ts">
const { data: agents } = await useFetch('/api/agents')

const formatDate = (value: string) => new Date(value).toLocaleDateString('en-US', { dateStyle: 'medium' })
</script>

<template>
  <div class="mx-auto flex w-full max-w-3xl flex-col gap-6">
    <div class="flex items-center justify-between">
      <h1 class="text-2xl font-semibold">Your agents</h1>
      <UButton to="/agents/new" icon="i-lucide-plus" label="New agent" />
    </div>

    <UEmpty
      v-if="!agents?.length"
      icon="i-bolhia-logo"
      title="No agents yet"
      description="Create your first agent and paste the documentation it will use to answer."
    />

    <div v-else class="flex flex-col gap-3">
      <NuxtLink v-for="agent in agents" :key="agent.id" :to="`/agents/${agent.id}`">
        <UCard class="hover:bg-elevated/50 transition-colors">
          <div class="flex items-center justify-between gap-4">
            <div>
              <p class="font-medium">{{ agent.name }}</p>
              <p class="text-muted text-sm">{{ agent.modelName }} · updated {{ formatDate(agent.updatedAt) }}</p>
            </div>
            <UBadge
              :label="agent.status === 'active' ? 'Active' : 'Paused'"
              :color="agent.status === 'active' ? 'success' : 'neutral'"
              variant="subtle"
            />
          </div>
        </UCard>
      </NuxtLink>
    </div>
  </div>
</template>
