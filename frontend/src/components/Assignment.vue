<template>
	<div v-if="assignment.data" ref="root" :class="rootClass">
		<div v-if="showTitle" class="mb-4 text-lg-semibold text-ink-gray-9">
			<div v-if="currentSubmission === 'new'">
				{{ __('Submission by') }} {{ user.data?.full_name }}
			</div>
			<div v-else>
				{{ __('Submission by') }} {{ submissionDoc?.member_name }}
			</div>
		</div>
		<AssessmentCard>
			<AssessmentCardHeader
				icon="lucide-notebook-pen"
				:title="__('Assignment')"
				:subtitle="assignment.data.title"
			>
				<div class="flex items-center gap-2">
				<Button
					v-if="canGradeSubmission"
					theme="gray"
					variant="outline"
					size="sm"
					@click="goToGradebook()"
				>
					{{ __('Libreta de notas') }}
				</Button>
				<Button
					v-if="
						(canModifyAssignment || canGradeSubmission) &&
						(!scheduleBlocked || canGradeSubmission)
					"
					theme="blue"
						variant="solid"
						size="sm"
						:loading="isSubmitting"
						:disabled="scheduleBlocked && !canGradeSubmission"
						@click="submitAssignment()"
					>
						{{ saveLabel }}
					</Button>
			</div>
			</AssessmentCardHeader>

			<div
				class="grid grid-cols-1 overflow-hidden rounded-xl bg-[#F8FBFF] md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]"
			>
				<div
					class="min-w-0 space-y-4 border-b border-[#D8E7F5] bg-[#F1F7FF] p-5 md:sticky md:top-4 md:max-h-[calc(100vh-5rem)] md:self-start md:overflow-y-auto md:border-b-0 md:border-e md:p-6"
				>
					<div class="text-base font-bold text-[var(--ink-blue-9)]">{{ __('Brief') }}</div>
					<div
						v-safe-html:rich="assignment.data.question"
						class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-[#D8E7F5] prose-th:border-[#D8E7F5] prose-td:relative prose-th:relative prose-th:bg-[#EAF3FC] prose-sm max-w-none !whitespace-normal"
					></div>
				</div>

				<div class="flex min-w-0 flex-col bg-white">
					<div
						class="flex h-14 shrink-0 items-center justify-between gap-x-2 border-b border-[#D8E7F5] bg-[#EAF3FC] px-5"
					>
						<span class="text-base font-bold text-[var(--ink-blue-9)]">{{ __('Submission') }}</span>
						<Badge v-if="isDirty" theme="amber" size="sm">
							{{ __('Not Saved') }}
						</Badge>
						<Badge
							v-else-if="submissionDoc?.status"
							:theme="statusTheme"
							size="sm"
						>
							{{ submissionDoc?.status ? __(submissionDoc.status) : '' }}
						</Badge>
					</div>

					<div class="space-y-6 bg-white p-5 md:p-6">
						<Alert
							v-if="scheduleBlocked"
							theme="amber"
							:title="scheduleMessage"
						/>
						<div
							v-if="showUploader() && ((canModifyAssignment && !scheduleBlocked) || (canGradeSubmission && attachment))"
						>
							<AssignmentUploadPrompt
								v-if="!attachment"
								:type="assignment.data.type"
							>
								<FileUploader
									:fileTypes="getType()"
									:private="true"
									:validateFile="
										(file) =>
											validateFile(
												file,
												true,
												(assignment.data?.type ?? '').toLowerCase()
											)
									"
									@success="(file) => saveSubmission(file)"
								>
									<template
										#default="{ uploading, progress, openFileSelector }"
									>
										<Button
											variant="outline"
											size="sm"
											:loading="uploading"
											@click="openFileSelector"
										>
											{{
												uploading
													? __('Uploading {0}%').format(progress)
													: __('Upload File')
											}}
										</Button>
									</template>
								</FileUploader>
							</AssignmentUploadPrompt>
							<div
								v-else
								data-testid="assignment-attachment"
								class="flex h-9 items-center gap-x-2 rounded-4 border border-outline-gray-2 px-2.5"
							>
								<span
									class="lucide-file-text size-4 shrink-0 text-ink-gray-6"
								/>
								<a
									:href="safeUrl(attachment)"
									v-external
									class="min-w-0 flex-1 truncate text-base text-ink-gray-8 !no-underline"
								>
									{{ attachment.split('/').pop() }}
								</a>
								<Button
									v-if="canModifyAssignment && !scheduleBlocked"
									variant="ghost"
									size="sm"
									:aria-label="__('Remove submission')"
									@click="removeSubmission()"
								>
									<template #icon>
										<span class="lucide-x size-4" />
									</template>
								</Button>
							</div>
						</div>
						<div
							v-if="assignment.data.type == 'Document' && !scheduleBlocked"
							class="pt-2"
						>
							<FormControl
								:model-value="answer"
								type="text"
								placeholder="https://... (opcional si subiste archivo)"
								:label="__('Enlace / URL complementario (opcional)')"
								:disabled="!canModifyAssignment"
								class="assignment-blue-control"
								@update:modelValue="(value) => {
									answer = value
									isDirty = true
								}"
							/>
						</div>
						<div v-else-if="assignment.data.type == 'URL' && !scheduleBlocked">
							<FormControl
								:model-value="answer"
								type="text"
								placeholder="https://"
								:label="__('Enter a URL')"
								:disabled="!canModifyAssignment"
                                                            class="assignment-blue-control"
    @update:modelValue="(value) => {
        answer = value
        isDirty = true
    }"

							/>
						</div>
						<div v-else-if="!showUploader() && !scheduleBlocked">
							<InputLabel
								:id="answerLabelId"
								:label="canGradeSubmission ? 'Respuesta del estudiante' : __('Write your answer here')"
								class="mb-1.5"
							/>
							<RichTextEditor
								:ariaLabelledby="answerLabelId"
								:content="answer"
								@change="(val) => {
        answer = val
        isDirty = true
    }"
								:editable="canModifyAssignment && !canGradeSubmission"
								:fixedMenu="true"
								:uploadArgs="{
									private: true,
								}"
								minHeight="7rem"
							/>
						</div>

						<div
							v-if="
								currentSubmission != 'new' &&
								!['Pass', 'Fail'].includes(submissionDoc?.status ?? '') &&
								submissionDoc?.owner == user.data?.name
							"
							class="flex items-start gap-x-2"
						>
							<span
								class="lucide-circle-help mt-0.5 size-3.5 shrink-0 text-ink-gray-5"
							/>
							<p class="text-p-sm text-ink-gray-6">
								{{ __("You've successfully submitted the assignment.") }}
								{{
									__(
										"Once the moderator grades your submission, you'll find the details here."
									)
								}}
								{{
									__('Feel free to make edits to your submission if needed.')
								}}
							</p>
						</div>

						<div
							v-if="
								user.data?.name == submissionDoc?.owner &&
								submissionDoc?.comments
							"
							class="space-y-2 rounded-6 border border-outline-gray-2 bg-surface-gray-1 p-3"
						>
							<div class="text-sm text-ink-gray-6">
								{{ __('Comments by Evaluator') }}
							</div>
							<div
								class="text-p-base text-ink-gray-9"
								v-safe-html:rich="submissionDoc.comments"
							></div>
						</div>

						<div
							v-if="
								user.data?.name == submissionDoc?.owner &&
								Boolean(submissionDoc?.grade_is_set)
							"
							data-testid="student-numeric-grade"
							class="space-y-1 rounded-6 border border-outline-gray-2 bg-surface-gray-1 p-3"
						>
							<div class="text-sm text-ink-gray-6">
								{{ __('Numeric grade') }}
							</div>
							<div class="text-lg-semibold text-ink-gray-9">
								{{ Number(submissionDoc.grade).toFixed(2) }} / 20
							</div>
						</div>

						<div v-if="canGradeSubmission" class="space-y-5 rounded-xl border border-[#D8E7F5] bg-[#F8FBFF] p-4 md:p-5">
							<div class="text-base font-bold text-[var(--ink-blue-9)]">
								{{ __('Grading') }}
							</div>
							<div v-if="submissionDoc" class="flex items-end gap-2">

								<div class="flex-1">

									<FormControl

										:model-value="gradeDraft"

										:label="__('Numeric grade (0-20)')"

										type="text"

										inputmode="decimal"

										autocomplete="off"

										:maxlength="5"

										class="assignment-blue-control"

										@beforeinput="handleGradeBeforeInput"

										@update:modelValue="handleGradeChange"

										@blur="finalizeGradeInput"

										@keydown.up.prevent="stepGrade(0.5)"

										@keydown.down.prevent="stepGrade(-0.5)"

									/>

								</div>

								<div class="flex flex-col overflow-hidden rounded-md border border-[#BDD7EE] bg-white shadow-2xs">

									<button

										type="button"

										:aria-label="__('Aumentar calificaci?n 0.5')"

										class="flex h-[15px] w-7 items-center justify-center text-[10px] leading-none text-[#1D5B9E] hover:bg-[#EAF4FF] active:bg-[#D6E9FF]"

										@click="stepGrade(0.5)"

									>
									<svg class="h-3 w-3" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M14.77 12.79a.75.75 0 01-1.06-.02L10 8.832 6.29 12.77a.75.75 0 11-1.08-1.04l4.25-4.5a.75.75 0 011.08 0l4.25 4.5a.75.75 0 01-.02 1.06z" clip-rule="evenodd" /></svg>
								</button>

									<button

										type="button"

										:aria-label="__('Disminuir calificaci?n 0.5')"

										class="flex h-[15px] w-7 items-center justify-center border-t border-[#D8E7F5] text-[10px] leading-none text-[#1D5B9E] hover:bg-[#EAF4FF] active:bg-[#D6E9FF]"

										@click="stepGrade(-0.5)"

									>
									<svg class="h-3 w-3" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd" /></svg>
								</button>

								</div>

							</div>
							<Checkbox
							        v-if="submissionDoc"
                                                            class="assignment-blue-checkbox"
							        :model-value="Boolean(submissionDoc.grade_is_set)"
							        :label="__('Mark grade as recorded')"
							        @update:model-value="(checked) => {
							                submissionDoc.grade_is_set = Boolean(checked)
							                isDirty = true
							        }"
							/>
							<div>
								<InputLabel
									:id="commentsLabelId"
									:label="'Sustentación obligatoria de la calificación'"
									class="mb-1.5"
								/>
								<p class="mb-2 text-sm text-blue-800">
									Explica los criterios utilizados para asignar esta nota.
									La sustentación es obligatoria para registrar o modificar
									una calificación (mínimo 20 caracteres).
								</p>
								<RichTextEditor
									:ariaLabelledby="commentsLabelId"
									:content="comments"
									@change="
										(val) => {
											comments = val
											isDirty = true
										}
									"
									:editable="true"
									:fixedMenu="true"
									:uploadArgs="{
										private: true,
									}"
									minHeight="7rem"
								/>

