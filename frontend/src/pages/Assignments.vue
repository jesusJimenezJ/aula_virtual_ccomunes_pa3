<template>
	<div class="assignments-blue-view">
        <ListPage
		:breadcrumbs="breadcrumbs"
		:title="__('{0} Assignments').format(totalAssignments.data || 0)"
		layout="list"
		:columns="assignmentColumns"
		:rows="assignments.data || []"
		:list-options="listOptions"
		:total-count="totalAssignments.data ?? 0"
		:loading="assignments.list.loading"
		:has-next-page="assignments.hasNextPage"
		v-model:page-length="pageLength"
		empty-name="Assignments"
		empty-icon="lucide-clipboard-list"
		@load-more="assignments.next()"
	>
		<template #actions>
			<HeaderButton
				:route="{ name: 'AssignmentSubmissions' }"
				:label="__('Submissions')"
				icon="lucide-clipboard-list"
                                class="assignments-submissions-button"
			/>
			<Button
				v-if="!readOnlyMode"
				variant="solid"
                                class="assignments-create-button"
				@click="openAssignmentForm('new')"
			>
				<template #prefix>
					<span class="lucide-plus size-4" />
				</template>
				{{ __('Create') }}
			</Button>
		</template>

		<template #filters>
			<FormControl
				type="text"
				v-model="titleFilter"
				:placeholder="__('Search')"
				:aria-label="__('Search')"
			>
				<template #prefix>
					<span class="lucide-search size-4 text-ink-gray-5" />
				</template>
			</FormControl>
			<Select
				v-model="typeFilter"
				:options="assignmentTypes"
				:placeholder="__('Type')"
				:aria-label="__('Type')"
			/>
		</template>

		<template #cell="{ column, value }">
			<div v-if="column.key == 'modified'" class="text-sm text-ink-gray-6">
				{{ value }}
			</div>
			<div v-else>{{ value }}</div>
		</template>

		<template #selection-actions="{ unselectAll, selectAll, allRowsSelected, selections }">
                        <Button
                                variant="ghost"
                                class="assignments-select-all-button"
                                :disabled="allRowsSelected"
                                @click="selectAll"
                        >
                                Seleccionar todo
                        </Button>
                        <Button
                                variant="ghost"
                                class="assignments-delete-button"
                                :label="__('Delete')"
                                @click="deleteAssignment(selections, unselectAll)"
                        >
                                <template #icon>
                                        <span class="lucide-trash-2 size-4" aria-hidden="true" />
                                </template>
                        </Button>
                </template>
	</ListPage>
        </div>

	<router-view @created="onAssignmentCreated" />
