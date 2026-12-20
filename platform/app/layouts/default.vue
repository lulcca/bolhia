<script setup lang="ts">
const { user, clear } = useUserSession()

async function logout() {
  await clear()
  await navigateTo('/login')
}

const menu = [[{ label: 'Log out', icon: 'i-lucide-log-out', onSelect: logout }]]
</script>

<template>
  <div class="min-h-screen">
    <header class="border-b border-default">
      <UContainer class="h-14 flex items-center justify-between">
        <NuxtLink to="/agents" class="flex items-center gap-2 font-semibold">
          <UIcon name="i-bolhia-logo" class="size-5 text-primary" />
          <AppName />
        </NuxtLink>
        <div class="flex items-center gap-1">
          <UColorModeButton />
          <UDropdownMenu :items="menu">
            <UButton color="neutral" variant="ghost" :label="user?.name ?? undefined">
              <template #leading>
                <UAvatar :src="user?.avatarUrl ?? undefined" :alt="user?.name ?? undefined" size="xs" />
              </template>
            </UButton>
          </UDropdownMenu>
        </div>
      </UContainer>
    </header>
    <UContainer class="py-10">
      <slot />
    </UContainer>
  </div>
</template>
