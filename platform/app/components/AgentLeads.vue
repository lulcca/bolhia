<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'

const props = defineProps<{ agentId: string }>()
const toast = useToast()

const { data: leads, status } = await useFetch(`/api/agents/${props.agentId}/leads`, {
  lazy: true,
  default: () => []
})

type Lead = (typeof leads.value)[number]

const columns: TableColumn<Lead>[] = [
  { accessorKey: 'name', header: 'Name' },
  { accessorKey: 'contact', header: 'Contact' },
  { accessorKey: 'question', header: 'Question' },
  { accessorKey: 'createdAt', header: 'Date' },
  { id: 'actions' }
]

// Pagination happens in the browser: the route returns every lead, the table shows 10 at a time.
const PAGE_SIZE = 10
const page = ref(1)
const pageCount = computed(() => Math.max(1, Math.ceil(leads.value.length / PAGE_SIZE)))
const pageLeads = computed(() => leads.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
// Deleting the last lead of the last page moves back one page instead of showing an empty one.
watch(pageCount, (count) => {
  if (page.value > count) page.value = count
})

const isEmail = (contact: string) => contact.includes('@')

// The table shows only the day to stay narrow; the full date and time show on hover.
const formatDay = (date: string) => new Date(date).toLocaleDateString('en-US', { dateStyle: 'medium' })
const formatDateTime = (date: string) =>
  new Date(date).toLocaleString('en-US', { dateStyle: 'medium', timeStyle: 'short' })

const leadToDelete = ref<Lead | null>(null)
const deleting = ref(false)

async function deleteLead() {
  const lead = leadToDelete.value
  if (!lead) return
  deleting.value = true
  try {
    await $fetch(`/api/agents/${props.agentId}/leads/${lead.id}`, { method: 'DELETE' })
    leads.value = leads.value.filter(item => item.id !== lead.id)
    toast.add({ title: 'Lead marked as done', color: 'success' })
    leadToDelete.value = null
  } catch (error) {
    toast.add({ title: "Couldn't update the lead", description: serverErrorMessage(error), color: 'error' })
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <UEmpty
    v-if="status === 'success' && !leads.length"
    icon="i-lucide-inbox"
    title="No leads yet"
    description="When the agent can't answer a question, it asks for the visitor's contact. Those contacts show up here."
  />
  <div v-else class="flex flex-col gap-4">
    <UTable :data="pageLeads" :columns="columns" :loading="status === 'pending'" class="w-full">
      <template #name-cell="{ row }">
        <span :class="{ 'text-muted': !row.original.name }">{{ row.original.name ?? '—' }}</span>
      </template>
      <template #contact-cell="{ row }">
        <ULink v-if="isEmail(row.original.contact)" :to="`mailto:${row.original.contact}`" external class="text-primary">
          {{ row.original.contact }}
        </ULink>
        <span v-else>{{ row.original.contact }}</span>
      </template>
      <template #question-cell="{ row }">
        <p class="whitespace-normal">{{ row.original.question }}</p>
      </template>
      <template #createdAt-cell="{ row }">
        <span class="text-muted whitespace-nowrap" :title="formatDateTime(row.original.createdAt)">
          {{ formatDay(row.original.createdAt) }}
        </span>
      </template>
      <template #actions-cell="{ row }">
        <!-- "Done" = the owner already got back to this visitor. It deletes the lead: no history kept for now. -->
        <UTooltip text="Mark as done">
          <UButton
            icon="i-lucide-circle-check"
            color="primary"
            variant="ghost"
            :aria-label="`Mark lead ${row.original.contact} as done`"
            @click="leadToDelete = row.original"
          />
        </UTooltip>
      </template>
    </UTable>

    <div v-if="pageCount > 1" class="flex justify-center">
      <UPagination v-model:page="page" :items-per-page="PAGE_SIZE" :total="leads.length" />
    </div>

    <UModal
      :open="!!leadToDelete"
      title="Mark this lead as done?"
      :description="`${leadToDelete?.contact} and their question will be removed from the list. This can't be undone.`"
      @update:open="open => { if (!open) leadToDelete = null }"
    >
      <template #footer>
        <div class="flex justify-end gap-3 w-full">
          <UButton color="neutral" variant="ghost" label="Cancel" @click="leadToDelete = null" />
          <UButton icon="i-lucide-circle-check" label="Mark as done" :loading="deleting" @click="deleteLead" />
        </div>
      </template>
    </UModal>
  </div>
</template>
