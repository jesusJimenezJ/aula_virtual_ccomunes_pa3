<template>
	<FormShell :title="formTitle" size="lg" @close="close">
		<template #default>
			<div v-if="!canManageAssignments" class="p-4 text-base text-ink-gray-6">
				{{ __('You are not permitted to manage assignments.') }}
			</div>
			<div v-else data-testid="assignment-fields" class="assignment-form-blue space-y-4 text-base">
				<FormControl
	class="assignment-title-control"
					v-model="assignment.title"
					:label="__('Title')"
					:required="true"
				/>
				<FormControl
	class="assignment-type-control"
					v-model="assignment.type"
					type="select"
					:options="assignmentOptions"
					:label="__('Submission Type')"
					:required="true"
				/>
				<Link
	class="assignment-course-control"
					v-model="assignment.course"
					:label="__('Course')"
					doctype="LMS Course"
					placeholder=" "
				/>
				<BooleanSwitch
	class="assignment-scheduling-control"
					v-model="assignment.enable_scheduling"
					size="sm"
					:label="__('Enable Scheduling')"
					:description="
						__('Restrict when learners can submit this assignment.')
					"
				/>
				<FormControl
	class="assignment-start-date-control"
					v-if="assignment.enable_scheduling"
					type="datetime-local"
					:model-value="toDatetimeLocal(assignment.schedule_start)"
					@update:model-value="
						(val) => (assignment.schedule_start = fromDatetimeLocal(val))
					"
					:label="__('Schedule Start')"
					:required="true"
				/>
				<FormControl
	class="assignment-end-date-control"
					v-if="assignment.enable_scheduling"
					type="datetime-local"
					:model-value="toDatetimeLocal(assignment.schedule_end)"
					@update:model-value="
						(val) => (assignment.schedule_end = fromDatetimeLocal(val))
					"
					:label="__('Schedule End')"
					:description="
						__(
							'Optional. Leave empty to keep the assignment open after it starts.'
						)
					"
				/>
				<div
					role="group"
					:aria-labelledby="questionLabelId"
					class="space-y-1.5"
				>
					<InputLabel
						:id="questionLabelId"
						data-testid="assignment-question-label"
						:label="__('Question')"
						:required="true"
					/>
					<RichTextEditor
	class="assignment-question-editor"
						:ariaLabelledby="questionLabelId"
						:ariaRequired="true"
						:content="assignment.question"
						@change="(val: string) => (assignment.question = val)"
						:editable="true"
						:fixedMenu="true"
						minHeight="10rem"
						maxHeight="18rem"
					/>
					<div class="pt-2">
						<div class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#D5E5F7] bg-[#F5F9FF] px-3 py-2.5">
							<div class="min-w-0">
								<p class="text-sm font-medium text-ink-gray-9">
									Archivo guía o plantilla (opcional)
								</p>
								<p class="text-xs text-ink-gray-6">
									Sube tu ficha ya construida en Word (.docx), PDF, Excel, PowerPoint o TXT para que el estudiante la descargue.
								</p>
							</div>
							<FileUploader
								:fileTypes="['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.ppt', '.pptx', '.odp', '.xls', '.xlsx', '.csv', '.ods', '.zip', '.rar']"
								:private="true"
								:validateFile="validateGuideFile"
								@success="(file: any) => attachGuideToQuestion(file)"
							>
								<template #default="{ openFileSelector, uploading, progress }">
									<button
										type="button"
										class="inline-flex items-center gap-1.5 rounded-lg border border-[#2876BC] bg-white px-3 py-1.5 text-xs font-semibold text-[#2876BC] shadow-xs hover:bg-[#EAF3FF] transition"
										:disabled="uploading"
										@click="openFileSelector"
									>
										<span class="lucide-paperclip size-3.5" />
										{{ uploading ? `Subiendo ${progress}%...` : 'Subir archivo guía' }}
									</button>
								</template>
							</FileUploader>
						</div>
						<div
							v-if="uploadedGuides.length"
							class="mt-2 flex flex-wrap gap-2"
						>
							<div
								v-for="(g, idx) in uploadedGuides"
								:key="g.url + idx"
								class="inline-flex items-center gap-2 rounded-lg border border-[#CFE2F7] bg-white px-2.5 py-1 text-xs text-ink-gray-8"
							>
								<span class="lucide-file-text size-3.5 text-[#2876BC]" />
								<span class="max-w-[240px] truncate font-medium">{{ g.name }}</span>
								<button
									type="button"
									class="text-ink-gray-5 hover:text-red-600"
									title="Quitar archivo"
									@click="removeGuide(idx)"
								>
									✕
								</button>
							</div>
						</div>
					</div>
				</div>
			</div>
		</template>
		<template #actions>
			<div
				v-if="canManageAssignments"
				class="flex items-center justify-end gap-2"
			>
				<HeaderButton
                                        class="assignment-review-button"
					v-if="assignmentID !== 'new'"
					:route="{
						name: 'AssignmentSubmissions',
						query: { assignment: assignmentID },
					}"
					:label="__('Check Submissions')"
					icon="lucide-clipboard-list"
				/>
				<HeaderButton
					class="assignment-save-button"
                                    theme="blue"
                                        data-testid="assignment-save"
					:label="__('Save')"
					variant="solid"
					:loading="saving"
					@click="saveAssignment"
				/>
			</div>
		</template>
	</FormShell>
