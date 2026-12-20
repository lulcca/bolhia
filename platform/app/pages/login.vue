<script setup lang="ts">
definePageMeta({ layout: false })

const route = useRoute()
const hasError = computed(() => route.query.error === 'github')
</script>

<template>
  <UContainer class="min-h-screen flex items-center justify-center">
    <UCard class="w-full max-w-sm">
      <div class="flex flex-col items-center gap-6 py-4 text-center">
        <UIcon name="i-lucide-bot" class="size-10 text-primary" />
        <div>
          <h1 class="text-xl font-semibold">agent-bubble</h1>
          <p class="text-muted text-sm">Sign in to create and manage your agents.</p>
        </div>

        <UAlert
          v-if="hasError"
          color="error"
          variant="subtle"
          title="Couldn't sign in with GitHub. Please try again."
        />

        <!-- Plain link (not the router): it's a server route that redirects to GitHub. -->
        <UButton
          to="/auth/github"
          external
          block
          size="lg"
          color="neutral"
          icon="i-lucide-github"
          label="Continue with GitHub"
        />
      </div>
    </UCard>
  </UContainer>
</template>