</div>
						</div>
					</div>
				</div>
			</div>
		</AssessmentCard>
	</div>
	<AssessmentCard
		v-else-if="assignment.loading"
		aria-busy="true"
		data-testid="assignment-skeleton"
	>
		<AssessmentCardHeader icon="lucide-notebook-pen" :title="__('Assignment')">
			<Skeleton class="h-7 w-16 rounded-4" />
		</AssessmentCardHeader>
		<div class="grid grid-cols-1 overflow-hidden rounded-xl bg-[#F8FBFF] md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
			<div
				class="space-y-2.5 border-b border-outline-gray-1 p-3.5 md:border-b-0 md:border-e"
			>
				<Skeleton class="h-4 w-12 rounded-4" />
				<Skeleton class="h-4 w-full rounded-4" />
				<Skeleton class="h-4 w-11/12 rounded-4" />
				<Skeleton class="h-4 w-4/5 rounded-4" />
				<Skeleton class="h-4 w-2/3 rounded-4" />
			</div>
			<div class="flex flex-col">
				<div
					class="flex h-11 items-center border-b border-outline-gray-1 bg-surface-gray-1 px-3.5"
				>
					<Skeleton class="h-4 w-20 rounded-4" />
				</div>
				<div class="p-3.5">
					<Skeleton class="h-32 w-full rounded-6" />
				</div>
			</div>
		</div>
	</AssessmentCard>