</template>
<script setup lang="ts">
import {
	FileUploader,
	FormControl,
	createDocumentResource,
	createResource,
	toast,
} from 'frappe-ui'
import type { FrappeResourceError } from 'frappe-ui'
import { computed, inject, reactive, useId, watch } from 'vue'
import { sanitizeOnWrite } from '@/utils/sanitizeOnWrite'
import FormShell from '@/components/FormShell.vue'
import HeaderButton from '@/components/HeaderButton.vue'
import BooleanSwitch from '@/components/Controls/BooleanSwitch.vue'
import { useFormRoute } from '@/composables/useFormRoute'
import Link from '@/components/Controls/Link.vue'
import RichTextEditor from '@/components/RichTextEditor.vue'
import { InputLabel } from 'frappe-ui/experimental'
import { resourceErrorMessage, submitResource } from '@/utils/resource'
import { toDatetimeLocal, fromDatetimeLocal } from '@/utils/schedule'

const questionLabelId = useId()

const props = withDefaults(defineProps<{ assignmentID?: string }>(), {
	assignmentID: 'new',
})

// The list page owns the count and the filtered query, so it — not this form —
// decides how to refetch after a create. See the comment on `newAssignment` for
// why this is a signal rather than a shared list resource.
const emit = defineEmits<{ created: [] }>()

const user = inject<any>('$user')
const { close, saveAndReplace } = useFormRoute({ name: 'Assignments' })

const isNew = computed(() => props.assignmentID === 'new')

const formTitle = computed(() =>
	isNew.value ? __('Create an Assignment') : __('Edit Assignment')
)

// Copied off the two places Assignments.vue gates this form today: the page
// guard at :104-106 (moderators and instructors only) and `readOnlyMode`, which
// hides the Create button (:19) and swallows the row click (:178). A URL goes
// through neither. This is a UX gate, not an authorization boundary — the
// server-side DocPerms on LMS Assignment are.
const canManageAssignments = computed<boolean>(() => {
	// Cast because Window carries no read_only_mode declaration; same shape as
	// NewBatchForm.vue:190.
	if ((window as Window & { read_only_mode?: boolean }).read_only_mode)
		return false
	return Boolean(user.data?.is_moderator || user.data?.is_instructor)
})

interface AssignmentFields {
	title: string
	type: string
	question: string
	course: string
	enable_scheduling: number
	schedule_start: string | null
	schedule_end: string | null
}

const assignment = reactive<AssignmentFields>({
	title: '',
	type: 'Document',
	question: '',
	course: '',
	enable_scheduling: 0,
	schedule_start: null,
	schedule_end: null,
})

// C4: edit mode used to copy its values out of the parent list's in-memory
// array, which is empty when someone lands here by link or reload — the form
// then rendered blank and a Save would have written those blanks back. Fetch
// the record ourselves instead, the same way JobForm.vue:182-190 does.
// createDocumentResource returns undefined when `name` is falsy
// (documentResource.js:15), so in create mode there is simply no resource.
const editingName =
	props.assignmentID !== 'new' ? props.assignmentID : undefined
const assignmentDoc = createDocumentResource({
	doctype: 'LMS Assignment',
	// frappe-ui types `name` as required even though documentResource.js:15
	// returns undefined for a falsy one — which is the create-mode contract
	// JobForm.vue:184 already relies on. Cast rather than invent a name.
	name: editingName as string,
	auto: Boolean(editingName),
	onError(err: FrappeResourceError) {
		toast.error(resourceErrorMessage(err, __('Error')))
		console.error(err)
	},
})

// C3: the watch this replaces had no `immediate`, so a directly mounted route
// never ran its load at all. It is still needed here alongside `auto`, because
// documentResource hands back a cached instance for a record already visited
// this session, whose `doc` is populated before this watcher is registered.
watch(
	() => assignmentDoc?.doc,
	(doc: any) => {
		if (!doc) return
		assignment.title = doc.title
		assignment.type = doc.type
		assignment.question = doc.question
		assignment.course = doc.course || ''
		assignment.enable_scheduling = doc.enable_scheduling ? 1 : 0
		assignment.schedule_start = doc.schedule_start || null
		assignment.schedule_end = doc.schedule_end || null
	},
	{ immediate: true }
)

