
<template>
	<SkeletonLoader v-if="!course.data" variant="course-page" />

	<div v-else class="course-overview p-5">
		<!-- PORTADA PANORÁMICA -->
		<section class="course-overview__hero">
			<img
				v-if="course.data.image"
				:src="safeUrl(course.data.image)"
				:alt="course.data.title"
				class="course-overview__hero-image"
			/>

			<div class="course-overview__hero-overlay"></div>

			<div class="course-overview__hero-content">
				<div
					v-if="course.data.category"
					class="course-overview__category"
				>
					<span class="lucide-sparkles size-4" aria-hidden="true" />
					{{ course.data.category }}
				</div>

				<h1>{{ course.data.title }}</h1>

				<p
					v-if="course.data.short_introduction"
					class="course-overview__hero-description"
				>
					{{ course.data.short_introduction }}
				</p>

				<div class="course-overview__hero-meta">
					<router-link
						v-if="course.data.category"
						:to="{
							name: 'Courses',
							query: { category: course.data.category },
						}"
						class="course-overview__meta-item"
					>
						<span class="lucide-tag size-4" />
						{{ course.data.category }}
					</router-link>

					<div
						v-if="course.data.enrollments"
						class="course-overview__meta-item"
					>
						<span class="lucide-users-round size-4" />
						{{ formatAmount(course.data.enrollments) }}
						{{ __('estudiantes') }}
					</div>

					<div
						v-if="course.data.instructors?.length"
						class="course-overview__instructors"
					>
						<span
							class="h-6 me-1"
							:class="{
								'avatar-group overlap':
									course.data.instructors.length > 1,
							}"
						>
							<UserAvatar
								v-for="instructor in course.data.instructors"
								:key="instructor.name"
								:user="instructor"
							/>
						</span>

						<CourseInstructors
							:instructors="course.data.instructors"
						/>
					</div>
				</div>

				<div
					v-if="course.data.tags"
					class="course-overview__tags"
				>
					<Badge
						v-for="tag in course.data.tags.split(', ')"
						:key="tag"
						theme="gray"
						size="lg"
					>
						{{ tag }}
					</Badge>
				</div>
			</div>
		</section>

		<!-- MATRÍCULA PARA MÓVILES -->
		<div class="course-overview__mobile-enrollment">
			<CourseCardOverlay :course="course" />
		</div>

		<!-- CONTENIDO Y MATRÍCULA LATERAL -->
		<div class="course-overview__layout">
			<main class="course-overview__main">
				<!-- CONTENIDO DEL CURSO -->
                                <!-- CALENDARIO Y CRONOGRAMA DEL CURSO -->
                                <section id="courseScheduleSection" class="course-overview__panel mb-6">
                                    <div class="mb-4">
                                        <div>
                                            <h3 class="text-lg font-extrabold text-[#0F2744]">Calendario y Cronograma del Curso</h3>
                                            <p class="mt-1 text-sm text-ink-gray-6">
                                                Fechas de sesiones sincrónicas, acceso a videollamadas, grabaciones y actividades programadas.
                                            </p>
                                        </div>
                                    </div>

                                    <div v-if="courseSchedule.length" class="overflow-x-auto rounded-xl border border-outline-gray-2 bg-surface-white">
                                        <table class="min-w-full divide-y divide-outline-gray-2 text-sm">
                                            <thead class="bg-surface-gray-1 text-left text-xs font-semibold uppercase text-ink-gray-6">
                                                <tr>
                                                    <th class="px-4 py-3">Sesión</th>
                                                    <th class="px-4 py-3">Tema</th>
                                                    <th class="px-4 py-3">Fecha y Hora</th>
                                                    <th class="px-4 py-3">Clase / Grabación</th>
                                                    <th class="px-4 py-3">Recursos y Tarea</th>
                                                </tr>
                                            </thead>
                                            <tbody class="divide-y divide-outline-gray-2">
                                                <tr v-for="row in courseSchedule" :key="row.lesson" class="hover:bg-surface-gray-1">
                                                    <td class="px-4 py-3 font-medium text-ink-gray-9 whitespace-nowrap">
                                                        Sesión {{ row.lesson_number }}
                                                    </td>
                                                    <td class="px-4 py-3">
                                                        <router-link
                                                            :to="{
                                                                name: 'Lesson',
                                                                params: {
                                                                    courseName: course.data.name,
                                                                    chapterNumber: row.lesson_number.split('-')[0],
                                                                    lessonNumber: row.lesson_number.split('-')[1],
                                                                },
                                                            }"
                                                            class="font-semibold text-[#0B5CAD] hover:underline"
                                                        >
                                                            {{ row.title }}
                                                        </router-link>
                                                        <div class="text-xs text-ink-gray-5">{{ row.chapter_title }}</div>
                                                    </td>
                                                    <td class="px-4 py-3 whitespace-nowrap text-ink-gray-7">
                                                        {{ row.session_datetime || 'Por programar' }}
                                                    </td>
                                                    <td class="px-4 py-3 whitespace-nowrap space-x-2">
                                                        <a
                                                            v-if="row.live_class_link"
                                                            :href="row.live_class_link"
                                                            target="_blank"
                                                            rel="noopener noreferrer"
                                                            class="inline-flex items-center rounded-md bg-[#0878D1] px-2.5 py-1 text-xs font-medium text-white hover:bg-[#0563B2]"
                                                        >
                                                            En vivo
                                                        </a>
                                                        <a
                                                            v-if="row.recorded_class_link"
                                                            :href="row.recorded_class_link"
                                                            target="_blank"
                                                            rel="noopener noreferrer"
                                                            class="inline-flex items-center rounded-md border border-outline-gray-3 bg-surface-gray-1 px-2.5 py-1 text-xs font-medium text-ink-gray-8 hover:bg-surface-gray-2"
                                                        >
                                                            Grabación
                                                        </a>
                                                        <span v-if="!row.live_class_link && !row.recorded_class_link" class="text-xs text-ink-gray-5">
                                                            Pendiente
                                                        </span>
                                                    </td>
                                                    <td class="px-4 py-3 text-xs text-ink-gray-7 space-y-1">
                                                        <div>Materiales: <span class="font-semibold text-[#0F2744]">{{ row.materials_count }}</span></div>
                                                        <div v-if="row.has_assignment" class="text-[#0B5CAD] font-semibold">
                                                            Tarea: {{ row.assignment_title }}
                                                        </div>
                                                        <div v-if="row.quiz_title" class="text-[#116728] font-medium">
                                                            Cuestionario: {{ row.quiz_title }}
                                                        </div>
                                                    </td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                    <div v-else class="rounded-xl border border-dashed border-outline-gray-3 bg-surface-gray-1 p-6 text-center text-sm text-ink-gray-6">
                                        Aún no hay sesiones registradas en el cronograma de este curso.
                                    </div>
                                </section>

				<section class="course-overview__panel">
					<div
						class="flex flex-wrap items-baseline justify-between gap-4 mb-4"
					>
						<h2>{{ __('Contenido del curso') }}</h2>

						<div class="text-base text-ink-gray-6">
							{{ outlineStats }}
						</div>
					</div>

					<div class="course-overview__outline border rounded-5 p-2">
						<SkeletonLoader
							v-if="outline.loading && !outline.data"
							variant="course-outline"
							:count="10"
						/>

						<div
							v-else-if="!hasCourseContent"
							class="flex items-center justify-center px-4 py-10 text-center"
						>
							<span class="text-sm text-ink-gray-6">
								{{
									__('El contenido de este curso estará disponible pronto.')
								}}
							</span>
						</div>

						<CourseOutline
							v-else
							:courseName="course.data.name"
							:getProgress="course.data.membership ? true : false"
							:editorLinks="isCourseAdmin"
						/>
					</div>
				</section>

				<!-- DESCRIPCIÓN -->
				<section
					v-if="course.data.description"
					class="course-overview__panel space-y-3"
				>
					<h2>{{ __('Sobre este curso') }}</h2>

					<div
						v-safe-html:rich="course.data.description"
						class="ProseMirror prose prose-sm max-w-none !whitespace-normal prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2"
					/>
				</section>

				<!-- DOCUMENTOS -->
				<CourseDocuments
					:courseName="course.data.name"
					:canManage="isCourseAdmin"
				/>
			</main>

			<!-- MATRÍCULA PARA ESCRITORIO -->
			<aside class="course-overview__sidebar">
				<CourseCardOverlay :course="course" />

				<CourseCreatorCard
					:instructors="course.data.instructors || []"
				/>
			</aside>
		</div>
	</div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { safeUrl } from '@/utils/safeUrl'