</template>
<script setup>
import {
	Button,
	createListResource,
	createResource,
	FormControl,
	toast,
	usePageMeta,
} from 'frappe-ui'
import ListPage from '@/components/Layouts/pages/ListPage.vue'
import HeaderButton from '@/components/HeaderButton.vue'
import Select from '@/components/Controls/Select.vue'
import { computed, inject, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { sessionStore } from '../stores/session'
import { openFormRoute } from '@/composables/useFormRoute'

const user = inject('$user')
const dayjs = inject('$dayjs')
const titleFilter = ref('')
const typeFilter = ref('')
const { brand } = sessionStore()
const router = useRouter()
const readOnlyMode = window.read_only_mode

onMounted(() => {
	if (!user.data?.is_moderator && !user.data?.is_instructor) {
		router.push({ name: 'Courses' })
		return
	}
	titleFilter.value = router.currentRoute.value.query.title
	typeFilter.value = router.currentRoute.value.query.type
})

// openFormRoute rather than a bare router.push: it stamps the history entry so
// the form's own Back/Escape pops it instead of replacing the list.
const openAssignmentForm = (assignmentID) => {
	// The create form is its own paramless route, so `new` cannot be carried
	// as an assignmentID the way it used to be.
	openFormRoute(
		router,
		assignmentID === 'new'
			? { name: 'NewAssignment' }
			: { name: 'AssignmentForm', params: { assignmentID } }
	)
}

// The form does not share this page's list resource — see the comment in
// AssignmentForm.vue — so a created assignment reaches the list only through
// this handler.
const onAssignmentCreated = () => {
	reloadAssignments()
	// The header count is its own resource and nothing else refetches it, so
	// without this a created assignment left "N Assignments" stale until the
	// next filter change.
	totalAssignments.reload()
}

watch([titleFilter, typeFilter], () => {
	router.push({
		query: {
			title: titleFilter.value,
			type: typeFilter.value,
		},
	})
	reloadAssignments()
	totalAssignments.update({
		filters: assignmentFilter.value,
	})
	totalAssignments.reload()
})

const reloadAssignments = () => {
	assignments.update({
		filters: assignmentFilter.value,
	})
	assignments.reload()
}

const assignmentFilter = computed(() => {
	let filters = {}
	if (titleFilter.value) {
		filters.title = ['like', `%${titleFilter.value}%`]
	}
	if (typeFilter.value && typeFilter.value.trim() !== '') {
		filters.type = typeFilter.value
	}
	return filters
})

const assignments = createListResource({
	doctype: 'LMS Assignment',
	fields: ['name', 'title', 'type', 'modified', 'question', 'course'],
	orderBy: 'modified desc',
	cache: ['assignments'],
	pageLength: 24,
	transform(data) {
		return data.map((row) => {
			return {
				...row,
				modified: dayjs(row.modified).format('DD MMM YYYY'),
			}
		})
	},
})

const pageLength = computed({
	get: () => assignments.pageLength,
	set: (value) => {
		// reload() ignores a new pageLength while start > 0: it refetches the
		// already loaded rows instead, so paging must be reset for it to apply.
		assignments.update({ pageLength: value, start: 0 })
		assignments.reload()
	},
})

const listOptions = computed(() => ({
        selectionText: (count) =>
                count === 1
                        ? '1 fila seleccionada'
                        : `${count} filas seleccionadas`,

	showTooltip: false,
	selectable: true,
	onRowClick: (row) => {
		if (readOnlyMode) return
		openAssignmentForm(row.name)
	},
}))

const totalAssignments = createResource({
	url: 'frappe.client.get_count',
	params: {
		doctype: 'LMS Assignment',
		filters: assignmentFilter.value,
	},
	auto: true,
	cache: ['assignments_count', user.data?.name],
	onError(err) {
		toast.error(err.messages?.[0] || err)
		console.error(err)
	},
})

const assignmentColumns = computed(() => {
	return [
		{
			label: __('Title'),
			key: 'title',
			width: 1,
			icon: 'lucide-file-text',
		},
		{
			label: __('Type'),
			key: 'type',
			width: 1,
			align: 'left',
			icon: 'lucide-tag',
		},
		{
			label: __('Updated On'),
			key: 'modified',
			width: 1,
			align: 'left',
			icon: 'lucide-clock',
		},
	]
})

const assignmentTypes = computed(() => {
	let types = [' ', 'Document', 'Image', 'PDF', 'URL', 'Text']
	return types.map((type) => {
		return {
			label: __(type),
			value: type,
		}
	})
})

const deleteAssignment = (selections, unselectAll) => {
	Array.from(selections).forEach(async (assignmentName) => {
		await assignments.delete.submit(assignmentName)
	})
	unselectAll()
	toast.success(__('Assignments deleted successfully'))
}

const breadcrumbs = computed(() => [
	{
		label: __('Assignments'),
		route: { name: 'Assignments' },
	},
])

usePageMeta(() => {
	return {
		title: __('Assignments'),
		icon: brand.favicon,
	}
})
</script>




<style>
/* ASSIGNMENTS-BLUE-UI-V2 */

/* Fondo de la zona de trabajo */
.assignments-blue-view {
    background: #F8FBFF;
}

/* Encabezado de columnas */
.assignments-blue-view .mb-2.grid.items-center.gap-4.rounded-4.bg-surface-gray-2 {
    background: #4B86C8 !important;
    border: 1px solid #3E78BA !important;
    border-radius: 9px !important;
    box-shadow: 0 3px 7px rgba(36, 84, 125, .13);
    min-height: 42px;
}

.assignments-blue-view .mb-2.grid.items-center.gap-4.rounded-4.bg-surface-gray-2,
.assignments-blue-view .mb-2.grid.items-center.gap-4.rounded-4.bg-surface-gray-2 * {
    color: #FFFFFF !important;
}

/* Superficie de las filas */
.assignments-blue-view .h-full.overflow-y-auto {
    background: #FFFFFF !important;
    border: 1px solid #DCE6F1;
    border-radius: 9px;
    box-shadow: 0 3px 8px rgba(36, 84, 125, .08);
}

.assignments-blue-view .h-full.overflow-y-auto .grid.items-center {
    background-color: #FFFFFF;
}

.assignments-blue-view .h-full.overflow-y-auto .grid.items-center:hover {
    background-color: #F1F7FF !important;
}

/* Separadores */
.assignments-blue-view .border-outline-gray-1,
.assignments-blue-view .border-outline-gray-2 {
    border-color: #DCE6F1 !important;
}

/* Buscador y filtros */
.assignments-blue-view input:not([type="checkbox"]),
.assignments-blue-view [role="combobox"] {
    background-color: #EAF3FF !important;
    border: 1px solid #B8D2EF !important;
    border-radius: 9px !important;
    color: #24547D !important;
}

.assignments-blue-view input::placeholder {
    color: #6485A5 !important;
}

/* Fondos secundarios grises */
.assignments-blue-view .bg-surface-gray-2 {
    background-color: #EAF3FF !important;
}

.assignments-blue-view .hover\:bg-surface-gray-2:hover,
.assignments-blue-view .hover\:bg-surface-gray-3:hover {
    background-color: #D6E9FF !important;
}

/* Textos e iconos */
.assignments-blue-view .text-ink-gray-5,
.assignments-blue-view .text-ink-gray-6,
.assignments-blue-view .text-ink-gray-7 {
    color: #426B91 !important;
}

/* Checkboxes */
.assignments-blue-view input[type="checkbox"] {
    accent-color: #347CC1;
}

/* Botón Crear */
.assignments-blue-view button.bg-surface-gray-9,
.assignments-blue-view button[class*="bg-ink-gray"] {
    background-color: #1456A8 !important;
    border-color: #1456A8 !important;
    color: #FFFFFF !important;
}

/* Paginación */
.assignments-blue-view .border-t.px-5.py-2 {
    background: #FFFFFF !important;
    border-color: #DCE6F1 !important;
}

.assignments-blue-view .border-t.px-5.py-2 button {
    background: #EAF3FF !important;
    border: 1px solid #DCE6F1 !important;
    border-radius: 7px !important;
    color: #24547D !important;
}

.assignments-blue-view .border-t.px-5.py-2 button:hover {
    background: #D6E9FF !important;
}
</style>


<style scoped>
/* ASSIGNMENTS-BLUE-UI-V3 */

.assignments-blue-view :deep(.assignments-submissions-button) {
        background: #EAF3FF !important;
        color: #24547D !important;
        border: 1px solid #B8D2EF !important;
        border-radius: 8px !important;
}

.assignments-blue-view :deep(.assignments-submissions-button:hover) {
        background: #D6E9FF !important;
}

.assignments-blue-view :deep(.assignments-create-button) {
        background: #1456A8 !important;
        color: #FFFFFF !important;
        border: 1px solid #1456A8 !important;
        border-radius: 8px !important;
}

.assignments-blue-view :deep(.assignments-create-button:hover) {
        background: #0F478E !important;
}

.assignments-blue-view :deep(.assignments-select-all-button) {
        background: #EAF3FF !important;
        color: #24547D !important;
        border: 1px solid #B8D2EF !important;
        border-radius: 7px !important;
}

/* Oculta solo el botón inglés predeterminado de este banner */
.assignments-blue-view :deep(.absolute.inset-x-0.bottom-6 button:not(.assignments-select-all-button):not(.assignments-delete-button)) {
        display: none !important;
}

.assignments-blue-view :deep(.assignments-delete-button) {
        background: #FFF0F0 !important;
        color: #C74747 !important;
        border: 1px solid #F5CACA !important;
        border-radius: 7px !important;
    margin-inline-start: 8px !important;
    }
</style>