// Deliberately NOT the parent list's cache key, unlike NewBatchForm.vue:178.
// Assignments.vue:148-162 configures its list through CONSTRUCTOR options
// (fields, orderBy, transform) and createListResource discards the second
// caller's options for an identical key (listResource.js:15-22) — so on a cold
// deep link this form would create the instance first and strip the list of its
// field list and its date formatting. Design C4b says to check that per page
// and to signal the parent explicitly where sharing is unsafe; this is that
// case, hence the `created` emit below.
const newAssignment = createResource({
	url: 'frappe.client.insert',
	makeParams: () => ({
		doc: { doctype: 'LMS Assignment', ...assignment },
	}),
	onSuccess() {
		toast.success(__('Assignment created successfully'))
		emit('created')
		// replace, not push: the form entry is consumed so Back reaches the list
		// rather than a stale, already-saved form.
		saveAndReplace({ name: 'Assignments' })
	},
	onError(err: FrappeResourceError) {
		toast.error(resourceErrorMessage(err, __('Error')))
		console.error(err)
	},
})

const saving = computed<boolean>(() =>
	Boolean(newAssignment.loading || assignmentDoc?.setValue?.loading)
)

const validateFields = (): boolean => {
	assignment.title = sanitizeOnWrite(assignment.title.trim())
	assignment.question = sanitizeOnWrite(assignment.question)
	if (assignment.enable_scheduling) {
		if (!assignment.schedule_start) {
			toast.error(__('Schedule Start is required when scheduling is enabled.'))
			return false
		}
		if (
			assignment.schedule_end &&
			new Date(assignment.schedule_end) <= new Date(assignment.schedule_start)
		) {
			toast.error(__('Schedule End must be after Schedule Start.'))
			return false
		}
	} else {
		assignment.schedule_start = null
		assignment.schedule_end = null
	}
	return true
}

const updateAssignment = (): void => {
	// setValue's beforeSubmit merges into `doc`, so it cannot run before the
	// fetch lands — documentResource.js:46-51 would Object.assign onto null.
	if (!assignmentDoc?.doc) return
	submitResource(
		assignmentDoc.setValue,
		{ ...assignment },
		{
			onSuccess() {
				toast.success(__('Assignment updated successfully'))
				// The edited row reaches the list on its own: setValue patches it
				// in every registered list resource for the doctype
				// (documentResource.js:50). Only a create needs the signal above.
				saveAndReplace({ name: 'Assignments' })
			},
			onError(err: FrappeResourceError) {
				toast.error(resourceErrorMessage(err, __('Error')))
				console.error(err)
			},
		}
	)
}

const saveAssignment = (): void => {
	if (!canManageAssignments.value) return
	if (!validateFields()) return
	if (isNew.value) newAssignment.submit()
	else updateAssignment()
}


const uploadedGuides = reactive<Array<{ name: string; url: string }>>([])

const validateGuideFile = (file: File) => {
	const ext = file.name.split('.').pop()?.toLowerCase() || ''
	const allowed = ['pdf', 'doc', 'docx', 'txt', 'rtf', 'odt', 'ppt', 'pptx', 'odp', 'xls', 'xlsx', 'csv', 'ods', 'zip', 'rar']
	if (!allowed.includes(ext)) {
		toast.error('Formato no permitido. Usa Word, PDF, Excel, PowerPoint, TXT o ZIP.')
		return 'Formato no permitido'
	}
}

const attachGuideToQuestion = (file: { file_url: string; file_name?: string }) => {
	const name = file.file_name || decodeURIComponent(file.file_url.split('/').pop() || 'Archivo guía')
	uploadedGuides.push({ name, url: file.file_url })
	const linkHtml = `<p><a href="${file.file_url}" target="_blank" rel="noopener noreferrer">📎 Descargar guía de tarea: ${name}</a></p>`
	assignment.question = (assignment.question || '') + linkHtml
	toast.success(`Archivo "${name}" adjuntado a la tarea`)
}

const removeGuide = (idx: number) => {
	const removed = uploadedGuides.splice(idx, 1)[0]
	if (removed && assignment.question) {
		const escaped = removed.url.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
		assignment.question = assignment.question.replace(
			new RegExp(`<p><a[^>]*href="${escaped}"[^>]*>.*?<\/a><\/p>`, 'g'),
			''
		)
	}
}

const assignmentOptions = computed(() => {
	return [
		{ label: 'Archivo (PDF, Word, TXT, PPT, Excel) y/o Enlace', value: 'Document' },
		{ label: 'Solo PDF', value: 'PDF' },
		{ label: 'Imagen', value: 'Image' },
		{ label: 'Respuesta escrita en línea', value: 'Text' },
		{ label: 'Solo Enlace (URL)', value: 'URL' },
	]
})
</script>


