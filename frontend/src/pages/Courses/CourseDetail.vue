<template>
	<TabbedDetailPage
		ref="page"
		class="course-management"
		:tabs="tabs"
		:breadcrumbs="breadcrumbs"
		:published="Boolean(course.data?.published)"
		:loading="!course.data"
		:doc="course"
		doc-prop="course"
	>
		<template #actions="{ tab }">
			<template v-if="tab?.key === 'settings' && courseFormRef">
				<Badge v-if="courseFormRef.isDirty" theme="amber">
					{{ __('Sin guardar') }}
				</Badge>
				<Dropdown
					:options="courseOptions"
					:button="{
						icon: 'lucide-ellipsis',
						variant: 'ghost',
						label: __('Opciones del curso'),
					}"
					side="bottom"
					align="end"
				/>
				<Button
					v-if="user.data?.is_moderator && !isMobile"
					:variant="course.data?.published ? 'subtle' : 'solid'"
					:theme="course.data?.published ? 'red' : 'gray'"
					:loading="publishToggle.loading"
					@click="togglePublishCourse"
				>
					{{ course.data?.published ? __('Despublicar') : __('Publicar') }}
				</Button>
				<Tooltip
					v-if="!courseFormRef.isDirty"
					:text="__('No hay cambios que guardar')"
					:hoverDelay="100"
				>
					<HeaderButton :label="__('Guardar')" variant="solid" disabled />
				</Tooltip>
				<ShortcutTooltip v-else :label="__('Guardar')" combo="Mod+S">
					<HeaderButton
						:label="__('Guardar')"
						variant="solid"
						@click="courseFormRef.submitCourse()"
					/>
				</ShortcutTooltip>
			</template>
			<template v-if="tab?.key === 'editor' && editorSelected">
				<Tooltip v-if="isMobile" :text="__('Vista del estudiante')">
					<Button
						variant="outline"
						class="!size-9 !bg-[#EAF3FF] hover:!bg-[#EAF3FF] active:!bg-[#EAF3FF] !border !border-[#0878D1] !text-[#0B5CAD] hover:!text-[#0B5CAD] !shadow-none"
						:label="__('Vista del estudiante')"
						:route="studentViewRoute"
					>
						<template #icon>
							<span class="lucide-eye size-4" />
						</template>
					</Button>
				</Tooltip>
				<Button v-else variant="outline" class="!bg-[#EAF3FF] hover:!bg-[#EAF3FF] active:!bg-[#EAF3FF] !border !border-[#0878D1] !text-[#0B5CAD] hover:!text-[#0B5CAD] !shadow-none" :route="studentViewRoute">
					<template #prefix>
						<span class="lucide-eye size-4" />
					</template>
					{{ __('Vista del estudiante') }}
				</Button>
			</template>
			<Button
				v-if="tab?.key === 'dashboard' && course.data && isMobile"
				variant="solid"
				class="!size-9 !bg-[#0878D1] !text-white !border-[#0878D1] hover:!bg-[#0563B2] hover:!border-[#0563B2] !shadow-none"
				:label="__('Matricular')"
				:tooltip="__('Matricular')"
				@click="openEnrollForm()"
			>
				<template #icon>
					<span class="lucide-plus size-4" />
				</template>
			</Button>
			<Button
				v-else-if="tab?.key === 'dashboard' && course.data"
				variant="solid"
                            class="!bg-[#0878D1] !text-white !border-[#0878D1] hover:!bg-[#0563B2] hover:!border-[#0563B2] !shadow-none"
				@click="openEnrollForm()"
			>
				{{ __('Matricular') }}
			</Button>
		</template>

		<template #solo>
			<CourseOverview v-if="course.data" :course="course" />
			<SkeletonLoader v-else variant="course-page" />
		</template>

		<template #tab-body-editor>
			<div
				v-if="isMobile && editorSelected"
				class="flex items-center gap-2 border-b bg-surface-base px-5 py-2.5"
			>
				<Button
					variant="subtle"
					class="!size-9"
					:label="__('Lección anterior')"
					:disabled="!courseEditorRef?.hasPrev"
					@click="courseEditorRef?.goPrev()"
				>
					<template #icon>
						<span class="lucide-chevron-left size-4" />
					</template>
				</Button>
				<div
					class="min-w-0 flex-1 text-center text-p-xs font-medium tabular-nums text-ink-gray-6"
				>
					<span v-if="courseEditorRef?.lessonTotal">
						{{ courseEditorRef?.lessonIndex }} /
						{{ courseEditorRef?.lessonTotal }}
					</span>
				</div>
				<Button
					variant="subtle"
					class="!size-9"
					:label="__('Siguiente lección')"
					:disabled="!courseEditorRef?.hasNext"
					@click="courseEditorRef?.goNext()"
				>
					<template #icon>
						<span class="lucide-chevron-right size-4" />
					</template>
				</Button>
			</div>
			<CourseEditor
				ref="courseEditorRef"
				:course="course"
				v-model:selected="editorSelected"
			/>
		</template>

		<template #overlay="{ tab }">
			<Button
				v-if="isMobile && tab?.key === 'editor'"
				variant="outline"
				size="md"
				class="absolute bottom-4 end-4 z-10 !h-11 !rounded-full !px-4 !shadow-lg"
				@click="courseEditorRef?.openChapters()"
			>
				<template #prefix>
					<span class="lucide-layers size-4" />
				</template>
				{{ __('Módulos') }}
			</Button>

			<div
				v-if="tab?.key === 'editor' && course.data"
				class="pointer-events-none absolute inset-x-0 top-0 z-10 hidden md:flex"
			>
				<div class="w-[70%]" />
				<!-- h-12 is the tab strip's height: the bar sits level with it, so
				     the two bottom borders have to meet. -->
				<div
					class="pointer-events-auto flex h-12 w-[30%] items-center justify-between gap-x-2 border-s border-b bg-surface-base px-5"
				>
					<div class="text-p-base-medium text-ink-gray-9">
						{{ __('Módulos') }}
					</div>
					<Button size="sm" class="!bg-[#0D8CF0] hover:!bg-[#0D8CF0] active:!bg-[#0D8CF0] !border !border-[#0D8CF0] !text-white hover:!text-white !shadow-none" @click="courseEditorRef?.openAddChapter()">
						<template #prefix>
							<span class="lucide-plus size-4" />
						</template>
						{{ __('Agregar') }}
					</Button>
				</div>
			</div>
		</template>
	</TabbedDetailPage>
	<RouterView />
