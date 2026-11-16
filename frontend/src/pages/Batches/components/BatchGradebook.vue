<template>
	<Dialog v-model:open="show" size="4xl" :title="__('Libreta de notas')">
		<div class="space-y-4">
			<div class="flex flex-wrap items-center justify-between gap-2 text-sm text-ink-gray-6">
				<span>{{ __('Calificaciones de los estudiantes del lote') }}</span>
				<span>{{ __('Escala: 0 a 20') }}</span>
			</div>

			<div v-if="gradebook.loading && !gradebook.data" class="flex justify-center py-12">
				<LoadingIndicator class="size-5" />
			</div>

			<div v-else-if="gradebook.error" class="rounded-5 border p-5 text-center text-sm text-ink-gray-6">
				{{ __('No se pudo cargar la libreta de notas.') }}
				<Button class="mt-3" @click="gradebook.reload()">
					{{ __('Retry') }}
				</Button>
			</div>

			<div v-else-if="gradebook.data" class="space-y-3">
				<div v-if="!gradebook.data.students?.length" class="py-10 text-center text-sm text-ink-gray-6">
					{{ __('No students enrolled yet') }}
				</div>

				<div v-else class="overflow-x-auto rounded-5 border">
					<table class="w-full min-w-max text-left text-sm">
						<thead class="bg-surface-gray-2">
							<tr>
								<th class="sticky left-0 z-10 min-w-52 bg-surface-gray-2 px-4 py-3 font-medium">
									{{ __('Estudiante') }}
								</th>
								<th
									v-for="assessment in gradebook.data.assessments.filter(isNumericAssessment)"
									:key="assessment.id"
									class="min-w-40 px-4 py-3 font-medium"
								>
									<div>{{ assessment.title }}</div>
									<div class="mt-1 text-xs font-normal text-ink-gray-6">
										{{ assessmentTypeLabel(assessment.type) }}
									</div>
								</th>
								<th class="min-w-28 px-4 py-3 text-center font-semibold">
                                                                        {{ __('Quizzes / 20') }}
                                                                </th>
                                                                <th class="min-w-28 px-4 py-3 text-center font-semibold">
                                                                        {{ __('Tareas / 20') }}
                                                                </th>
                                                                <th class="min-w-52 px-4 py-3 font-semibold">
                                                                        {{ __('Ejercicios de programación') }}
                                                                </th>
                                                                <th class="min-w-36 px-4 py-3 text-center font-semibold">
                                                                        {{ __('Nota final / 20') }}
                                                                </th>
							</tr>
						</thead>

						<tbody>
							<tr
								v-for="student in gradebook.data.students"
								:key="student.member"
								class="border-t"
							>
								<td class="sticky left-0 z-10 bg-surface-base px-4 py-3">
									<div class="flex items-center gap-2">
										<Avatar
											:image="student.member_image"
											:label="student.member_name"
											size="sm"
										/>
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
									v-for="assessment in gradebook.data.assessments.filter(isNumericAssessment)"
									:key="assessment.id"
									class="px-4 py-3"
								>
									<template v-if="gradeFor(student, assessment.id)">
									        <span
									                v-if="gradeFor(student, assessment.id)?.grade !== null && gradeFor(student, assessment.id)?.grade !== undefined"
									                class="font-semibold text-ink-gray-9"
									        >
									                {{ Number(gradeFor(student, assessment.id)?.grade).toFixed(2) }} / 20
									        </span>
									        <span v-else class="text-xs text-ink-gray-6">
									                {{ gradeFor(student, assessment.id)?.status || __('Pendiente') }}
									        </span>
									</template>
									<span v-else class="text-ink-gray-6">—</span>
								</td>

								<td class="px-4 py-3 text-center">
                                                                        <span v-if="student.quiz_average != null" class="font-semibold text-ink-gray-9">
                                                                                {{ Number(student.quiz_average).toFixed(2) }} / 20
                                                                        </span>
                                                                        <span v-else class="text-xs text-ink-gray-6">—</span>
                                                                </td>
                                                                <td class="px-4 py-3 text-center">
                                                                        <span v-if="student.assignment_average != null" class="font-semibold text-ink-gray-9">
                                                                                {{ Number(student.assignment_average).toFixed(2) }} / 20
                                                                        </span>
                                                                        <span v-else class="text-xs text-ink-gray-6">—</span>
                                                                </td>
                                                                <td class="px-4 py-3">
                                                                        <div v-if="student.programming_status?.length" class="space-y-1">
                                                                                <div
                                                                                        v-for="exercise in student.programming_status"
                                                                                        :key="exercise.assessment_id"
                                                                                        class="flex flex-wrap items-center gap-2"
                                                                                >
                                                                                        <span class="text-xs text-ink-gray-7">{{ exercise.title }}:</span>
                                                                                        <span class="text-xs font-medium">
                                                                                                {{ programmingStatusLabel(exercise.status) }}
                                                                                        </span>
                                                                                </div>
                                                                        </div>
                                                                        <span v-else class="text-xs text-ink-gray-6">—</span>
                                                                </td>
                                                                <td class="px-4 py-3 text-center">
                                                                        <span v-if="student.average != null" class="font-semibold text-ink-gray-9">
                                                                                {{ Number(student.average).toFixed(2) }} / 20
                                                                        </span>
                                                                        <span v-else class="text-xs text-ink-gray-6">
                                                                                {{ __('Pendiente') }}
                                                                        </span>
                                                                </td>
							</tr>
						</tbody>
					</table>
				</div>

				<div class="text-xs text-ink-gray-6">
					{{ __('La nota final pondera quizzes (50 %) y tareas (50 %). Los ejercicios de programación se muestran por separado y no afectan el promedio. La nota final queda pendiente hasta contar con calificaciones en ambos componentes.') }}
				</div>
			</div>
		</div>
	</Dialog>
</template>

<script setup lang="ts">
import { Avatar, Button, createResource, Dialog, LoadingIndicator } from 'frappe-ui'

const show = defineModel<boolean>({ default: false })

const props = defineProps<{
	batch: string
}>()

const gradebook = createResource({
	url: 'lms.lms.utils.get_batch_gradebook',
	makeParams() {
		return {
			batch: props.batch,
		}
	},
	auto: true,
})

const gradeFor = (student: any, assessmentId: string) => {
	return student.grades?.find(
		(grade: any) => grade.assessment_id === assessmentId
	)
}

const isNumericAssessment = (assessment: any) => {
        return assessment.type !== 'LMS Programming Exercise'
}

const programmingStatusLabel = (status: string) => {
        const labels: Record<string, string> = {
                Passed: __('Aprobado'),
                Failed: __('Desaprobado'),
                Entregado: __('Entregado'),
                Pendiente: __('Pendiente'),
        }
        return labels[status] || status || __('Pendiente')
}

const assessmentTypeLabel = (type: string) => {
	const labels: Record<string, string> = {
		'LMS Assignment': __('Tarea'),
		'LMS Quiz': __('Cuestionario'),
		'LMS Programming Exercise': __('Ejercicio de programación'),
	}
	return labels[type] || type
}
</script>
