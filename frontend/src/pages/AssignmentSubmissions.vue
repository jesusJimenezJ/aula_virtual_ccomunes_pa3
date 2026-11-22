<template>
	<div class="assignment-submissions-view">
        <SubmissionsPage :config="config" :can-delete="canDelete">
		<template #cell="{ column, value }">
			<Badge
				v-if="column.key === 'status'"
				:theme="statusTheme(value as string)"
			>
				{{ column.key === 'status' ? statusLabel(value as string) : value }}
			</Badge>
			<div v-else>{{ value }}</div>
		</template>
	</SubmissionsPage>
        </div>
</template>

<script setup lang="ts">
import { Badge } from 'frappe-ui'
import type { BadgeProps } from 'frappe-ui'
import type dayjsType from 'dayjs'
import type {} from 'dayjs/plugin/relativeTime'
import { computed, inject, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import SubmissionsPage from '@/components/Submissions/SubmissionsPage.vue'
import type { ListRow, SessionUser, SubmissionsConfig } from '@/types'

const user = inject<SessionUser>('$user')!
const dayjs = inject<typeof dayjsType>('$dayjs')!
const router = useRouter()

onMounted(() => {
	if (!user.data?.is_instructor && !user.data?.is_moderator) {
		router.push({ name: 'Courses' })
		return
	}
})

// Course Creators (is_instructor) can read LMS Assignment Submission but not
// delete it, and DocPerm is the only gate.
const canDelete = computed<boolean>(() => Boolean(user.data?.is_moderator))

const statusTheme = (status: string): BadgeProps['theme'] => {
	if (status === 'Pass') return 'green'
	if (status === 'Not Graded') return 'blue'
	return 'red'
}

const statusLabel = (status: string): string => {
        const labels: Record<string, string> = {
                Pass: 'Aprobado',
                Fail: 'Desaprobado',
                'Not Graded': 'Sin calificar',
        }
        return labels[status] ?? status
}

const formatRelativeDate = (date: string): string => {
        const difference = dayjs(date).diff(dayjs(), 'second')
        const absolute = Math.abs(difference)

        let unit: Intl.RelativeTimeFormatUnit = 'second'
        let amount = difference

        if (absolute >= 31536000) {
                unit = 'year'
                amount = Math.round(difference / 31536000)
        } else if (absolute >= 2592000) {
                unit = 'month'
                amount = Math.round(difference / 2592000)
        } else if (absolute >= 86400) {
                unit = 'day'
                amount = Math.round(difference / 86400)
        } else if (absolute >= 3600) {
                unit = 'hour'
                amount = Math.round(difference / 3600)
        } else if (absolute >= 60) {
                unit = 'minute'
                amount = Math.round(difference / 60)
        }

        return new Intl.RelativeTimeFormat('es', {
                numeric: 'auto',
        }).format(amount, unit)
}

const config: SubmissionsConfig = {
	doctype: 'LMS Assignment Submission',
	fields: [
		'name',
		'assignment',
		'assignment_title',
		'member_name',
		'creation',
		'status',
	],
	orderBy: 'creation desc',
	columns: [
		{ label: 'Alumno', key: 'member_name', width: 1, icon: 'lucide-user' },
		{
			label: 'Tarea',
			key: 'assignment_title',
			width: 2,
			icon: 'lucide-clipboard-list',
		},
		{
			label: 'Fecha de entrega',
			key: 'creation',
			width: 1,
			align: 'left',
			icon: 'lucide-clock',
		},
		{
			label: 'Estado',
			key: 'status',
			width: 1,
			align: 'left',
			icon: 'lucide-check-circle',
		},
	],
	filters: [
		{
			key: 'assignment',
			doctype: 'LMS Assignment',
			placeholder: 'Filtrar por tarea',
		},
		{ key: 'member', doctype: 'User', placeholder: 'Filtrar por alumno' },
		{
			key: 'status',
			placeholder: 'Filtrar por estado',
			options: [
				{ label: '', value: '' },
				{ label: 'Aprobado', value: 'Pass' },
				{ label: 'Desaprobado', value: 'Fail' },
				{ label: 'Sin calificar', value: 'Not Graded' },
			],
		},
	],
	getRowRoute: (row: ListRow) => ({
		name: 'AssignmentSubmission',
		params: {
			assignmentID: String(row.assignment),
			submissionName: String(row.name),
		},
	}),
	parentCrumb: { label: __('Assignments'), route: { name: 'Assignments' } },
	scopeCrumb: {
		filterKey: 'assignment',
		doctype: 'LMS Assignment',
		titleField: 'title',
		route: (value: string) => ({
			name: 'AssignmentForm',
			params: { assignmentID: value },
		}),
	},
	title: 'Entregas',
	pageTitle: 'Entregas de tareas',
	emptyName: 'Entregas de tareas',
	emptyIcon: 'lucide-pencil',
	transform: (rows: ListRow[]) =>
		rows.map((row) => ({
			...row,
			creation: formatRelativeDate(row.creation as string),
		})),
}
</script>


<style scoped>
/* ASSIGNMENT-SUBMISSIONS-REFERENCE-V2 */

.assignment-submissions-view {
    --submissions-blue: #4B86C8;
    --submissions-border: #DCE6F1;
    --submissions-soft: #EAF3FF;
    --submissions-text: #17324D;
}

/* Encabezado real de Frappe UI */
.assignment-submissions-view :deep(.mb-2.grid.items-center.gap-4.rounded-4.bg-surface-gray-2) {
    background: var(--submissions-blue) !important;
    border: 1px solid var(--submissions-blue);
    border-radius: 9px !important;
    padding: 12px 14px !important;
    min-height: 46px;
    box-shadow: 0 2px 5px rgba(35, 85, 135, 0.12);
}

/* Títulos e iconos del encabezado */
.assignment-submissions-view :deep(.mb-2.grid.items-center.gap-4.rounded-4.bg-surface-gray-2 .text-ink-gray-5),
.assignment-submissions-view :deep(.mb-2.grid.items-center.gap-4.rounded-4.bg-surface-gray-2 svg) {
    color: #FFFFFF !important;
}

/* Contenedor de filas */
.assignment-submissions-view :deep(.h-full.overflow-y-auto) {
    background: #FFFFFF;
    border: 1px solid var(--submissions-border);
    border-radius: 9px;
    overflow-x: auto;
}

/* Filas */
.assignment-submissions-view :deep(.h-full.overflow-y-auto > .flex.flex-col) {
    background: #FFFFFF;
    transition: background-color 150ms ease;
}

/* Celdas y altura compacta */
.assignment-submissions-view :deep(.h-full.overflow-y-auto > .flex.flex-col > .grid) {
    min-height: 42px;
    padding-left: 14px !important;
    padding-right: 14px !important;
}

/* Separadores */
.assignment-submissions-view :deep(.h-full.overflow-y-auto .border-t) {
    border-color: var(--submissions-border) !important;
}

/* Texto */
.assignment-submissions-view :deep(.text-ink-gray-9),
.assignment-submissions-view :deep(.text-ink-gray-7) {
    color: var(--submissions-text);
}

/* Filtros y campos */
.assignment-submissions-view :deep(input),
.assignment-submissions-view :deep(select) {
    border-color: #B8D2EC !important;
    border-radius: 8px !important;
}

/* Tarjetas y superficies */
.assignment-submissions-view :deep(.bg-surface-gray-2) {
    color: var(--submissions-text);
}

/* Mantener los estados de aprobación diferenciados */
.assignment-submissions-view :deep(.badge) {
    border-radius: 20px;
}

/* ASSIGNMENT-SUBMISSIONS-REFERENCE-V2 */

/* ASSIGNMENT-SUBMISSIONS-BLUE-CONTROLS-V2 */

/* Controles secundarios */
.assignment-submissions-view :deep(.bg-surface-gray-2) {
  background-color: #EAF3FF !important;
}

.assignment-submissions-view :deep(button),
.assignment-submissions-view :deep([role="combobox"]) {
  border-color: #B8D2EF;
  color: #24547D;
}

/* Textos e iconos */
.assignment-submissions-view :deep(.text-ink-gray-5),
.assignment-submissions-view :deep(.text-ink-gray-6),
.assignment-submissions-view :deep(.text-ink-gray-7) {
  color: #24547D;
}

/* Hover de controles y opciones */
.assignment-submissions-view :deep([role="option"]:hover),
.assignment-submissions-view :deep([role="menuitem"]:hover) {
  background-color: #D6E9FF !important;
  color: #173F65 !important;
}

/* Opciones seleccionadas */
.assignment-submissions-view :deep([aria-selected="true"]),
.assignment-submissions-view :deep([data-state="checked"]) {
  background-color: #DCEBFA !important;
  color: #173F65 !important;
}

/* Bordes */
.assignment-submissions-view :deep(.border-outline-gray-1),
.assignment-submissions-view :deep(.border-outline-gray-2) {
  border-color: #DCE6F1 !important;
}

/* Paginación */
.assignment-submissions-view :deep(.bg-surface-gray-2 button),
.assignment-submissions-view :deep(.bg-surface-gray-2 [role="button"]) {
  color: #24547D !important;
}

/* Botón Limpiar */
.assignment-submissions-view :deep(button.text-ink-red-4) {
  background-color: #FFF0F0;
  border-color: #F5CACA;
  color: #C74747;
}

</style>