</template>
<script setup lang="ts">
import {
	Alert,
	Badge,
	Button,
	call,
	Checkbox,
	createResource,
	createDocumentResource,
	FileUploader,
	FormControl,
	Skeleton,
	toast,
} from 'frappe-ui'
import type { FrappeResourceError } from 'frappe-ui'
import { InputLabel } from 'frappe-ui/experimental'
import { computed, inject, ref, shallowRef, useId, watch } from 'vue'
import AssessmentCard from '@/components/Assessment/AssessmentCard.vue'
import AssessmentCardHeader from '@/components/Assessment/AssessmentCardHeader.vue'
import AssignmentUploadPrompt from '@/components/Assessment/AssignmentUploadPrompt.vue'
import {
	sameBlock,
	saveShortcut,
	useKeyboardShortcuts,
} from '@/composables/useKeyboardShortcuts'
import router from '@/router'
import { validateFile } from '@/utils'
import RichTextEditor from '@/components/RichTextEditor.vue'
import { safeUrl } from '@/utils/safeUrl'
import { useAssessmentSchedule } from '@/composables/useAssessmentSchedule'
import type { ScheduledAssessment } from '@/composables/useAssessmentSchedule'
import { markLessonProgress } from '@/utils/markLessonProgress'
import type { SessionUser } from '@/types'