<style scoped>
/* ASSIGNMENT-FORM-BLUE-UI-V2 */

/* Conservar los textos en negro */
.assignment-form-blue {
    color: #171717;
}

.assignment-form-blue :deep(label),
.assignment-form-blue :deep(p),
.assignment-form-blue :deep(span),
.assignment-form-blue :deep(input),
.assignment-form-blue :deep(select),
.assignment-form-blue :deep(textarea),
.assignment-form-blue :deep([role="combobox"]),
.assignment-form-blue :deep([role="option"]),
.assignment-question-editor :deep(.ProseMirror) {
    color: #171717 !important;
}

/* Campos blancos con bordes azul claro */
.assignment-form-blue :deep(input),
.assignment-form-blue :deep(select),
.assignment-form-blue :deep(textarea),
.assignment-form-blue :deep([role="combobox"]) {
    background-color: #FFFFFF !important;
    border-color: #D5E5F7 !important;
    border-radius: 9px;
}

.assignment-form-blue :deep(input::placeholder),
.assignment-form-blue :deep(textarea::placeholder) {
    color: #8996A5 !important;
}

/* Sombras y foco azul claro */
.assignment-form-blue :deep(input:focus),
.assignment-form-blue :deep(select:focus),
.assignment-form-blue :deep(textarea:focus),
.assignment-form-blue :deep([role="combobox"]:focus) {
    border-color: #79A9DC !important;
    box-shadow: 0 0 0 3px rgba(121, 169, 220, 0.20) !important;
    outline: none !important;
}

/* Selector de curso: eliminar superficies grises */
.assignment-course-control :deep([class*="bg-surface-gray"]),
.assignment-course-control :deep([class*="bg-gray"]),
.assignment-course-control :deep([class*="surface-elevation"]) {
    background-color: #FFFFFF !important;
    border-color: #D5E5F7 !important;
    box-shadow: 0 3px 12px rgba(89, 145, 205, 0.13) !important;
}

.assignment-course-control :deep(button),
.assignment-course-control :deep(input),
.assignment-course-control :deep([role="combobox"]) {
    background-color: #FFFFFF !important;
    border-color: #D5E5F7 !important;
    color: #171717 !important;
}

.assignment-course-control :deep(button:hover) {
    background-color: #EAF3FF !important;
}

/* Opciones desplegables */
.assignment-form-blue :deep([role="option"]:hover),
.assignment-form-blue :deep([role="option"][aria-selected="true"]) {
    background-color: #EAF3FF !important;
    color: #171717 !important;
}

/* Interruptor de programación */
.assignment-scheduling-control :deep([role="switch"]) {
    border-color: #B8CCE1 !important;
}

.assignment-scheduling-control :deep([role="switch"][aria-checked="true"]) {
    background-color: #2876BC !important;
    border-color: #2876BC !important;
}

/* Editor de la pregunta */
.assignment-question-editor {
    border-radius: 9px;
}

.assignment-question-editor :deep(.border-outline-gray-2),
.assignment-question-editor :deep(.border-outline-gray-1) {
    border-color: #D5E5F7 !important;
}

.assignment-question-editor :deep([data-testid="rich-text-editor"]) {
    border-color: #D5E5F7 !important;
    border-radius: 9px;
    background-color: #FFFFFF !important;
    box-shadow: 0 3px 12px rgba(89, 145, 205, 0.10);
    overflow: hidden;
}

.assignment-question-editor :deep(button:hover) {
    background-color: #EAF3FF !important;
    color: #171717 !important;
}

/* Botón Revisar entregas: azul tenue */
:deep(.assignment-review-button) {
    background-color: #EAF3FF !important;
    border: 1px solid #CFE2F7 !important;
    color: #24547D !important;
    border-radius: 9px !important;
    box-shadow: 0 2px 7px rgba(89, 145, 205, 0.10) !important;
    transition: background-color 0.2s ease, box-shadow 0.2s ease;
}

:deep(.assignment-review-button:hover) {
    background-color: #DCEBFC !important;
    border-color: #B8D3F1 !important;
    color: #1456A8 !important;
    box-shadow: 0 3px 9px rgba(89, 145, 205, 0.16) !important;
}

/* Botón Guardar */
:deep(.assignment-save-button) {
    background-color: #2876BC !important;
    border-color: #2876BC !important;
    color: #FFFFFF !important;
    border-radius: 9px !important;
    box-shadow: 0 3px 10px rgba(40, 118, 188, 0.25) !important;
    transition: background-color 0.2s ease, box-shadow 0.2s ease;
}

:deep(.assignment-save-button:hover) {
    background-color: #1456A8 !important;
    border-color: #1456A8 !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 13px rgba(40, 118, 188, 0.30) !important;
}

</style>