import { computed, inject, watch } from 'vue'
import { createResource, Badge } from 'frappe-ui'
import { formatAmount } from '@/utils/'
import type {
	CourseDetails,
	OutlineChapter,
	Resource,
	SessionUser,
} from '@/types'
import CourseCardOverlay from '@/components/CourseCardOverlay.vue'
import CourseOutline from '@/components/CourseOutline.vue'
import SkeletonLoader from '@/components/SkeletonLoader.vue'
import CourseInstructors from '@/components/CourseInstructors.vue'
import CourseCreatorCard from '@/components/CourseCreatorCard.vue'
import CourseDocuments from '@/components/Courses/CourseDocuments.vue'
import UserAvatar from '@/components/UserAvatar.vue'

const props = defineProps<{
	course: Resource<CourseDetails | null>
}>()

const user = inject<SessionUser>('$user')

const isCourseInstructor = computed<boolean>(() =>
	(props.course.data?.instructors || []).some(
		(i) => i.name === user?.data?.name
	)
)

const isCourseAdmin = computed<boolean>(
	() => Boolean(user?.data?.is_moderator) || isCourseInstructor.value
)

const outline = createResource({
	url: 'lms.lms.utils.get_course_outline',
	makeParams() {
		return { course: props.course.data?.name, progress: false }
	},
	auto: false,
}) as Resource<OutlineChapter[]>

