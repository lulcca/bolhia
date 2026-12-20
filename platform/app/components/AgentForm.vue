<script setup lang="ts">
import type { FormSubmitEvent } from '@nuxt/ui'

const props = defineProps<{
  initial?: Partial<AgentData>
  submitLabel: string
  loading?: boolean
}>()

const emit = defineEmits<{ submit: [data: AgentData] }>()

const state = reactive<AgentInput>({
  name: props.initial?.name ?? '',
  instructions: props.initial?.instructions ?? '',
  documentation: props.initial?.documentation ?? '',
  allowedDomains: [...(props.initial?.allowedDomains ?? [])],
  modelProvider: 'openai',
  modelName: props.initial?.modelName ?? OPENAI_MODELS[0],
  monthlyTokenLimit: props.initial?.monthlyTokenLimit ?? 1_000_000,
  visitorMessagesPerMinute: props.initial?.visitorMessagesPerMinute ?? 10,
  status: props.initial?.status ?? 'active',
  color: props.initial?.color ?? '#ec4899'
})

const providerItems = MODEL_PROVIDERS.map(p => ({ label: p.label, value: p.value, disabled: !p.available }))
const modelItems = [...OPENAI_MODELS]

// Warn before leaving with unsaved edits (Back, Playground or any link). Submitting counts as saved.
let savedState = JSON.stringify(state)
onBeforeRouteLeave(() => {
  if (JSON.stringify(state) !== savedState && !window.confirm('You have unsaved changes. Leave anyway?')) {
    return false
  }
})

function onSubmit(event: FormSubmitEvent<AgentData>) {
  savedState = JSON.stringify(state)
  emit('submit', event.data)
}
</script>

<template>
  <UForm :schema="agentSchema" :state="state" class="flex flex-col gap-6" @submit="onSubmit">
    <UFormField label="Name" name="name" required>
      <UInput v-model="state.name" placeholder="Store support" class="w-full" />
    </UFormField>

    <UFormField
      label="Instructions"
      name="instructions"
      description="The agent's personality and tone. E.g.: be friendly and to the point."
    >
      <UTextarea v-model="state.instructions" :rows="3" autoresize class="w-full" />
    </UFormField>

    <UFormField
      label="Documentation"
      name="documentation"
      description="Paste everything the agent can use to answer. It won't answer anything outside of it."
    >
      <UTextarea v-model="state.documentation" :rows="12" class="w-full font-mono text-sm" />
    </UFormField>

    <UFormField
      label="Allowed domains"
      name="allowedDomains"
      description="Sites where the chat bubble can appear, e.g. mystore.com. Separate them with Enter or a comma. With no sites, it only shows in the Playground."
    >
      <!-- Turn typed text into a tag on blur, Tab, comma or paste, so a domain is never silently dropped -->
      <UInputTags
        v-model="state.allowedDomains"
        placeholder="mystore.com"
        add-on-blur
        add-on-tab
        add-on-paste
        delimiter=","
        class="w-full"
      />
    </UFormField>

    <UFormField
      label="Chat color"
      name="color"
      description="The color of the bubble and the chat. Match it to your site."
    >
      <UInput v-model="state.color" placeholder="#ec4899" class="w-40">
        <template #leading>
          <!-- The swatch opens a color picker; the field also takes a pasted hex code -->
          <UPopover>
            <button
              type="button"
              aria-label="Pick a color"
              class="size-5 rounded-full ring-1 ring-default"
              :style="{ backgroundColor: state.color }"
            />
            <template #content>
              <UColorPicker v-model="state.color" class="p-2" />
            </template>
          </UPopover>
        </template>
      </UInput>
    </UFormField>

    <div class="grid gap-6 sm:grid-cols-2">
      <UFormField label="Provider" name="modelProvider">
        <USelect v-model="state.modelProvider" :items="providerItems" class="w-full" />
      </UFormField>
      <UFormField label="Model" name="modelName">
        <USelect v-model="state.modelName" :items="modelItems" class="w-full" />
      </UFormField>
    </div>

    <div class="grid gap-6 sm:grid-cols-2">
      <UFormField label="Monthly token limit" name="monthlyTokenLimit">
        <UInputNumber v-model="state.monthlyTokenLimit" :min="1000" :step="100000" class="w-full" />
      </UFormField>
      <UFormField label="Messages per minute per visitor" name="visitorMessagesPerMinute">
        <UInputNumber v-model="state.visitorMessagesPerMinute" :min="1" :max="120" class="w-full" />
      </UFormField>
    </div>

    <div class="flex items-center justify-end gap-3">
      <slot name="actions" />
      <!-- Only on an existing agent: a new one starts active. Like every field, it applies on Save. -->
      <USwitch
        v-if="initial"
        :model-value="state.status === 'active'"
        :label="state.status === 'active' ? 'Active' : 'Paused'"
        class="mr-2"
        @update:model-value="active => (state.status = active ? 'active' : 'paused')"
      />
      <UButton type="submit" :label="submitLabel" :loading="loading" />
    </div>
  </UForm>
</template>
