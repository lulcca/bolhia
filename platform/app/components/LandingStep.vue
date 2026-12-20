<script setup lang="ts">
// One step of the landing page's "How it works": the text on one side, a preview of the screen on
// the other (swapped every other step). On phones they stack.
defineProps<{ number: number, title: string, description: string, reverse?: boolean }>()
</script>

<template>
  <li class="grid items-center gap-8 lg:grid-cols-2 lg:gap-16">
    <div :class="{ 'lg:order-last': reverse }">
      <div class="mb-3 flex items-center gap-3">
        <span class="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary/10 font-semibold text-primary">
          {{ number }}
        </span>
        <h3 class="text-xl font-semibold text-highlighted">{{ title }}</h3>
      </div>
      <p class="text-muted">{{ description }}</p>
    </div>
    <!-- A picture of the screen, built from the real components. inert: it can't be clicked, typed
         into or focused, and screen readers skip it. -->
    <div inert>
      <slot />
    </div>
  </li>
</template>