type SubmissionStatus = 'Not Graded' | 'Pass' | 'Fail'

interface AssignmentDetails extends ScheduledAssessment {
	title: string
	question: string
	type: 'Document' | 'PDF' | 'URL' | 'Image' | 'Text'
}

interface SubmissionDoc {
	name: string
	owner: string
	member_name?: string
	status: SubmissionStatus
	grade?: number | null
	grade_is_set?: boolean | number
	answer?: string | null
	assignment_attachment?: string | null
	comments?: string | null
}

interface NewSubmission {
	doctype: 'LMS Assignment Submission'
	assignment: string
	member?: string
	answer?: string | null
	assignment_attachment?: string | null
}

const answer = ref<string | null>(null)
const attachment = ref<string | null>(null)
const comments = ref<string | null>(null)
const gradeDraft = ref<string>('')
const answerLabelId = useId()
const commentsLabelId = useId()
const user = inject<SessionUser>('$user')!
const isDirty = ref(false)

const props = withDefaults(
	defineProps<{
		assignmentID: string
		submissionName?: string
		showTitle?: boolean
		// Mounted inline in a lesson: no navigation, no grading, natural height.
		embedded?: boolean
	}>(),
	{
		submissionName: 'new',
		showTitle: true,
		embedded: false,
	}
)

// Starts as the prop and becomes the real name after the first save, so the
// next save updates it instead of inserting a duplicate (there is no route
// push to remount the card inline).
const currentSubmission = ref<string>(props.submissionName)
const root = ref<HTMLElement | null>(null)

const rootClass = computed<string>(() => {
	if (props.embedded) return ''
	return props.showTitle
		? 'h-full overflow-y-auto p-5'
		: 'h-full overflow-y-auto'
})

useKeyboardShortcuts({
	ignoreTyping: false,
	shortcuts: [
		{ ...saveShortcut(() => submitAssignment()), guard: sameBlock(root) },
	],
})

const assignment = createResource<AssignmentDetails>({
	url: 'lms.lms.utils.get_assignment',
	params: {
		name: props.assignmentID,
	},
	auto: true,
	onSuccess() {
		if (currentSubmission.value != 'new') {
			submissionResource.value?.reload()
		}
	},
})

const submissionFor = (name: string) =>
	createDocumentResource<SubmissionDoc>({
		doctype: 'LMS Assignment Submission',
		name,
		auto: false,
		onError(err: FrappeResourceError) {
			showAssignmentError(err.messages?.[0] || err.message)
		},
	})

