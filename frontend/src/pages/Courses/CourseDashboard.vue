<template>
	<div class="course-dashboard p-5">
        <!-- CCOMUNES: Grupos vinculados a este curso -->
        <div class="mb-6 rounded-2xl border border-[#dfd5c7] bg-gradient-to-r from-[#f7f2eb] via-white to-[#eef6f0] p-5 shadow-sm">
            <div class="flex flex-wrap items-center justify-between gap-3">
                <div>
                    <h3 class="text-base font-bold text-[#116728]">Grupos vinculados a este curso</h3>
                    <p class="text-xs text-gray-600">Gestiona integrantes, asistencia y anuncios desde cada grupo asignado.</p>
                </div>
                <router-link
                    to="/batches"
                    class="inline-flex items-center gap-1.5 rounded-lg bg-[#116728] px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-[#0d5220]"
                >
                    Ver todos los grupos
                </router-link>
            </div>

            <div v-if="courseBatches.data?.length" class="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
                <div
                    v-for="b in courseBatches.data"
                    :key="b.name"
                    class="flex items-center justify-between rounded-xl border border-[#e5ddd0] bg-white px-4 py-3 shadow-xs"
                >
                    <div>
                        <div class="font-bold text-gray-900 text-sm">{{ b.title || b.name }}</div>
                        <div class="text-xs text-gray-500 mt-0.5">
                            {{ b.start_date }} — {{ b.end_date }} · {{ b.seat_count || '∞' }} plazas
                        </div>
                    </div>
                    <router-link
                        :to="`/batches/${b.name}#dashboard`"
                        class="rounded-lg border border-[#116728] px-3 py-1.5 text-xs font-semibold text-[#116728] hover:bg-[#116728] hover:text-white transition"
                    >
                        Gestionar integrantes →
                    </router-link>
                </div>
            </div>
            <div v-else class="mt-3 text-xs text-gray-500 italic">
                Aún no hay grupos vinculados directamente. Puedes vincular uno desde Grupos → [Nombre del grupo] → Configuración.
            </div>
        </div>
		<div
			class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5 mb-5 text-ink-gray-9"
		>
			<NumberChartGraph
				:title="__('Matriculados')"
				:value="formatAmount(course.data?.enrollments)"
			/>
			<NumberChartGraph
				:title="__('Tasa promedio de finalización')"
				:value="averageCompletionRate"
			/>
			<NumberChartGraph
				:title="__('Lecciones')"
				:value="course.data?.lessons"
			/>
		</div>
		<div
			v-if="showStudentsEmptyState"
			class="flex min-h-[30vh] sm:min-h-[70vh] flex-col items-center justify-center gap-3 px-4 text-center"
		>
			<span class="lucide-users size-7.5 text-ink-gray-5" />
			<div class="flex flex-col items-center gap-1">
				<span class="text-lg-medium text-ink-gray-8">
					{{ __('Aún no hay estudiantes matriculados') }}
				</span>
				<span class="text-p-base text-ink-gray-6">
					{{ __('Matricula estudiantes para ver su progreso aquí') }}
				</span>
			</div>
		</div>
		<div
			v-else
			class="grid grid-cols-1 lg:grid-cols-[2fr_1fr] gap-5 items-start"
		>
			<div class="border rounded-6 py-3 px-4">
				<div class="flex items-center justify-between mb-3">
					<div class="text-lg-semibold text-ink-gray-9">
						{{ __('Estudiantes') }}
					</div>
					<div class="flex items-center gap-x-2">
						<FormControl
							v-model="searchFilter"
							:placeholder="__('Buscar')"
							:aria-label="__('Buscar estudiantes')"
							type="text"
						>
							<template #prefix>
								<span class="lucide-search size-4 text-ink-gray-5" />
							</template>
						</FormControl>
					</div>
				</div>
				<div class="sm:max-h-[63vh] sm:overflow-y-auto">
					<ResponsiveListView
						v-if="progressList.loading || progressList.data?.length"
						:columns="progressColumns"
						:rows="progressList.data || []"
						row-key="name"
						:options="studentListOptions"
					>
						<template #cell="{ column, row, value }">
							<span
								v-if="column.key === 'member_name'"
								class="flex items-center gap-2"
							>
								<Avatar
									:image="row.member_image as string"
									:label="String(value)"
									size="sm"
								/>
								<span class="min-w-0 truncate">{{ value }}</span>
							</span>
							<span
								v-else-if="column.key === 'progress'"
								class="flex items-center gap-2"
							>
								<ProgressBar
									:progress="Math.ceil(Number(value))"
									class="!mx-0 min-w-0 flex-1"
								/>
								<span class="text-xs shrink-0">
									{{ Math.ceil(Number(value)) }}%
								</span>
							</span>
							<span v-else-if="column.key === 'creation'">
								{{ dayjs(value as string).format('DD MMM YYYY') }}
							</span>
							<span v-else>{{ value }}</span>
						</template>
					</ResponsiveListView>
					<div v-else class="min-h-[200px]">
						<EmptyStateLayout
							name="Students"
							icon="lucide-users"
							:title="__('No hay estudiantes que coincidan con la búsqueda')"
							:description="__('Prueba con otro nombre')"
						/>
					</div>
					<div
						v-if="progressList.data && progressList.hasNextPage"
						class="flex justify-center my-3"
					>
						<Button @click="progressList.next()">
							{{ __('Cargar más') }}
						</Button>
					</div>
				</div>
			</div>
			<div class="space-y-5">
				<div
					v-if="chartDetails.data?.average_progress > 0"
					ref="progressSummary"
					class="border rounded-6 p-4"
				>
					<div class="text-ink-gray-6 mb-4">
						{{ __('Resumen del progreso') }}
					</div>
					<div
						class="grid grid-cols-1 sm:grid-cols-[2fr_1fr] gap-4 items-center justify-between text-ink-gray-9"
					>
						<ul class="flex flex-col space-y-4 flex-1 text-sm list-none">
							<li
								class="flex items-center text-ink-gray-7"
								v-for="row in chartDetails.data?.progress_distribution"
								:key="row.name"
							>
								<div
									class="size-2 rounded-4"
									:style="{ backgroundColor: progressColor(row.name) }"
								></div>
								<Tooltip :text="row.name.split('(')[1].replace(')', '')">
									<div class="ms-2">
										{{ progressLabel(row.name) }}
									</div>
								</Tooltip>
								<Tooltip :text="String(row.value)">
									<div class="ms-auto">
										{{
											course.data?.enrollments
												? Math.round(
														(row.value / course.data.enrollments) * 100
												  )
												: 0
										}}%
									</div>
								</Tooltip>
							</li>
						</ul>
						<ProgressRing class="w-40 h-20" :slices="progressSlices" />
					</div>
				</div>
				<div
					v-if="lessonProgress.data?.length"
					class="border rounded-6 pt-4 px-4"
				>
					<div class="flex items-center justify-between mb-4">
						<div class="text-ink-gray-6">
							{{ __('Finalización de lecciones') }}
						</div>
						<Select
							:options="lessonProgressSortingOptions"
							@update:modelValue="
								(value: SelectOptionValue | null) =>
									value != null && updateLessonProgress(String(value))
							"
							:placeholder="__('Ordenar por')"
							:aria-label="__('Ordenar por')"
							class="!w-32"
						/>
					</div>
					<ul
						class="divide-y sm:max-h-[40vh] divide-outline-elevation-2 text-ink-gray-7 sm:overflow-y-auto list-none"
					>
						<li
							v-for="progress in lessonProgress.data"
							:key="`${progress.chapter_idx}-${progress.idx}`"
							class="flex justify-between text-sm py-2 my-1 text-ink-gray-9"
						>
							<div class="">
								<span class="me-3 text-xs">
									{{ progress.chapter_idx }}.{{ progress.idx }}
								</span>
								<span>
									{{ progress.title }}
								</span>
							</div>
							<Tooltip :text="String(progress.completion_count)">
								<div>
									{{
										course.data?.enrollments
											? Math.ceil(
													(progress.completion_count /
														course.data.enrollments) *
														100
											  )
											: 0
									}}%
								</div>
							</Tooltip>
						</li>
					</ul>
				</div>
			</div>
		</div>
	</div>
	<StudentCourseProgress
		v-if="showProgressModal"
		v-model="showProgressModal"
		:course="course"
		:student="currentStudent"
		:lessons="lessonProgress"
	/>