watch(
	() => props.course.data?.name,
	(name) => {
		if (name) outline.fetch()
	},
	{ immediate: true }
)

const outlineStats = computed(() => {
	const chapters = outline.data || []
	const lessonCount = chapters.reduce(
		(acc, c) => acc + (c.lessons?.length || 0),
		0
	)
	const parts: string[] = []

	if (chapters.length) {
		parts.push(
			`${chapters.length} ${chapters.length === 1 ? 'sección' : 'secciones'}`
		)
	}

	if (lessonCount) {
		parts.push(`${lessonCount} ${lessonCount === 1 ? 'lección' : 'lecciones'}`)
	}

	return parts.join(' · ')
})

const hasCourseContent = computed(() => {
	const chapters = outline.data || []
	const lessonCount = chapters.reduce(
		(acc, c) => acc + (c.lessons?.length || 0),
		0
	)

	return chapters.length > 0 && lessonCount > 0
})
const courseSchedule = ref<any[]>([])
const scheduleResource = createResource({
    url: 'lms.lms.api.get_course_schedule',
    makeParams() {
        return {
            course: props.course?.data?.name,
        }
    },
    auto: true,
    onSuccess(data: any[]) {
        courseSchedule.value = data || []
    },
})
</script>

<style scoped>
.course-overview {
	width: min(100%, 82rem);
	margin-inline: auto;
}