// frappe-ui caches document resources per name, so every card holding 'new'
// would share one. A resource exists only for a real name.
const submissionResource = shallowRef(
	props.submissionName === 'new' ? null : submissionFor(props.submissionName)
)
const submissionDoc = computed(() => submissionResource.value?.doc ?? null)

watch(
	submissionDoc,
	(doc) => {
		if (!doc) return
		if (doc.answer) answer.value = doc.answer
		if (doc.assignment_attachment) attachment.value = doc.assignment_attachment
		if (doc.comments) comments.value = doc.comments
		gradeDraft.value = doc.grade == null ? '' : String(doc.grade)
	},
	{ deep: true }
)

const isSubmitting = ref(false)

// Notificaciones de error con la identidad visual de CComunes.
const showAssignmentError = (message: string) => {
    toast.error(message, {
        duration: 4500,
        classes: {
            toast: '!w-[420px] !max-w-[calc(100vw-2rem)] !rounded-xl !border !border-blue-200 !bg-blue-50 !px-4 !py-3',
            title: '!text-sm !font-semibold !leading-5 !text-blue-950',
            description: '!text-sm !leading-5 !text-blue-800',
            icon: '!text-red-500',
        },
        style: {
            boxShadow: '0 6px 18px rgba(30, 64, 175, 0.10)',
        },
    })
}


const submitAssignment = () => {
	if (isSubmitting.value) return
	if (scheduleBlocked.value && !canGradeSubmission.value) {
		showAssignmentError(scheduleMessage.value)
		return
	}

	// No guardar una entrega existente si no hay cambios.
	// Las entregas nuevas conservan su flujo normal.
	if (currentSubmission.value != 'new' && !isDirty.value) {
		return
	}

	isSubmitting.value = true

	if (currentSubmission.value != 'new') {
		updateSubmission()
	} else {
		addNewSubmission()
	}
}

const prepareSubmissionDoc = (): NewSubmission => {
	const doc: NewSubmission = {
		doctype: 'LMS Assignment Submission',
		assignment: props.assignmentID,
		member: user.data?.name,
	}
	if (!showUploader()) {
		doc.answer = answer.value
	} else {
		doc.assignment_attachment = attachment.value
		if (assignment.data?.type == 'Document' && answer.value) {
			doc.answer = answer.value
		}
	}
	return doc
}

const addNewSubmission = () => {
	const doc = prepareSubmissionDoc()
	if (!doc.assignment_attachment && !doc.answer) {
		showAssignmentError(
			__('Please provide an answer or upload a file before submitting.')
		)
		isSubmitting.value = false
		return
	}
	call<{ name: string }>('frappe.client.insert', {
		doc: doc,
	})
		.then((data) => {
			toast.success(__('Assignment submitted successfully'))
			currentSubmission.value = data.name
			if (!props.embedded) {
				router.push({
					name: 'AssignmentSubmission',
					params: {
						assignmentID: props.assignmentID,
						submissionName: data.name,
					},
					query: { fromLesson: router.currentRoute.value.query.fromLesson },
				})
			}
			markLessonProgress()
			isDirty.value = false
			submissionResource.value = submissionFor(data.name)
			submissionResource.value.reload()
		})
		.catch((err: FrappeResourceError) => {
			showAssignmentError(err.messages?.[0] || err.message)
			console.error(err)
		})
		.finally(() => {
			isSubmitting.value = false
		})
}

const updateSubmission = () => {
	const evaluator =
		submissionDoc.value && submissionDoc.value.owner != user.data?.name
			? user.data?.name
			: null

	submissionResource.value?.setValue.submit(
		{
			...submissionDoc.value,
			evaluator: evaluator,
			comments: comments.value,
			answer: answer.value,
			assignment_attachment: attachment.value,
		},
		{
			onSuccess() {
				isDirty.value = false
				isSubmitting.value = false
				toast.success(__('Changes saved!'), {
        description: __('The grade and comments were saved successfully'),
        duration: 3500,
        classes: {
            toast: '!w-[360px] !max-w-[calc(100vw-2rem)] !rounded-xl !border !border-blue-200 !bg-blue-50 !px-4 !py-3',
            title: '!text-sm !font-semibold !text-blue-950',
            description: '!text-sm !leading-5 !text-blue-800',
            icon: '!text-blue-600',
        },
        style: {
            boxShadow: '0 6px 18px rgba(30, 64, 175, 0.10)',
        },
    })
			},
			onError(err: FrappeResourceError) {
				isSubmitting.value = false
				showAssignmentError(err.messages?.[0] || err.message)
				console.error(err)
			},
		}
	)
}

