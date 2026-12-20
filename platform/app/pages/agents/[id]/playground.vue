<script setup lang="ts">
// A blank page with the agent's chat bubble, like a website that installed it: test the agent
// right after creating it. The agent service always lets the platform show the chat, so this works
// even before the owner adds their own domains.
definePageMeta({ layout: false })

const route = useRoute()
const config = useRuntimeConfig()

const { data: agent, error } = await useFetch(`/api/agents/${route.params.id}`)
if (error.value) {
  throw createError({ status: 404, message: 'Agent not found', fatal: true })
}

useHead({
  title: () => `Playground · ${agent.value?.name}`,
  // The same script owners paste into their site.
  script: [{ src: new URL('/widget.js', config.public.widgetUrl).toString(), 'data-agent-id': agent.value!.publicId, async: true }]
})

// The script adds the bubble to <body>, outside Vue: remove it when leaving the page.
onBeforeUnmount(() => document.querySelectorAll('[data-bolhia]').forEach(element => element.remove()))
</script>

<template>
  <div v-if="agent" class="mx-auto max-w-xl px-6 py-16 flex flex-col gap-3">
    <p class="text-sm text-muted">Playground</p>
    <h1 class="text-2xl font-semibold">{{ agent.name }}</h1>
    <p class="text-muted">
      This page works like a website with your agent installed. Open the bubble in the corner to chat with it.
    </p>
    <UAlert
      v-if="agent.status === 'paused'"
      color="warning"
      variant="subtle"
      icon="i-lucide-circle-pause"
      title="This agent is paused"
      description="Its chat bubble is hidden, here and on your sites. Activate it on the agent's page to chat."
    />
    <UAlert
      v-else
      color="neutral"
      variant="subtle"
      icon="i-lucide-info"
      description="The agent answers with its last saved settings. Conversations here are real: they count toward the agent's monthly tokens, and contacts left here show up in Leads."
    />
  </div>
</template>