</template>
<script setup lang="ts">
import {
	Avatar,
	Button,
	createListResource,
	createResource,
	FormControl,
	Tooltip,
} from 'frappe-ui'
import type { SelectOptionValue } from 'frappe-ui'
import {
	registerChartModules,
	useChart,
	useChartTokens,
} from 'frappe-ui/charts'
import { PieChart } from 'echarts/charts'
import Select from '@/components/Controls/Select.vue'
import { computed, defineComponent, h, inject, ref, watch } from 'vue'
import type { PropType } from 'vue'
import type dayjsType from 'dayjs'
import { formatAmount } from '@/utils'
import EmptyStateLayout from '@/components/Layouts/EmptyStateLayout.vue'
import NumberChartGraph from '@/components/NumberChartGraph.vue'
import ProgressBar from '@/components/ProgressBar.vue'
import ResponsiveListView from '@/components/ResponsiveListView.vue'
import StudentCourseProgress from '@/pages/Courses/StudentCourseProgress.vue'

import type {
	CourseDetails,
	ListColumn,
	ListRow,
	ListViewOptions,
	Resource,
} from '@/types'

const props = defineProps<{
	course: Resource<CourseDetails | null>
}>()

const dayjs = inject<typeof dayjsType>('$dayjs')!
const searchFilter = ref<string | null>(null)