/* PORTADA */
.course-overview__hero {
	position: relative;
	isolation: isolate;
	display: flex;
	align-items: flex-end;
	min-height: 350px;
	overflow: hidden;
	padding: clamp(1.5rem, 4vw, 3.5rem);
	border-radius: 1.4rem;
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	background: linear-gradient(120deg, #102f59, #2563a8 65%, #38a4d8);
	/* token-exempt-end */
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	box-shadow: 0 16px 40px rgb(15 49 89 / 14%);
	/* token-exempt-end */
}

.course-overview__hero-image {
	position: absolute;
	z-index: -1;
	inset: 0;
	width: 100%;
	height: 100%;
	object-fit: cover;
	object-position: center;
}

.course-overview__hero-overlay {
	position: absolute;
	z-index: 0;
	inset: 0;
	background: linear-gradient(
		90deg,
		/* token-exempt-start: color literal original del diseño; conservar sin alterar */
		rgb(9 30 58 / 94%) 0%,
		/* token-exempt-end */
		/* token-exempt-start: color literal original del diseño; conservar sin alterar */
		rgb(13 45 82 / 82%) 48%,
		/* token-exempt-end */
		/* token-exempt-start: color literal original del diseño; conservar sin alterar */
		rgb(13 45 82 / 25%) 100%
		/* token-exempt-end */
	);
}

.course-overview__hero-content {
	position: relative;
	z-index: 1;
	width: 100%;
	max-width: 760px;
	color: white;
}

.course-overview__category {
	display: inline-flex;
	align-items: center;
	gap: 0.45rem;
	padding: 0.45rem 0.85rem;
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	border: 1px solid rgb(255 255 255 / 30%);
	/* token-exempt-end */
	border-radius: 999px;
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	background: rgb(255 255 255 / 13%);
	/* token-exempt-end */
	color: white;
	font-size: 0.78rem;
	font-weight: 700;
	backdrop-filter: blur(8px);
}

.course-overview__hero h1 {
	max-width: 720px;
	margin-top: 1rem;
	color: white;
	font-size: clamp(2rem, 4vw, 3.4rem);
	font-weight: 800;
	letter-spacing: -0.045em;
	line-height: 1.08;
}

.course-overview__hero-description {
	max-width: 650px;
	margin-top: 1rem;
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	color: rgb(255 255 255 / 88%);
	/* token-exempt-end */
	font-size: 1rem;
	line-height: 1.7;
}

.course-overview__hero-meta {
	display: flex;
	flex-wrap: wrap;
	align-items: center;
	gap: 1rem 1.5rem;
	margin-top: 1.5rem;
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	color: rgb(255 255 255 / 90%);
	/* token-exempt-end */
	font-size: 0.88rem;
}

.course-overview__meta-item {
	display: inline-flex;
	align-items: center;
	gap: 0.45rem;
	color: inherit;
}

.course-overview__meta-item:hover {
	color: white;
	text-decoration: underline;
}

.course-overview__instructors {
	display: flex;
	align-items: center;
	gap: 0.4rem;
}

.course-overview__tags {
	display: flex;
	flex-wrap: wrap;
	gap: 0.5rem;
	margin-top: 1.25rem;
}

.course-overview__tags :deep(*) {
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	border-color: rgb(255 255 255 / 25%);
	/* token-exempt-end */
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	background: rgb(255 255 255 / 13%);
	/* token-exempt-end */
	color: white;
}

/* DISTRIBUCIÓN */
.course-overview__layout {
	display: grid;
	grid-template-columns: minmax(0, 1fr) 320px;
	align-items: start;
	gap: 2rem;
	margin-top: 2rem;
}

.course-overview__main {
	display: flex;
	min-width: 0;
	flex-direction: column;
	gap: 1.5rem;
}

.course-overview__sidebar {
	position: sticky;
	top: 1.25rem;
	display: flex;
	min-width: 0;
	flex-direction: column;
	gap: 1.5rem;
}

.course-overview__mobile-enrollment {
	display: none;
}

/* PANELES */
.course-overview__panel {
	padding: 1.5rem;
	border: 1px solid var(--outline-gray-2);
	border-radius: 1.1rem;
	background: var(--surface-base);
	/* token-exempt-start: color literal original del diseño; conservar sin alterar */
	box-shadow: 0 8px 24px rgb(25 65 110 / 5%);
	/* token-exempt-end */
}

.course-overview__panel h2 {
	color: var(--ink-gray-9);
	font-size: 1.35rem;
	font-weight: 700;
	letter-spacing: -0.025em;
}

.course-overview__outline {
	border-color: var(--outline-gray-2);
	background: var(--surface-base);
}

/* TABLET */
@media (min-width: 768px) and (max-width: 900px) {
	.course-overview__layout {
		grid-template-columns: minmax(0, 1fr) 290px;
		gap: 1.25rem;
	}
}

/* MÓVIL */
@media (max-width: 767px) {
	.course-overview {
		padding: 1rem;
	}

	.course-overview__hero {
		min-height: 320px;
		padding: 1.5rem;
		border-radius: 1rem;
	}

	.course-overview__hero-overlay {
		background: linear-gradient(
			0deg,
			/* token-exempt-start: color literal original del diseño; conservar sin alterar */
			rgb(9 30 58 / 95%) 0%,
			/* token-exempt-end */
			/* token-exempt-start: color literal original del diseño; conservar sin alterar */
			rgb(13 45 82 / 65%) 70%,
			/* token-exempt-end */
			/* token-exempt-start: color literal original del diseño; conservar sin alterar */
			rgb(13 45 82 / 25%) 100%
			/* token-exempt-end */
		);
	}

	.course-overview__hero h1 {
		font-size: clamp(1.8rem, 7vw, 2.5rem);
	}

	.course-overview__hero-description {
		font-size: 0.9rem;
	}

	.course-overview__hero-meta {
		gap: 0.75rem 1rem;
		font-size: 0.8rem;
	}

	.course-overview__layout {
		display: flex;
		flex-direction: column;
		gap: 1.25rem;
		margin-top: 1.25rem;
	}

	.course-overview__main {
		width: 100%;
	}

	.course-overview__sidebar {
		display: none;
	}

	.course-overview__mobile-enrollment {
		display: block;
		margin-top: 1.25rem;
	}

	.course-overview__panel {
		padding: 1rem;
		border-radius: 0.9rem;
	}

	.course-overview__panel h2 {
		font-size: 1.2rem;
	}
}

/* =========================================
   MEJORAS VISUALES AZUL
========================================= */

/* Portada: degradado con el azul principal */
.course-overview__hero {
        background: linear-gradient(120deg, #0B2A4F, #0A5DA8 60%, #0878D1);
        box-shadow: 0 16px 40px rgb(8 120 209 / 18%);
}

/* Datos de la portada como chips legibles */
.course-overview__meta-item,
.course-overview__instructors {
        padding: 0.4rem 0.85rem;
        border: 1px solid rgb(255 255 255 / 25%);
        border-radius: 999px;
        background: rgb(255 255 255 / 12%);
        backdrop-filter: blur(6px);
}

.course-overview__meta-item:hover {
        background: rgb(255 255 255 / 22%);
        text-decoration: none;
}

/* Nombre del instructor: antes casi invisible sobre el azul */
.course-overview__instructors > :last-child,
.course-overview__instructors > :last-child :deep(*) {
        color: #FFFFFF !important;
        font-weight: 600;
}

/* Paneles: acento azul superior y sombra suave */
.course-overview__panel {
        border: 1px solid #E2E8F0;
        border-top: 4px solid #0878D1;
        border-radius: 1rem;
        box-shadow: 0 4px 16px rgb(15 23 42 / 6%);
}

.course-overview__panel h2 {
        color: #0F2744;
        font-weight: 800;
}

/* Contador "2 secciones · 2 lecciones" como píldora azul */
.course-overview__panel > .flex > div:last-child {
        padding: 0.3rem 0.8rem;
        border: 1px solid #BFDBFE;
        border-radius: 999px;
        background: #EFF6FF;
        color: #0B5CAD;
        font-size: 0.82rem;
        font-weight: 600;
}

/* Contenido del curso: quitar la caja extra (caja dentro de caja) */
.course-overview__outline {
        padding: 0;
        border: 0;
        border-radius: 0;
        background: transparent;
}

/* Panel lateral y bloque de documentos con mismo radio */
.course-overview__sidebar :deep(> div) {
        border-radius: 1rem;
}

/* =========================================
   AJUSTES VISUALES 3
========================================= */

/* Quitar el conteo repetido de arriba a la derecha del título */
.course-overview__panel > .flex > div:last-child {
        display: none;
}
/* =========================================
   MEJORAS VISUALES SPRINT 4
========================================= */
#courseScheduleSection h2 {
        display: block !important;
        color: #0F2744 !important;
        font-size: 1.35rem !important;
        font-weight: 800 !important;
        margin-bottom: 0.25rem;
}

.course-overview__hero,
.course-overview__hero p,
.course-overview__hero span,
.course-overview__hero div {
        color: #F8FAFC;
}

.course-overview__hero .text-ink-gray-5,
.course-overview__hero .text-ink-gray-6,
.course-overview__hero .text-ink-gray-7,
.course-overview__hero .text-ink-gray-8 {
        color: #E2E8F0 !important;
}
</style>
