<template>
	<div class="space-y-5">
		<div class="flex flex-wrap items-start justify-between gap-3">
			<div>
				<h2 class="text-xl font-semibold text-ink-gray-9">
					{{ __('Libreta de notas') }}
				</h2>
				<p class="mt-1 text-sm text-ink-gray-6">
					{{ __('Calificaciones de los estudiantes matriculados directamente en este curso.') }}
				</p>
			</div>

			<Button
				appearance="secondary"
				:loading="gradebook.loading"
				@click="gradebook.reload()"
			>
				{{ __('Actualizar') }}
			</Button>
		</div>

		<div
			v-if="gradebook.loading && !gradebook.data"
			class="flex justify-center py-12"
		>
			<LoadingIndicator class="size-5" />
		</div>

		<div
			v-else-if="gradebook.error"
			class="rounded-5 border p-6 text-center"
		>
			<p class="text-sm text-ink-gray-6">
				{{ __('No se pudo cargar la libreta de notas.') }}
			</p>
			<Button class="mt-3" @click="gradebook.reload()">
				{{ __('Reintentar') }}
			</Button>
		</div>

		<div
			v-else-if="!gradebook.data?.students?.length"
			class="rounded-5 border p-8 text-center"
		>
			<div class="font-medium text-ink-gray-9">
				{{ __('No hay estudiantes matriculados en este curso.') }}
			</div>
			<p class="mt-2 text-sm text-ink-gray-6">
				{{ __('Los estudiantes aparecerán aquí cuando tengan una matrícula directa en el curso.') }}
			</p>
		</div>

		<template v-else>
			<div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
				<div class="rounded-5 border p-4">
					<div class="text-sm text-ink-gray-6">
						{{ __('Estudiantes') }}
					</div>
					<div class="mt-1 text-2xl font-semibold text-ink-gray-9">
						{{ gradebook.data.students.length }}
					</div>
				</div>

				<div class="rounded-5 border p-4">
					<div class="text-sm text-ink-gray-6">
						{{ __('Cuestionarios') }}
					</div>
					<div class="mt-1 text-2xl font-semibold text-ink-gray-9">
						{{ assessmentCount('LMS Quiz') }}
					</div>
				</div>

				<div class="rounded-5 border p-4">
					<div class="text-sm text-ink-gray-6">
						{{ __('Tareas calificables') }}
					</div>
					<div class="mt-1 text-2xl font-semibold text-ink-gray-9">
						{{ assessmentCount('LMS Assignment') }}
					</div>
				</div>
			</div>

			<div class="flex flex-wrap gap-3 text-xs text-ink-gray-6">
				<span>
					{{ __('Cuestionarios: 50%') }}
				</span>
				<span>
					{{ __('Tareas: 50%') }}
				</span>
				<span>
					{{ __('Escala: 0 a 20') }}
				</span>
				<span>
					{{ __('Ejercicios de programación: no afectan el promedio') }}
				</span>
			</div>

			<div
				v-if="!gradebook.data.assessments?.length"
				class="rounded-5 border p-5 text-center text-sm text-ink-gray-6"
			>
				{{ __('Este curso todavía no tiene evaluaciones registradas en sus lecciones.') }}
			</div>

			<div v-else class="overflow-hidden rounded-5 border">
				<div class="overflow-x-auto">
					<table class="w-max min-w-full border-separate border-spacing-0 text-sm">
						<thead>
							<tr class="bg-surface-gray-1">
								<th
									class="sticky left-0 z-20 w-64 min-w-[16rem] max-w-[16rem] border-b bg-surface-gray-1 px-4 py-3 text-left font-semibold text-ink-gray-8"
								>
									{{ __('Estudiante') }}
								</th>

								<th
									v-for="assessment in gradebook.data.assessments"
									:key="assessment.id"
									class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center font-semibold text-ink-gray-8 break-words"
								>
									<div>{{ assessment.title }}</div>
									<div class="mt-1 text-xs font-normal text-ink-gray-6">
										{{ assessmentTypeLabel(assessment.type) }}
									</div>
								</th>

								<th
									class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center font-semibold text-ink-gray-8 break-words"
								>
									{{ __('Prom. cuestionarios') }}
								</th>

								<th
									class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center font-semibold text-ink-gray-8 break-words"
								>
									{{ __('Prom. tareas') }}
								</th>

								<th
									class="w-36 min-w-[9rem] max-w-[9rem] border-b bg-surface-gray-1 px-3 py-3 text-center font-semibold text-ink-gray-8 break-words"
								>
									{{ __('Promedio final') }}
								</th>
							</tr>
						</thead>

						<tbody>
							<tr
								v-for="student in gradebook.data.students"
								:key="student.member"
								class="hover:bg-surface-gray-1"
							>
								<td
									class="sticky left-0 z-10 w-64 min-w-[16rem] max-w-[16rem] border-b bg-surface-base px-4 py-3"
								>
									<div class="flex min-w-44 items-center gap-2">
										<img
											v-if="student.member_image"
											:src="safeUrl(student.member_image)"
											:alt="student.member_name"
											class="size-8 rounded-full object-cover"
										/>
										<div
											v-else
											class="flex size-8 shrink-0 items-center justify-center rounded-full bg-surface-gray-2 text-xs font-semibold text-ink-gray-7"
										>
											{{ initials(student.member_name) }}
										</div>

										<div class="min-w-0">
											<div class="truncate font-medium text-ink-gray-9">
												{{ student.member_name }}
											</div>
											<div class="truncate text-xs text-ink-gray-6">
												{{ student.member }}
											</div>
										</div>
									</div>
								</td>

								<td
									v-for="assessment in gradebook.data.assessments"
									:key="assessment.id"
									class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center whitespace-nowrap"
								>
									<template
										v-if="assessment.type === 'LMS Programming Exercise'"
									>
										<span
											class="font-medium"
											:class="programmingStatusClass(
												getGrade(student, assessment.id)?.status
											)"
										>
											{{ programmingStatusLabel(
												getGrade(student, assessment.id)?.status
											) }}
										</span>
									</template>

									<template v-else>
        <button
                v-if="
                        assessment.type === 'LMS Assignment' &&
                        getGrade(student, assessment.id)?.submission
                "
                type="button"
                class="cursor-pointer rounded px-2 py-1 transition-colors hover:bg-surface-gray-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-blue-3"
                :aria-label="__('Revisar entrega')"
                @click="openAssignmentSubmission(assessment, student)"
        >
                <span
                        v-if="
                                getGrade(student, assessment.id)?.grade !== null &&
                                getGrade(student, assessment.id)?.grade !== undefined
                        "
                        class="font-semibold text-ink-gray-9"
                >
                        {{ formatGrade(getGrade(student, assessment.id)?.grade) }}/20
                </span>

                <span
                        v-else
                        class="text-xs font-medium text-ink-gray-6 underline decoration-dotted underline-offset-4"
                >
                        {{ gradeStatusLabel(getGrade(student, assessment.id)) }}
                </span>
        </button>

        <template v-else>
                <div
                        v-if="
                                getGrade(student, assessment.id)?.grade !== null &&
                                getGrade(student, assessment.id)?.grade !== undefined
                        "
                        class="font-semibold text-ink-gray-9"
                >
                        {{ formatGrade(getGrade(student, assessment.id)?.grade) }}/20
                </div>

                <div v-else class="text-xs text-ink-gray-6">
                        {{ gradeStatusLabel(getGrade(student, assessment.id)) }}
                </div>
        </template>