</template>

<script setup lang="ts">
import { computed, inject, markRaw, ref, useTemplateRef, watch } from 'vue'
import type { ComputedRef } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import type { Router } from 'vue-router'
import {
	Badge,
	Button,
	createResource,
	Dropdown,
	Tooltip,
	toast,
	usePageMeta,
} from 'frappe-ui'
import type { FrappeResourceError } from 'frappe-ui'
import { sessionStore } from '@/stores/session'
import { useScreenSize } from '@/utils/composables'
import TabbedDetailPage from '@/components/Layouts/pages/TabbedDetailPage.vue'
import type { DetailTab } from '@/components/Layouts/pages/TabbedDetailPage.vue'
import CourseOverview from '@/pages/Courses/CourseOverview.vue'
import SkeletonLoader from '@/components/SkeletonLoader.vue'
import CourseDashboard from '@/pages/Courses/CourseDashboard.vue'
import CourseGradebook from '@/pages/Courses/CourseGradebook.vue'
import CourseEditor from '@/pages/Courses/CourseEditor.vue'
import CourseForm from '@/pages/Courses/CourseForm.vue'
import ShortcutTooltip from '@/components/ShortcutTooltip.vue'
import HeaderButton from '@/components/HeaderButton.vue'
import { openFormRoute } from '@/composables/useFormRoute'
import type {
	CourseDetails,
	CourseInstructorInfo,
	Resource,
	SessionUser,
} from '@/types'

type Brand = { name?: string; logo?: string; favicon?: string }

const { brand } = sessionStore() as { brand: Brand }
const router: Router = useRouter()
const route = useRoute()
const user = inject<SessionUser>('$user')!
const { isMobile } = useScreenSize()

interface EditorSelection {
	chapterNumber: string
	lessonNumber: string
	number: string
	title?: string
}

const editorSelected = ref<EditorSelection | null>(null)

const studentViewRoute = computed(() => ({
	name: 'Lesson',
	params: {
		courseName: props.courseName,
		chapterNumber: editorSelected.value?.chapterNumber,
		lessonNumber: editorSelected.value?.lessonNumber,
	},
	query: { studentView: 1 },
}))

type CourseMenuItem = {
	label: string
	icon: string
	theme?: string
	onClick: () => void
}
type CourseFormApi = {
	isDirty: boolean
	submitCourse: () => void
	courseMenu: CourseMenuItem[]
}
const page = useTemplateRef('page')

const courseFormRef = computed<CourseFormApi | null>(
	() => (page.value?.instanceFor('settings') ?? null) as CourseFormApi | null
)

type CourseEditorApi = {
	saveSelectedLesson: () => void
	isDirty: ComputedRef<boolean>
	openAddChapter: () => void
	lessonIndex: ComputedRef<number>
	lessonTotal: ComputedRef<number>
	hasPrev: ComputedRef<boolean>
	hasNext: ComputedRef<boolean>
	goPrev: () => void
	goNext: () => void
	openChapters: () => void
}
const courseEditorRef = ref<CourseEditorApi | null>(null)