const showProgressModal = ref<boolean>(false)
const currentStudent = ref<Record<string, unknown> | null>(null)
type Filters = {
	course: string | undefined
	member_name?: string[]
}

const chartDetails = createResource({
	url: 'lms.lms.api.get_course_progress_distribution',
	makeParams() {
		return {
			course: props.course.data?.name,
		}
	},
	auto: true,
})

const progressList = createListResource({
	doctype: 'LMS Enrollment',
	filters: {
		course: props.course.data?.name,
	},
	fields: [
		'name',
		'member',
		'member_name',
		'member_image',
		'member_username',
		'progress',
		'creation',
	],
	pageLength: 100,
	auto: true,
	// Also how CourseEnrollmentForm reaches this list through
	// getCachedListResource after enrolling someone — it is a route of its own
	// now, so it has no way in through props.
	cache: ['courseProgress', props.course.data?.name],
})

const lessonProgress = createResource({
	url: 'lms.lms.api.get_lesson_completion_stats',
	params: {
		course: props.course.data?.name,
	},
	auto: true,
})

const updateLessonProgress = (value: string) => {
	if (value == 'completion_rate') {
		lessonProgress.data?.sort((a: any, b: any) => {
			const rateA = a.completion_count / (props.course.data?.enrollments || 1)
			const rateB = b.completion_count / (props.course.data?.enrollments || 1)
			return rateB - rateA
		})
	} else if (value == 'index') {
		lessonProgress.data?.sort((a: any, b: any) => {
			return a.chapter_idx - b.chapter_idx || a.idx - b.idx
		})
	}
}

watch([searchFilter], () => {
	let filters: Filters = {
		course: props.course.data?.name,
	}

	if (searchFilter.value) {
		filters.member_name = ['like', `%${searchFilter.value}%`]
	}

	progressList.update({
		filters: filters,
	})
	progressList.reload()
})

const averageCompletionRate = computed(() => {
	let value = Math.ceil(chartDetails.data?.average_progress) || 0
	return value + '%'
})

const showStudentsEmptyState = computed(
	() =>
		!progressList.loading && !progressList.data?.length && !searchFilter.value
)

type ProgressRow = { name: string; value: number }
type ProgressSlice = ProgressRow & { itemStyle: { color: string } }

const PROGRESS_CATEGORICAL_SLOT = { red: 8, amber: 6, blue: 0, green: 2 }

registerChartModules([PieChart])

const progressSummary = ref<HTMLElement>()
const { tokens: chartTokens } = useChartTokens(progressSummary)

const progressHue = (name: string): keyof typeof PROGRESS_CATEGORICAL_SLOT => {
	if (name.startsWith('Just')) return 'red'
	if (name.startsWith('In')) return 'amber'
	if (name.startsWith('Adv')) return 'blue'
	return 'green'
}

const progressColor = (name: string) => {
	const slot = PROGRESS_CATEGORICAL_SLOT[progressHue(name)]
	return chartTokens.value.categorical[slot]
}