</template>
								</td>

								<td class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center whitespace-nowrap">
									<span
										v-if="student.quiz_average !== null &&
											student.quiz_average !== undefined"
										class="font-medium text-ink-gray-9"
									>
										{{ formatGrade(student.quiz_average) }}/20
									</span>
									<span v-else class="text-xs text-ink-gray-6">
										{{ __('Pendiente') }}
									</span>
								</td>

								<td class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center whitespace-nowrap">
									<span
										v-if="student.assignment_average !== null &&
											student.assignment_average !== undefined"
										class="font-medium text-ink-gray-9"
									>
										{{ formatGrade(student.assignment_average) }}/20
									</span>
									<span v-else class="text-xs text-ink-gray-6">
										{{ __('Pendiente') }}
									</span>
								</td>

								<td
									class="w-36 min-w-[9rem] max-w-[9rem] border-b bg-surface-base px-3 py-3 text-center whitespace-nowrap"
								>
									<span
										v-if="student.average !== null &&
											student.average !== undefined"
										class="font-bold text-ink-gray-9"
									>
										{{ formatGrade(student.average) }}/20
									</span>
									<span
										v-else
										class="text-xs font-medium text-ink-gray-6"
									>
										{{ __('Pendiente') }}
									</span>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
			</div>

			<div class="text-xs text-ink-gray-6">
				{{ __('Las actividades sin calificación no se consideran en los promedios. Una nota de cero sí se considera una calificación válida.') }}
			</div>
		</template>
	</div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Button, createResource, LoadingIndicator } from 'frappe-ui'