const publishToggle = createResource({
	url: 'frappe.client.set_value',
	makeParams() {
		return {
			doctype: 'LMS Course',
			name: course.data?.name,
			fieldname: 'published',
			value: course.data?.published ? 0 : 1,
		}
	},
	onSuccess() {
		toast.success(
			course.data?.published ? __('Curso despublicado') : __('Curso publicado')
		)
		course.reload()
	},
	onError(err: FrappeResourceError) {
		const msg =
			err.messages?.[0] ?? __('No se pudo actualizar el estado de publicación')
		toast.error(msg)
	},
}) as Resource<unknown>

// On a phone the publish toggle joins the ... menu, where it keeps a written
// label. An icon-only globe gave no hint that it publishes the course.
const courseOptions = computed<CourseMenuItem[]>(() => {
	const menu = courseFormRef.value?.courseMenu ?? []
	if (!isMobile.value || !user.data?.is_moderator) return menu
	return [
		{
			label: course.data?.published
				? __('Despublicar curso')
				: __('Publicar curso'),
			icon: course.data?.published ? 'lucide-globe-lock' : 'lucide-globe',
			onClick: () => togglePublishCourse(),
		},
		...menu,
	]
})

function togglePublishCourse() {
	publishToggle.submit()
}

// The enrollment form is a child route now, not a modal the dashboard tab owned,
// so the button navigates instead of reaching into the tab instance. Hash and
// query both travel: the hash names the tab this page returns to, and the query
// holds CourseEditor's open lesson.
function openEnrollForm() {
	openFormRoute(router, {
		name: 'NewCourseEnrollment',
		params: { courseName: props.courseName },
		hash: route.hash,
		query: { ...route.query },
	})
}

const props = defineProps<{
	courseName: string
}>()

// No `cache` key: it would be read once at setup, so the reload below (this
// component is reused when you jump straight from one course to another) would
// file the new course's data under the course you arrived on.
const course = createResource({
	url: 'lms.lms.utils.get_course_details',
	makeParams() {
		return {
			course: props.courseName,
		}
	},
	auto: true,
}) as Resource<CourseDetails | null>

const tabs = computed<DetailTab[]>(() => [
	{
		key: 'overview',
		label: __('Resumen'),
		component: markRaw(CourseOverview),
		icon: 'lucide-list',
		when: isAdmin.value,
		flow: true,
		rendersHeading: true,
	},
	{
		key: 'dashboard',
		label: __('Panel'),
		component: markRaw(CourseDashboard),
		icon: 'lucide-trending-up',
		when: isAdmin.value,
	},
	{
		key: 'gradebook',
		label: __('Libreta de notas'),
		component: markRaw(CourseGradebook),
		icon: 'lucide-clipboard-list',
		when: isAdmin.value,
	},
	{
		key: 'editor',
		label: __('Editor del curso'),
		shortLabel: __('Editor'),
		component: markRaw(CourseEditor),
		icon: 'lucide-book-open',
		when: isAdmin.value,
	},
	{
		key: 'settings',
		label: __('Configuración'),
		component: markRaw(CourseForm),
		icon: 'lucide-settings-2',
		when: isAdmin.value,
		flow: true,
	},
])

watch(
	() => props.courseName,
	() => {
		course.reload()
	}
)

watch(course, () => {
	if (!isAdmin.value && !course.data?.published && !course.data?.upcoming) {
		router.push({
			name: 'Courses',
		})
	}
})

const isInstructor = (): boolean => {
	let user_is_instructor = false
	course.data?.instructors.forEach((instructor: CourseInstructorInfo) => {
		if (!user_is_instructor && instructor.name == user.data?.name) {
			user_is_instructor = true
		}
	})
	return user_is_instructor
}

const isAdmin = computed<boolean>(() => {
        return (
                Boolean(user.data?.is_moderator) ||
                Boolean(user.data?.is_system_manager) ||
                user.data?.name === 'Administrator' ||
                isInstructor()
        )
})

const breadcrumbs = computed(() => {
	const crumbs: {
		label: string
		route: { name: string; params?: Record<string, string> }
	}[] = [{ label: __('Cursos'), route: { name: 'Courses' } }]
	if (course.data) {
		crumbs.push({
			label: course.data.title,
			route: { name: 'CourseDetail', params: { courseName: course.data.name } },
		})
	}
	return crumbs
})

usePageMeta(() => {
	return {
		title: course.data?.title,
		icon: brand.favicon,
	}
})
</script>

<style scoped>
.course-management {
	background: var(--surface-base);
}

.course-management :deep([role='tablist']) {
	border-bottom: 1px solid #DCE6F1;
	background: var(--surface-base);
}

.course-management :deep([role='tab'][aria-selected='true']) {
	color: #235B91;
}

/* COURSE-FORM-CENTERING-V1 */
/* El panel de la pestaña debe ocupar todo el espacio disponible. */
.course-management :deep(.detail-tabs) {
    width: 100%;
    min-width: 0;
}

.course-management :deep([role='tabpanel'][data-state='active']) {
    width: 100%;
    max-width: none;
    align-self: stretch;
    min-width: 0;
}

/* END COURSE-FORM-CENTERING-V1 */

</style>