const saveSubmission = (file: { file_url: string }): void => {
	isDirty.value = true
	attachment.value = file.file_url
}

const getType = (): string[] | undefined => {
	const type = assignment.data?.type
	if (type == 'Image') {
		return ['image/*']
	} else if (type == 'Document') {
		return [
			'.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt',
			'.ppt', '.pptx', '.odp',
			'.xls', '.xlsx', '.csv', '.ods',
			'.zip', '.rar', '.7z',
			'application/pdf',
			'application/msword',
			'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
			'application/vnd.ms-powerpoint',
			'application/vnd.openxmlformats-officedocument.presentationml.presentation',
			'application/vnd.ms-excel',
			'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
			'text/plain',
			'text/csv',
		]
	} else if (type == 'PDF') {
		return ['.pdf']
	}
}

const removeSubmission = (): void => {
	isDirty.value = true
	attachment.value = null
}

// Grading lives on the standalone submission page only. Inside a lesson an
// instructor viewing their own submission would otherwise grade themselves.
const canGradeSubmission = computed(() => {
	return (
		!props.embedded &&
		Boolean(
			user.data?.is_moderator ||
				user.data?.is_evaluator ||
				user.data?.is_instructor
		) &&
		currentSubmission.value != 'new'
	)
})

const canModifyAssignment = computed(() => {
	if (scheduleBlocked.value) {
		return false
	}
	if (currentSubmission.value == 'new') {
		return true
	} else if (
		submissionDoc.value?.owner == user.data?.name &&
		['Not Graded'].includes(
			submissionDoc.value?.status ?? ''
		)
	) {
		return true
	}
	return false
})

const { scheduleBlocked, scheduleMessage } = useAssessmentSchedule(
	() => assignment.data,
	{
		opensOn: (date) => __('This assignment opens on {0}.').format(date),
		ended: () => __('The schedule for this assignment has ended.'),
	}
)

const saveLabel = computed(() =>
	currentSubmission.value == 'new' ? __('Submit') : __('Save')
)


const handleGradeBeforeInput = (event: InputEvent) => {
	if (event.isComposing || !event.inputType.startsWith('insert')) {
		return
	}

	const input = event.target as HTMLInputElement
	const insertedText =
		event.data ?? event.dataTransfer?.getData('text/plain')

	// Some input methods do not expose inserted text during beforeinput.
	// handleGradeChange performs a second validation for those cases.
	if (insertedText === null || insertedText === undefined) {
		return
	}

	const start = input.selectionStart ?? input.value.length
	const end = input.selectionEnd ?? start
	const nextValue =
		input.value.slice(0, start) +
		insertedText +
		input.value.slice(end)

	const validFormat =
		/^\d{0,2}(\.\d{0,2})?$/.test(nextValue) ||
		/^\.\d{1,2}$/.test(nextValue)
	const validRange =
		nextValue === '' ||
		nextValue === '.' ||
		Number(nextValue) <= 20

	if (!validFormat || !validRange) {
		event.preventDefault()
	}
}

const handleGradeChange = (value: string | number | null) => {
	const draft = value == null ? '' : String(value)
	gradeDraft.value = draft

	if (draft === '') {
		if (submissionDoc.value) {
			submissionDoc.value.grade = null
			isDirty.value = true
		}
		return
	}

	// Keep intermediate decimal input (for example, "12.") editable.
	if (draft === '.') {
		return
	}

	const validFormat =
		/^\d{1,2}(\.\d{0,2})?$/.test(draft) ||
		/^\.\d{1,2}$/.test(draft)
	const grade = Number(draft)

	if (
		!validFormat ||
		!Number.isFinite(grade) ||
		grade < 0 ||
		grade > 20
	) {
		gradeDraft.value = submissionDoc.value?.grade == null
			? ''
			: String(submissionDoc.value.grade)

		if (!validFormat || !Number.isFinite(grade)) {
			showAssignmentError(__('The grade must be a valid number.'))
		} else {
			showAssignmentError(__('The grade must be between 0 and 20.'))
		}
		return
	}

	// A trailing decimal point is a valid editing state, not a saved grade yet.
	if (draft.endsWith('.')) {
		return
	}

	if (submissionDoc.value) {
		submissionDoc.value.grade = grade
		if (canGradeSubmission.value) {
			submissionDoc.value.grade_is_set = true
		}
		isDirty.value = true
	}
}