const progressLabel = (name: string) => {
        const base = name.split('(')[0].trim()
        if (base.startsWith('Just')) return 'Recién iniciado'
        if (base.startsWith('In')) return 'En progreso'
        if (base.startsWith('Adv')) return 'Avanzado'
        if (base.startsWith('Comp')) return 'Completado'
        return base
}

const progressSlices = computed<ProgressSlice[]>(() => {
	const rows = (chartDetails.data?.progress_distribution || []) as ProgressRow[]
	return rows.map((row) => ({
		...row,
		itemStyle: { color: progressColor(row.name) },
	}))
})

const ProgressRing = defineComponent({
	props: {
		slices: { type: Array as PropType<ProgressSlice[]>, required: true },
	},
	setup(ringProps) {
		const plot = ref<HTMLElement>()
		useChart({
			container: plot,
			option: () => ({
				series: [
					{
						type: 'pie',
						radius: ['50%', '70%'],
						center: ['50%', '50%'],
						label: { show: false },
						labelLine: { show: false },
						emphasis: { label: { show: false }, scale: false },
						data: ringProps.slices,
					},
				],
			}),
		})
		return () => h('div', { ref: plot })
	},
})

const progressColumns = computed<ListColumn[]>(() => {
	return [
		{
			label: __('Nombre'),
			key: 'member_name',
			width: '40%',
		},
		{
			label: __('Progreso'),
			key: 'progress',
			width: '30%',
		},
		{
			label: __('Fecha de matrícula'),
			key: 'creation',
			align: 'left',
		},
	]
})

const studentListOptions: ListViewOptions = {
	selectable: false,
	showTooltip: false,
	onRowClick: (row: ListRow) => {
		currentStudent.value = row
		showProgressModal.value = true
	},
}

const lessonProgressSortingOptions = [
	{
		label: __('Número de lección'),
		value: 'index',
		onClick() {
			updateLessonProgress('index')
		},
	},
	{
		label: __('Tasa de finalización'),
		value: 'completion_rate',
		onClick() {
			updateLessonProgress('completion_rate')
		},
	},
]
const courseBatches = createResource({
    url: 'frappe.client.get_list',
    params: {
        doctype: 'LMS Batch',
        fields: ['name', 'title', 'start_date', 'end_date', 'seat_count'],
        filters: [['Batch Course', 'course', '=', props.course?.data?.name]],
    },
    auto: true,
})
</script>

<style scoped>
/* Tarjetas de resumen: acento azul a la izquierda */
.course-dashboard > .grid:first-child > * {
        border: 1px solid #BFDBFE;
        border-left: 4px solid #0878D1;
        border-radius: 1rem;
        background: #FFFFFF;
        box-shadow: 0 4px 16px rgb(8 120 209 / 7%);
}

/* Paneles (Estudiantes, Resumen del progreso, Finalización de lecciones) */
.course-dashboard .border.rounded-6 {
        border: 1px solid #BFDBFE;
        border-radius: 1rem;
        background: #FFFFFF;
        box-shadow: 0 4px 16px rgb(8 120 209 / 7%);
}

/* Títulos de panel */
.course-dashboard .text-lg-semibold {
        color: #0F2744;
        font-weight: 800;
}

/* Finalización de lecciones: filas con hover azul suave */
.course-dashboard ul.divide-y > li {
        border-radius: 0.5rem;
        padding-inline: 0.5rem;
        transition: background 0.2s ease;
}
.course-dashboard ul.divide-y > li:hover {
        background: #EFF6FF;
}

/* AZUL TENUE: reemplaza los grises por azul suave */
.course-dashboard :deep(.bg-surface-gray-2),
.course-dashboard :deep(.bg-surface-gray-3) {
        background-color: #EAF3FF;
}
.course-dashboard :deep(.bg-surface-gray-2:hover),
.course-dashboard :deep(.bg-surface-gray-3:hover) {
        background-color: #DCEBFE;
}
.course-dashboard :deep(input),
.course-dashboard :deep(select) {
        background-color: #EAF3FF;
}
.course-dashboard :deep(input:focus),
.course-dashboard :deep(select:focus) {
        border-color: #0878D1;
        box-shadow: 0 0 0 2px rgb(8 120 209 / 15%);
}
</style>