import router from '@/router'
import { safeUrl } from '@/utils/safeUrl'

interface Assessment {
	id: string
	assessment: string
	type: string
	title: string
}

interface StudentGrade {
	assessment_id: string
	type: string
	title: string
	submission: string | null
	grade: number | null
	status: string
	score: number | null
	score_out_of: number | null
	percentage: number | null
}

interface Student {
	member: string
	member_name: string
	member_image: string | null
	grades: StudentGrade[]
	quiz_average: number | null
	assignment_average: number | null
	programming_status: {
		assessment_id: string
		title: string
		status: string
	}[]
	average: number | null
	graded_count: number
}

interface CourseGradebookData {
	course: string
	assessments: Assessment[]
	students: Student[]
	scale: number
	weighting: {
		quizzes: number
		assignments: number
	}
}

const props = defineProps<{
	course: {
		data?: {
			name?: string
		} | null
	}
}>()

const courseName = computed(() => props.course.data?.name)

const gradebook = createResource<CourseGradebookData>({
	url: 'lms.lms.utils.get_course_gradebook',
	makeParams() {
		return {
			course: courseName.value,
		}
	},
	auto: true,
})

function assessmentCount(type: string): number {
	return gradebook.data?.assessments?.filter(
		assessment => assessment.type === type
	).length || 0
}

function assessmentTypeLabel(type: string): string {
	const labels: Record<string, string> = {
		'LMS Quiz': __('Cuestionario'),
		'LMS Assignment': __('Tarea'),
		'LMS Programming Exercise': __('Programación'),
	}

	return labels[type] || type
}

function getGrade(
	student: Student,
	assessmentId: string
): StudentGrade | undefined {
	return student.grades?.find(
		grade => grade.assessment_id === assessmentId
	)
}

function openAssignmentSubmission(
        assessment: Assessment,
        student: Student
): void {
        const grade = getGrade(student, assessment.id)

        if (
                assessment.type !== 'LMS Assignment' ||
                !grade?.submission
        ) {
                return
        }

        router.push({
                name: 'AssignmentSubmission',
                params: {
                        assignmentID: assessment.assessment,
                        submissionName: grade.submission,
                },
        })
}

function formatGrade(value: number | null | undefined): string {
	if (value === null || value === undefined) return '—'
	return Number(value).toFixed(2)
}

function gradeStatusLabel(grade?: StudentGrade): string {
	if (!grade || !grade.submission) {
		return __('Pendiente')
	}

	if (grade.status === 'Pendiente de calificación') {
		return __('Sin calificar')
	}

	return grade.status || __('Pendiente')
}

function programmingStatusLabel(status?: string): string {
	if (!status || status === 'Pendiente') {
		return __('Pendiente')
	}

	if (status === 'Passed') {
		return __('Aprobado')
	}

	if (status === 'Failed') {
		return __('Desaprobado')
	}

	return status
}

function programmingStatusClass(status?: string): string {
	if (status === 'Passed') {
		return 'text-ink-green-7'
	}

	if (status === 'Failed') {
		return 'text-ink-red-7'
	}

	return 'text-ink-gray-6'
}

function initials(name?: string): string {
	if (!name) return '?'

	return name
		.trim()
		.split(/\s+/)
		.slice(0, 2)
		.map(part => part.charAt(0).toUpperCase())
		.join('')
}
</script>