const goToGradebook = async () => {
	try {
		const lessons = await call<Array<{ name?: string; course?: string }>>('frappe.client.get_list', {
			doctype: 'Course Lesson',
			filters: [['content', 'like', `%${props.assignmentID}%`]],
			fields: ['name', 'course'],
			limit_page_length: 20,
		})
		let courseName: string | undefined
		const fromLesson = String(router.currentRoute.value.query.fromLesson || '').trim()
		if (fromLesson) {
			courseName = lessons?.find((l) => l.name === fromLesson)?.course
		}
		const studentMember = submissionDoc.value?.owner
		if (!courseName && studentMember && lessons?.length) {
			const candidateCourses = lessons.map((l) => l.course).filter(Boolean) as string[]
			if (candidateCourses.length) {
				const enrollments = await call<Array<{ course?: string }>>('frappe.client.get_list', {
					doctype: 'LMS Enrollment',
					filters: [
						['member', '=', studentMember],
						['course', 'in', candidateCourses],
					],
					fields: ['course'],
					limit_page_length: 10,
				})
				courseName = enrollments?.[0]?.course
			}
		}
		if (!courseName) {
			courseName = lessons?.[0]?.course
		}
		if (courseName) {
			router.push({
				name: 'CourseDetail',
				params: { courseName },
				hash: '#gradebook',
			})
			return
		}
	} catch (e) {
		console.error(e)
	}
	router.back()
}

const stepGrade = (delta: number) => {
	const current = Number(gradeDraft.value)
	const base = Number.isFinite(current) ? current : 0
	const next = Math.min(20, Math.max(0, Math.round((base + delta) * 2) / 2))
	const formatted = Number.isInteger(next) ? String(next) : next.toFixed(1)
	handleGradeChange(formatted)
}

const finalizeGradeInput = () => {
	const currentDraft = gradeDraft.value.trim()

	if (currentDraft === '.') {
		gradeDraft.value = submissionDoc.value?.grade == null
			? ''
			: String(submissionDoc.value.grade)
		showAssignmentError(__('The grade must be a valid number.'))
		return
	}

	const normalized = currentDraft.replace(/\.$/, '')
	gradeDraft.value = normalized
	handleGradeChange(normalized)
}

const statusTheme = computed(() => {
	if (!submissionDoc.value) {
		return 'amber'
	} else if (submissionDoc.value.status == 'Pass') {
		return 'green'
	} else if (submissionDoc.value.status == 'Not Graded') {
		return 'blue'
	} else {
		return 'red'
	}
})

const showUploader = (): boolean => {
	return ['PDF', 'Image', 'Document'].includes(assignment.data?.type ?? '')
}
</script>

<style scoped>
.assignment-blue-control :deep(input:not([type="checkbox"])),
.assignment-blue-control :deep(textarea),
.assignment-blue-control :deep([data-slot="trigger"]) {
    color: #0A1D33 !important;
    background-color: #F1F7FF !important;
    border-color: #B8D5EF !important;
}

.assignment-blue-control :deep(input:focus),
.assignment-blue-control :deep(textarea:focus),
.assignment-blue-control :deep([data-slot="trigger"]:focus-visible) {
    border-color: #1769AA !important;
    outline-color: #1769AA !important;
}

.assignment-blue-checkbox :deep(input[type="checkbox"]) {
    appearance: auto !important;
    accent-color: #1769AA !important;
    width: 16px;
    height: 16px;
    cursor: pointer;
}

</style>
