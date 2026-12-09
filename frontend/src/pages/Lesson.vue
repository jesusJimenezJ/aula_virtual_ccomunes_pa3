<template>
	<div v-if="lesson.data" class="lesson-experience">
		<PageHeader :breadcrumbs="breadcrumbs">
			<template #actions>
				<HeaderButton
					v-if="canEditLesson"
					:label="__('Vista del editor')"
					icon="lucide-pencil"
					:route="{
						name: 'CourseDetail',
						params: { courseName: courseName },
						hash: '#editor',
						query: { editLesson: `${chapterNumber}-${lessonNumber}` },
					}"
				/>
			</template>
		</PageHeader>

		<div
			v-if="isMobile && lessonTotal"
			class="flex items-center gap-2 border-b bg-surface-base px-5 py-2.5"
		>
			<Button
				variant="subtle"
				class="!size-9"
				:label="__('Lección anterior')"
				:disabled="!hasPrev"
				@click="goPrev()"
			>
				<template #icon>
					<span class="lucide-chevron-left size-4" />
				</template>
			</Button>
			<div
				class="min-w-0 flex-1 text-center text-p-xs font-medium tabular-nums text-ink-gray-6"
			>
				{{ lessonIndex }} / {{ lessonTotal }}
			</div>
			<Button
				v-if="canGoNext"
				variant="subtle"
				class="!size-9"
				:label="__('Siguiente lección')"
				@click="goNext()"
			>
				<template #icon>
					<span class="lucide-chevron-right size-4" />
				</template>
			</Button>
		</div>

		<div
			class="lesson-experience__layout grid md:grid-cols-[70%,30%] sm:min-h-[94vh]"
		>
			<div v-if="lesson.data.no_preview" class="sm:border-e">
				<div class="shadow rounded-5 w-3/4 mt-10 mx-auto text-center p-4">
					<div class="flex items-center justify-center mt-4 gap-x-2">
						<span class="lucide-lock-keyhole size-4 text-ink-gray-5" />
						<div class="text-lg-semibold text-ink-gray-7">
							{{ __('Esta lección está bloqueada') }}
						</div>
					</div>
					<div class="mt-1 mb-4 text-ink-gray-7">
						{{
							__(
								'Esta lección no está disponible en la vista previa. Matricúlate en el curso para acceder.'
							)
						}}
					</div>
					<Button
						v-if="user.data && !lesson.data.disable_self_learning"
						@click="enrollStudent()"
						variant="solid"
					>
						{{ __('Comenzar a aprender') }}
					</Button>
					<Badge
						theme="blue"
						size="lg"
						v-else-if="lesson.data.disable_self_learning"
						class="mt-2"
					>
						{{
							__(
								'Contacta al equipo académico para matricularte en este curso.'
							)
						}}
					</Badge>
					<Button v-else @click="redirectToLogin()">
						<template #prefix>
							<span class="lucide-log-in size-4" />
						</template>
						{{ __('Iniciar sesión') }}
					</Button>
				</div>
			</div>
			<div v-else-if="lesson.data.locked" class="sm:border-e">
				<LockedLessonNotice
					:redirect="!!lesson.data.redirect_to"
					:notFound="!!lesson.data.not_found"
					@done="goToCurrentLesson()"
				/>
			</div>
			<div
				v-else
				ref="lessonContainer"
				class="bg-surface-base min-w-0"
				:class="{
					'overflow-y-auto': zenModeEnabled,
				}"
			>
				<div
					class="sm:border-e pt-8 sm:pt-5 pb-10 h-full"
					:class="{
						'w-full md:w-3/5 mx-auto border-none !pt-10': zenModeEnabled,
					}"
				>
					<div class="px-5">
						<div
							class="flex flex-col space-y-3 md:space-y-0 md:flex-row md:items-center justify-between"
						>
							<div class="flex flex-col">
								<h1 class="text-4xl-semibold text-ink-gray-9">
									{{ lesson.data.title }}
								</h1>

								<div
									v-if="zenModeEnabled"
									tabindex="0"
									class="relative flex items-center gap-x-2 text-sm text-ink-gray-7 group w-fit mt-2"
								>
									<span>
										{{ lesson.data.chapter_title }} -
										{{ lesson.data.course_title }}
									</span>
									<span class="lucide-info size-3" aria-hidden="true" />
									<span class="sr-only">{{ progressLabel }}</span>
									<div
										class="hidden group-hover:block group-focus-within:block [@media(hover:none)]:block [@media(hover:none)]:static [@media(hover:none)]:mt-0 rounded-4 bg-surface-gray-10 px-2 py-1 text-xs text-ink-base shadow-xl absolute start-0 top-full mt-2"
										aria-hidden="true"
									>
										{{ progressLabel }}
									</div>
								</div>
							</div>

							<div
								v-if="!zenModeEnabled && !isMobile"
								class="flex items-center gap-x-2 mt-2 md:mt-0"
							>
								<Tooltip v-if="canGoZen()" :text="__('Modo de concentración')">
									<Button
										@click="goFullScreen()"
										:label="__('Modo de concentración')"
									>
										<template #icon>
											<span class="lucide-focus size-4" />
										</template>
									</Button>
								</Tooltip>
								<LessonNavButtons
									:hasPrev="!!lesson.data.prev"
									:hasNext="!!(lesson.data.next && canGoNext)"
									:courseName="courseName"
									@switch="switchLesson"
								/>
							</div>

							<div
								v-if="zenModeEnabled"
								class="flex items-center gap-x-2 mt-2 md:mt-0"
							>
								<Button
									@click="showDiscussionsInZenMode()"
									:label="__('Mostrar u ocultar conversaciones')"
								>
									<template #icon>
										<span class="lucide-message-circle-question size-4" />
									</template>
								</Button>
								<LessonNavButtons
									:hasPrev="!!lesson.data.prev"
									:hasNext="!!(lesson.data.next && canGoNext)"
									:courseName="courseName"
									@switch="switchLesson"
								/>
							</div>
						</div>

						<div v-if="!zenModeEnabled" class="flex items-center mt-4 md:mt-2">
							<span
								class="h-6 me-1"
								:class="{
									'avatar-group overlap': lesson.data.instructors?.length > 1,
								}"
							>
								<UserAvatar
									v-for="instructor in lesson.data.instructors"
									:key="instructor.name ?? instructor"
									:user="instructor"
								/>
							</span>
							<CourseInstructors
								v-if="lesson.data?.instructors"
								:instructors="lesson.data.instructors"
							/>
						</div>

						<div
							v-if="
								hasInstructorNotesToRender(lesson.data.instructor_content) &&
								allowInstructorContent()
							"
							class="bg-surface-gray-2 p-3 rounded-5 mt-6"
						>
							<h2 class="text-ink-gray-6 font-medium">
								{{ __('Notas del instructor') }}
							</h2>
							<div
								id="instructor-content"
								class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal"
							></div>
						</div>
						<div
							v-else-if="lesson.data.instructor_notes"
							class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal mt-8"
						>
							<LessonContent
								:key="lesson.data.name"
								:content="lesson.data.instructor_notes"
							/>
						</div>
						<div
							v-if="contentUnreadable"
							class="flex items-center gap-3 rounded-6 bg-surface-amber-2 p-3 mt-8"
						>
							<div
								class="grid size-7 shrink-0 place-items-center text-ink-amber-5"
							>
								<span class="lucide-circle-alert size-4" aria-hidden="true" />
							</div>
							<div class="flex min-w-0 flex-1 flex-col">
								<span class="text-p-sm-medium text-ink-gray-8">
									{{ __('No se pudo mostrar esta lección') }}
								</span>
								<span class="text-p-sm text-ink-gray-6">
									{{
										__(
											'El contenido está guardado en un formato que no se puede leer. Recarga la página y avisa a tu instructor si el problema continúa.'
										)
									}}
								</span>
							</div>
						</div>
						<div
							v-else-if="lesson.data.content"
							@mouseup="toggleInlineMenu"
							class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal mt-8"
						>
							<div id="editor"></div>
						</div>
						<div
							v-else
							class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal mt-8"
						>
							<LessonContent
								v-if="lesson.data?.body"
								:key="lesson.data.name"
								:content="lesson.data.body"
								:youtube="lesson.data.youtube"
								:quizId="lesson.data.quiz_id"
							/>
						</div>
					</div>
                        <!-- Sala Virtual, Materiales y Actividades de la Sesión -->
                        <div v-if="lesson.data" class="mt-6 px-5">
                            <div
                                v-if="canManageSession || hasPublishedSessionResources"
                                class="rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-5"
                            >
                                <div class="flex flex-wrap items-center justify-between gap-3">
                                    <h3 class="text-base font-semibold text-ink-gray-9">
                                        Sala Virtual, Materiales y Actividades de la Sesión
                                    </h3>
                                    <Button
                                        v-if="canManageSession"
                                        variant="outline"
                                        @click="showSessionConfig = !showSessionConfig"
                                    >
                                        {{ showSessionConfig ? 'Cerrar configuración' : 'Configurar sesión y recursos' }}
                                    </Button>
                                </div>

                                <!-- Formulario Docente -->
                                <div
                                    v-if="canManageSession && showSessionConfig"
                                    class="mt-4 space-y-4 rounded-xl border border-outline-gray-2 bg-white p-4"
                                >
                                    <div>
                                        <h4 class="text-sm font-semibold text-ink-gray-8 mb-3">
                                            Configuración Docente de la Sesión
                                        </h4>
                                        <div class="grid grid-cols-1 gap-3 md:grid-cols-3">
                                            <div>
                                                <label class="mb-1 block text-xs font-medium text-ink-gray-6">
                                                    Fecha y hora sincrónica
                                                </label>
                                                <input
                                                    v-model="sessionForm.session_datetime"
                                                    type="datetime-local"
                                                    class="w-full rounded-lg border border-outline-gray-3 px-3 py-1.5 text-sm"
                                                />
                                            </div>
                                            <div>
                                                <label class="mb-1 block text-xs font-medium text-ink-gray-6">
                                                    Link de clase sincrónica (Google Meet)
                                                </label>
                                                <input
                                                    v-model="sessionForm.live_class_link"
                                                    type="url"
                                                    placeholder="https://zoom.us/j/... o https://meet.google.com/..."
                                                    class="w-full rounded-lg border border-outline-gray-3 px-3 py-1.5 text-sm"
                                                />
                                            </div>
                                            <div>
                                                <label class="mb-1 block text-xs font-medium text-ink-gray-6">
                                                    Clase grabada (Enlace o archivo MP4)
                                                </label>
                                                <div class="flex gap-1.5">
                                                    <input
                                                        v-model="sessionForm.recorded_class_link"
                                                        type="text"
                                                        placeholder="https://... o sube un MP4"
                                                        class="w-full rounded-lg border border-outline-gray-3 px-3 py-1.5 text-sm"
                                                    />
                                                    <label class="inline-flex cursor-pointer items-center rounded-lg border border-outline-gray-3 bg-white px-3 py-1.5 text-xs font-medium text-ink-gray-8 hover:bg-surface-gray-2 whitespace-nowrap">
                                                        Subir MP4
                                                        <input
                                                            type="file"
                                                            accept="video/*"
                                                            class="hidden"
                                                            @change="(e) => uploadSessionAsset(e, (url) => (sessionForm.recorded_class_link = url))"
                                                        />
                                                    </label>
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    <!-- Generación automática vía API de Zoom, Google Meet o Microsoft Teams -->
                                    <div class="rounded-lg border border-[#116728]/25 bg-[#F5F9F6] p-3.5">
                                        <div class="flex flex-wrap items-center justify-between gap-2">
                                            <div>
                                                <div class="text-xs font-semibold text-[#116728]">
                                                    Generar sala automáticamente vía API (Google Meet)
                                                </div>
                                                <div class="text-[11px] text-ink-gray-6">
                                                    Crea la videoconferencia con la fecha/hora indicada arriba y rellena el enlace automáticamente.
                                                </div>
                                            </div>
                                            <div class="flex flex-wrap items-center gap-2 text-xs">
                                                <a
                                                    href="/app/lms-zoom-settings"
                                                    target="_blank"
                                                    class="font-medium text-[#116728] underline"
                                                >
                                                    Cuentas Zoom ({{ conferencingProviders.zoom.length }})
                                                </a>
                                                <span class="text-ink-gray-4">·</span>
                                                <a
                                                    href="/app/lms-google-meet-settings"
                                                    target="_blank"
                                                    class="font-medium text-[#116728] underline"
                                                >
                                                    Cuentas Meet ({{ conferencingProviders.google_meet.length }})
                                                </a>
                                                <span class="text-ink-gray-4">·</span>
                                                <button
                                                    type="button"
                                                    class="font-medium text-[#116728] underline"
                                                    @click="showTeamsSetup = !showTeamsSetup"
                                                >
                                                    Configurar Teams {{ conferencingProviders.teams.configured ? '(Activo)' : '' }}
                                                </button>
                                            </div>
                                        </div>

                                        <div class="mt-3 grid grid-cols-1 items-end gap-2.5 md:grid-cols-12">
                                            <div class="md:col-span-3">
                                                <label class="mb-1 block text-[11px] font-medium text-ink-gray-7">
                                                    Plataforma
                                                </label>
                                                <select
                                                    v-model="meetingGenerator.provider"
                                                    class="w-full rounded-lg border border-outline-gray-3 bg-white px-2.5 py-1.5 text-sm"
                                                >
                                                    <option value="Google Meet">Google Meet</option>
                                                    </select>
                                            </div>

                                            <div v-if="meetingGenerator.provider === 'Zoom'" class="md:col-span-4">
                                                <label class="mb-1 block text-[11px] font-medium text-ink-gray-7">
                                                    Cuenta Zoom configurada
                                                </label>
                                                <select
                                                    v-model="meetingGenerator.account_name"
                                                    class="w-full rounded-lg border border-outline-gray-3 bg-white px-2.5 py-1.5 text-sm"
                                                >
                                                    <option value="">Automática (primera activa)</option>
                                                    <option
                                                        v-for="acc in conferencingProviders.zoom"
                                                        :key="acc.name"
                                                        :value="acc.name"
                                                    >
                                                        {{ acc.account_name || acc.name }}
                                                    </option>
                                                </select>
                                            </div>

                                            <div v-else-if="meetingGenerator.provider === 'Google Meet'" class="md:col-span-4">
                                                <label class="mb-1 block text-[11px] font-medium text-ink-gray-7">
                                                    Cuenta Google Meet configurada
                                                </label>
                                                <select
                                                    v-model="meetingGenerator.account_name"
                                                    class="w-full rounded-lg border border-outline-gray-3 bg-white px-2.5 py-1.5 text-sm"
                                                >
                                                    <option value="">Automática (primera activa)</option>
                                                    <option
                                                        v-for="acc in conferencingProviders.google_meet"
                                                        :key="acc.name"
                                                        :value="acc.name"
                                                    >
                                                        {{ acc.account_name || acc.name }}
                                                    </option>
                                                </select>
                                            </div>

                                            <div v-else class="md:col-span-4">
                                                <label class="mb-1 block text-[11px] font-medium text-ink-gray-7">
                                                    Organizador Microsoft 365
                                                </label>
                                                <input
                                                    :value="conferencingProviders.teams.organizer_user_id || 'Sin configurar (haz clic arriba en Configurar Teams)'"
                                                    disabled
                                                    class="w-full rounded-lg border border-outline-gray-2 bg-surface-gray-2 px-2.5 py-1.5 text-xs text-ink-gray-6"
                                                />
                                            </div>

                                            <div class="md:col-span-2">
                                                <label class="mb-1 block text-[11px] font-medium text-ink-gray-7">
                                                    Duración (min)
                                                </label>
                                                <input
                                                    v-model.number="meetingGenerator.duration_minutes"
                                                    type="number"
                                                    min="15"
                                                    max="480"
                                                    step="15"
                                                    class="w-full rounded-lg border border-outline-gray-3 bg-white px-2.5 py-1.5 text-sm"
                                                />
                                            </div>

                                            <div class="md:col-span-3">
                                                <Button
                                                    variant="solid"
                                                    class="w-full"
                                                    :loading="generatingMeetingLink"
                                                    @click="generateSessionMeeting"
                                                >
                                                    Generar enlace {{ meetingGenerator.provider }}
                                                </Button>
                                            </div>
                                        </div>

                                        <!-- Panel desplegable para credenciales de Microsoft Teams (Graph API) -->
                                        <div
                                            v-if="showTeamsSetup"
                                            class="mt-3 space-y-2.5 rounded-lg border border-outline-gray-2 bg-white p-3"
                                        >
                                            <div class="text-xs font-semibold text-ink-gray-8">
                                                Credenciales Microsoft Graph API (Entra ID / Azure App Registration)
                                            </div>
                                            <div class="grid grid-cols-1 gap-2 md:grid-cols-2">
                                                <input
                                                    v-model="teamsCredentials.tenant_id"
                                                    type="text"
                                                    placeholder="Directory (Tenant) ID"
                                                    class="rounded-lg border border-outline-gray-3 px-2.5 py-1.5 text-xs"
                                                />
                                                <input
                                                    v-model="teamsCredentials.client_id"
                                                    type="text"
                                                    placeholder="Application (Client) ID"
                                                    class="rounded-lg border border-outline-gray-3 px-2.5 py-1.5 text-xs"
                                                />
                                                <input
                                                    v-model="teamsCredentials.client_secret"
                                                    type="password"
                                                    placeholder="Client Secret (dejar vacío para conservar el actual)"
                                                    class="rounded-lg border border-outline-gray-3 px-2.5 py-1.5 text-xs"
                                                />
                                                <input
                                                    v-model="teamsCredentials.organizer_user_id"
                                                    type="text"
                                                    placeholder="Organizer User ID (Object ID de usuario M365)"
                                                    class="rounded-lg border border-outline-gray-3 px-2.5 py-1.5 text-xs"
                                                />
                                            </div>
                                            <div class="flex justify-end gap-2">
                                                <Button variant="outline" size="sm" @click="showTeamsSetup = false">
                                                    Cancelar
                                                </Button>
                                                <Button
                                                    variant="solid"
                                                    size="sm"
                                                    :loading="savingTeamsCredentials"
                                                    @click="saveTeamsSetup"
                                                >
                                                    Guardar credenciales Teams
                                                </Button>
                                            </div>
                                        </div>
                                    </div>

                                    <div class="border-t border-outline-gray-2 pt-3">
                                        <div class="mb-2 flex items-center justify-between">
                                            <h4 class="text-sm font-semibold text-ink-gray-8">
                                                Materiales de la sesión (Presentación, Bibliografía PDF, Word, Drive)
                                            </h4>
                                            <Button variant="outline" size="sm" @click="addSessionMaterial">
                                                + Agregar material
                                            </Button>
                                        </div>
                                        <div v-if="sessionForm.materials.length" class="space-y-2">
                                            <div
                                                v-for="(mat, idx) in sessionForm.materials"
                                                :key="idx"
                                                class="grid grid-cols-1 items-center gap-2 md:grid-cols-12"
                                            >
                                                <select
                                                    v-model="mat.type"
                                                    class="rounded-lg border border-outline-gray-3 px-2.5 py-1.5 text-sm md:col-span-3"
                                                >
                                                    <option value="Presentación (PPT/Slides)">Presentación (PPT/Slides)</option>
                                                    <option value="Bibliografía (PDF)">Bibliografía (PDF)</option>
                                                    <option value="Documento (Word)">Documento (Word)</option>
                                                    <option value="Enlace Drive / Recurso">Enlace Drive / Recurso</option>
                                                </select>
                                                <input
                                                    v-model="mat.title"
                                                    type="text"
                                                    placeholder="Nombre del material (ej. Diapositivas Sesión 1)"
                                                    class="rounded-lg border border-outline-gray-3 px-2.5 py-1.5 text-sm md:col-span-4"
                                                />
                                                <div class="flex items-center gap-1.5 md:col-span-5">
                                                    <input
                                                        v-model="mat.url"
                                                        type="text"
                                                        placeholder="https://... o adjunta archivo"
                                                        class="w-full rounded-lg border border-outline-gray-3 px-2.5 py-1.5 text-sm"
                                                    />
                                                    <label class="inline-flex cursor-pointer items-center rounded-lg border border-outline-gray-3 bg-white px-2.5 py-1.5 text-xs font-medium text-ink-gray-8 hover:bg-surface-gray-2 whitespace-nowrap">
                                                        Adjuntar
                                                        <input
                                                            type="file"
                                                            class="hidden"
                                                            @change="(e) => uploadSessionAsset(e, (url) => (mat.url = url))"
                                                        />
                                                    </label>
                                                    <button
                                                        type="button"
                                                        class="px-2 text-xs font-medium text-ink-gray-6 hover:text-ink-red-3"
                                                        @click="sessionForm.materials.splice(idx, 1)"
                                                    >
                                                        Quitar
                                                    </button>
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    <div class="border-t border-outline-gray-2 pt-3">
                                        <h4 class="text-sm font-semibold text-ink-gray-8 mb-2">
                                            Tarea / Actividad de la Sesión
                                        </h4>
                                        <div class="grid grid-cols-1 gap-3 md:grid-cols-3">
                                            <input
                                                v-model="sessionForm.assignment.title"
                                                type="text"
                                                placeholder="Título de la tarea (ej. Control de lectura 1)"
                                                class="rounded-lg border border-outline-gray-3 px-3 py-1.5 text-sm"
                                            />
                                            <input
                                                v-model="sessionForm.assignment.due_date"
                                                type="datetime-local"
                                                class="rounded-lg border border-outline-gray-3 px-3 py-1.5 text-sm"
                                            />
                                            <input
                                                v-model="sessionForm.assignment.link"
                                                type="url"
                                                placeholder="Enlace de entrega o formulario (opcional)"
                                                class="rounded-lg border border-outline-gray-3 px-3 py-1.5 text-sm"
                                            />
                                        </div>
                                        <textarea
                                            v-model="sessionForm.assignment.instructions"
                                            rows="2"
                                            placeholder="Indicaciones o consigna de la tarea para los estudiantes..."
                                            class="mt-2 w-full rounded-lg border border-outline-gray-3 p-2.5 text-sm"
                                        />
                                    </div>

                                    <div class="flex justify-end">
                                        <Button
                                            variant="solid"
                                            :loading="savingSessionResources"
                                            @click="submitSessionResources"
                                        >
                                            Guardar programación y recursos
                                        </Button>
                                    </div>
                                </div>

                                <!-- Vista Estudiante / Resumen publicado -->
                                <div v-else-if="hasPublishedSessionResources" class="mt-4 space-y-3">
                                    <div class="flex flex-wrap items-center gap-3">
                                        <span
                                            v-if="sessionForm.session_datetime"
                                            class="rounded-lg bg-white px-3 py-1.5 text-xs font-medium text-ink-gray-7 border border-outline-gray-2"
                                        >
                                            Fecha y hora: {{ sessionForm.session_datetime.replace('T', ' ') }}
                                        </span>
                                        <a
                                            v-if="sessionForm.live_class_link"
                                            :href="sessionForm.live_class_link"
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            class="inline-flex items-center rounded-lg bg-[#116728] px-3.5 py-1.5 text-xs font-semibold text-white hover:opacity-95"
                                        >
                                            Unirse a clase sincrónica
                                        </a>
                                        <a
                                            v-if="sessionForm.recorded_class_link"
                                            :href="sessionForm.recorded_class_link"
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            class="inline-flex items-center rounded-lg border border-[#116728] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#116728] hover:bg-[#116728]/5"
                                        >
                                            Ver clase grabada
                                        </a>
                                    </div>

                                    <div v-if="sessionForm.materials.length" class="rounded-lg border border-outline-gray-2 bg-white p-3">
                                        <div class="text-xs font-semibold uppercase tracking-wide text-ink-gray-6 mb-2">
                                            Materiales de la sesión
                                        </div>
                                        <ul class="space-y-1.5">
                                            <li
                                                v-for="(mat, idx) in sessionForm.materials"
                                                :key="idx"
                                                class="flex items-center justify-between text-sm"
                                            >
                                                <span>
                                                    <strong class="text-ink-gray-8">{{ mat.type }}:</strong>
                                                    {{ mat.title || mat.url }}
                                                </span>
                                                <a
                                                    v-if="mat.url"
                                                    :href="mat.url"
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    class="text-xs font-semibold text-[#116728] hover:underline"
                                                >
                                                    Abrir recurso
                                                </a>
                                            </li>
                                        </ul>
                                    </div>

                                    <div
                                        v-if="sessionForm.assignment.title || sessionForm.assignment.instructions"
                                        class="rounded-lg border border-[#CA9969]/50 bg-[#FAF7F2] p-3.5"
                                    >
                                        <div class="flex flex-wrap items-center justify-between gap-2">
                                            <div class="text-sm font-semibold text-[#116728]">
                                                Actividad / Tarea: {{ sessionForm.assignment.title }}
                                            </div>
                                            <span v-if="sessionForm.assignment.due_date" class="text-xs text-ink-gray-6">
                                                Entrega: {{ sessionForm.assignment.due_date.replace('T', ' ') }}
                                            </span>
                                        </div>
                                        <p v-if="sessionForm.assignment.instructions" class="mt-1.5 text-sm text-ink-gray-7 whitespace-pre-line">
                                            {{ sessionForm.assignment.instructions }}
                                        </p>
                                        <a
                                            v-if="sessionForm.assignment.link"
                                            :href="sessionForm.assignment.link"
                                            target="_blank"
                                            rel="noopener noreferrer"
                                            class="mt-2 inline-block text-xs font-semibold text-[#116728] underline"
                                        >
                                            Ir al enlace de entrega
                                        </a>
                                    </div>
                                </div>
                            </div>
                        </div>
					<div
						v-if="lesson.data"
						class="mt-10 pb-20 pt-5 border-t px-5"
						ref="discussionsContainer"
					>
<TabButtons
                            v-if="tabs.length > 1"
                            :options="tabs"
                            v-model="currentTab"
                            class="w-fit mb-8"
                        />
                        <Notes
                            v-if="currentTab === 'Notes'"
                            :lesson="lesson.data?.name"
                            v-model:notes="notes"
                            @updateNotes="updateNotes"
                        />
                        <div v-else-if="currentTab === 'Announcements'" class="space-y-4">
                            <div>
                                <h3 class="text-lg font-semibold text-ink-gray-9">
                                    Avisos del Curso
                                </h3>
                                <p class="text-sm text-ink-gray-6">
                                    Comunicados e indicaciones importantes del docente para los estudiantes.
                                </p>
                            </div>

                            <!-- Formulario docente para publicar nuevo aviso -->
                            <div
                                v-if="canManageSession"
                                class="space-y-3 rounded-xl border border-blue-200 bg-blue-50/40 p-4"
                            >
                                <div class="text-sm font-semibold text-ink-gray-8">
                                    Publicar nuevo aviso para los estudiantes
                                </div>
                                <input
                                    v-model="newAnnouncementTitle"
                                    type="text"
                                    placeholder="Título del aviso (ej. Recordatorio de evaluación parcial)"
                                    class="w-full rounded-lg border border-outline-gray-3 bg-white px-3 py-2 text-sm"
                                />
                                <textarea
                                    v-model="newAnnouncementContent"
                                    rows="3"
                                    placeholder="Escribe aquí el comunicado para todos los estudiantes del curso..."
                                    class="w-full rounded-lg border border-outline-gray-3 bg-white p-3 text-sm"
                                />
                                <div class="flex justify-end">
                                    <Button
                                        variant="solid"
                                        :loading="publishingAnnouncement"
                                        @click="submitCourseAnnouncement"
                                    >
                                        Publicar aviso
                                    </Button>
                                </div>
                            </div>

                            <!-- Listado de avisos -->
                            <div v-if="courseAnnouncements.length" class="space-y-3">
                                <div
                                    v-for="item in courseAnnouncements"
                                    :key="item.name"
                                    class="rounded-xl border border-outline-gray-2 bg-white p-4 shadow-sm"
                                >
                                    <div class="flex items-start justify-between gap-3">
                                        <div>
                                            <h4 class="text-sm font-semibold text-ink-gray-9">
                                                {{ item.title }}
                                            </h4>
                                            <div class="mt-0.5 text-xs text-ink-gray-5">
                                                Publicado por {{ item.author_name }} · {{ item.creation }}
                                            </div>
                                        </div>
                                        <button
                                            v-if="canManageSession"
                                            type="button"
                                            class="text-xs font-medium text-ink-gray-6 hover:text-ink-red-3"
                                            @click="removeCourseAnnouncement(item.name)"
                                        >
                                            Eliminar
                                        </button>
                                    </div>
                                    <p class="mt-3 text-sm leading-relaxed text-ink-gray-8 whitespace-pre-line">
                                        {{ item.content }}
                                    </p>
                                </div>
                            </div>
                            <div
                                v-else
                                class="rounded-xl border border-dashed border-outline-gray-3 p-6 text-center text-sm text-ink-gray-6"
                            >
                                Aún no hay avisos publicados para este curso.
                            </div>
                        </div>

                        <div v-else-if="currentTab === 'FAQ'" class="space-y-4">
                            <div>
                                <h3 class="text-lg font-semibold text-ink-gray-9">
                                    Preguntas Frecuentes (FAQ)
                                </h3>
                                <p class="text-sm text-ink-gray-6">
                                    Orientación rápida sobre el desarrollo del curso, evaluaciones y certificación.
                                </p>
                            </div>
                            <div class="divide-y divide-outline-gray-2 rounded-xl border border-outline-gray-2 bg-white">
                                <div v-for="(faq, idx) in courseFaqs" :key="idx" class="p-4">
                                    <button
                                        type="button"
                                        class="flex w-full items-center justify-between text-left text-sm font-semibold text-ink-gray-9 hover:text-[#116728]"
                                        @click="openFaqIdx = openFaqIdx === idx ? null : idx"
                                    >
                                        <span>{{ faq.q }}</span>
                                        <span class="ml-3 text-base font-bold text-[#116728]">
                                            {{ openFaqIdx === idx ? '−' : '+' }}
                                        </span>
                                    </button>
                                    <p
                                        v-if="openFaqIdx === idx"
                                        class="mt-2 text-sm leading-relaxed text-ink-gray-6"
                                    >
                                        {{ faq.a }}
                                    </p>
                                </div>
                            </div>
                        </div>

                        <Discussions
                            v-else-if="currentTab === 'Forum' || allowDiscussions"
                            :title="'Foro'"
                            :doctype="'Course Lesson'"
                            :docname="lesson.data.name"
                            :key="'forum-' + lesson.data.name"
                            :emptyStateText="
                                __('Haz una pregunta para recibir ayuda de la comunidad.')
                            "
                        />
					</div>
				</div>
			</div>
			<aside v-if="!isMobile" class="sticky top-10 h-[94vh]">
				<StudentLessonSidebar
					:courseName="courseName"
					:courseTitle="lesson.data.course_title"
					:progress="lessonProgress"
					:selectedLessonNumber="`${chapterNumber}-${lessonNumber}`"
					:completedLesson="completedLesson"
				/>
			</aside>
		</div>

		<div
			v-if="isMobile"
			class="pointer-events-none sticky bottom-4 z-10 flex justify-end px-4"
		>
			<Button
				variant="outline"
				class="pointer-events-auto !h-11 !rounded-full !px-4 !shadow-lg"
				@click="showChapters = true"
			>
				<template #prefix>
					<span class="lucide-layers size-4" />
				</template>
				{{ __('Módulos') }}
			</Button>
		</div>

		<BottomSheet v-if="isMobile" v-model="showChapters">
			<template #header>
				<div class="min-w-0 truncate text-p-lg-semibold text-ink-gray-9">
					{{ lesson.data.course_title }}
				</div>
			</template>
			<StudentLessonSidebar
				:courseName="courseName"
				:progress="lessonProgress"
				:selectedLessonNumber="`${chapterNumber}-${lessonNumber}`"
				:completedLesson="completedLesson"
				:hideHeader="true"
				@select-lesson="showChapters = false"
			/>
		</BottomSheet>
	</div>
	<InlineLessonMenu
		v-if="lesson.data?.name"
		v-model="showInlineMenu"
		:lesson="lesson.data?.name"
		v-model:notes="notes"
		@updateNotes="updateNotes"
	/>
</template>
<script setup lang="ts">
import {
	Badge,
	Button,
	call,
	createListResource,
	createResource,
	TabButtons,
	Tooltip,
	usePageMeta,
	toast,
} from 'frappe-ui'
import type { FrappeResourceError } from 'frappe-ui'
import {
	computed,
	watch,
	inject,
	reactive,
	ref,
	onMounted,
	onBeforeUnmount,
	nextTick,
} from 'vue'
import { useRouter, useRoute } from 'vue-router'
import type { RouteLocationRaw } from 'vue-router'
import {
	getEditorTools,
	enablePlyr,
	highlightText,
	sanitizeEditorJs,
} from '@/utils'
import { sessionStore } from '@/stores/session'
import { useSidebar } from '@/stores/sidebar'
import { useSettings } from '@/stores/settings'
import { useScreenSize } from '@/utils/composables'
import {
	resolveDwellSeconds,
	isVideoComplete,
	shouldStartDwellTimer,
	shouldAttachVideoFallback,
} from '@/utils/lessonProgress'
import EditorJS from '@editorjs/editorjs'
import LessonContent from '@/components/LessonContent.vue'
import CourseInstructors from '@/components/CourseInstructors.vue'
import ProgressBar from '@/components/ProgressBar.vue'
import Discussions from '@/components/Discussions.vue'
import CourseOutline from '@/components/CourseOutline.vue'
import LockedLessonNotice from '@/components/LockedLessonNotice.vue'
import LessonNavButtons from '@/components/LessonNavButtons.vue'
import StudentLessonSidebar from '@/components/StudentLessonSidebar.vue'
import BottomSheet from '@/components/BottomSheet.vue'
import PageHeader from '@/components/Layouts/pages/PageHeader.vue'
import HeaderButton from '@/components/HeaderButton.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import Notes from '@/components/Notes/Notes.vue'
import InlineLessonMenu from '@/components/Notes/InlineLessonMenu.vue'
import { parseStoredEditorJs } from '@/utils/lessonForm'
import { isLessonSelection } from '@/utils/lessonSelection'
import { getLmsRoute } from '@/utils/basePath'
import { provideStudentView } from '@/composables/useStudentView'
import type { UserResource } from '@/composables/useStudentView'
import type { Note, Notes as NotesResource } from '@/types'

interface LessonProgressEvent {
	course: string
	lesson: string
	progress: number
}

interface LessonSocket {
	on: (event: string, handler: (data: LessonProgressEvent) => void) => void
	off: (event: string, handler: (data: LessonProgressEvent) => void) => void
}

interface LessonPayload {
	locked?: boolean
	is_scorm_package?: boolean
	chapter_name?: string
	membership?: { progress?: number } | null
	content?: string | null
	instructor_content?: string | null
}

interface OutlineChapter {
	lessons?: { number: string; locked?: boolean }[]
}

interface PlayerEvent {
	detail?: { code?: number; message?: string }
}

// The subset of Plyr (and its YouTube/Vimeo `embed`) this page drives.
interface LessonPlayer {
	source: string
	currentTime: number
	duration: number
	embed: { seekTo: (seconds: number, allowSeekAhead: boolean) => void }
	on: (event: string, handler: (event: PlayerEvent) => void) => void
	play: () => void
	pause: () => void
	_lmsEndedAttached?: boolean
}

interface WatchedVideo {
	source: string
	watch_time: number
}

type TrackedVideo = HTMLVideoElement & {
	_lmsErrorAttached?: boolean
	_lmsEndedAttached?: boolean
}

type LessonTab = { label: string; value: string }
type Crumb = { label: string; route: RouteLocationRaw }

const router = useRouter()
const route = useRoute()
const realUser = inject<UserResource>('$user')!
// A component's own provide() is invisible to its own inject(), so read the
// handles provideStudentView returns rather than calling useStudentView().
const { isStudentView, mockedUser } = provideStudentView(
	realUser,
	() => route.query.studentView === '1'
)
// Shadows every user.data read below and in every child, so the page renders
// exactly what a student sees.
const user = mockedUser
const socket = inject<LessonSocket>('$socket')!
const allowDiscussions = ref(false)
const editor = ref<EditorJS | null>(null)
const instructorEditor = ref<EditorJS | null>(null)
const lessonProgress = ref(0)
const lessonContainer = ref<HTMLElement | null>(null)
const zenModeEnabled = ref(false)
const hasQuiz = ref(false)
const discussionsContainer = ref<HTMLElement | null>(null)
const timer = ref(0)
const { brand } = sessionStore()
const sidebarStore = useSidebar()
const plyrSources = ref<LessonPlayer[]>([])
const showInlineMenu = ref(false)
const currentTab = ref<string | undefined>(undefined)
const completedLesson = ref<string | null>(null)
const settingsStore = useSettings()
const { isMobile } = useScreenSize()
const showChapters = ref(false)
let timerInterval: ReturnType<typeof setInterval> | undefined

const tabs = ref<LessonTab[]>([])

const props = defineProps<{
	courseName: string
	chapterNumber: string
	lessonNumber: string
}>()

let collapsedByLesson = false
const isCourseAdmin = () =>
	Boolean(user.data?.is_moderator || user.data?.is_instructor)

onMounted(() => {
    setTimeout(() => {
        document.querySelectorAll('img').forEach((img) => {
            const src = (img.getAttribute('src') || '').trim()
            if (/\.(pptx?|docx?|xlsx?)(\?.*)?$/i.test(src)) {
                const fileName = decodeURIComponent(src.split('/').pop().split('?')[0])
                const box = document.createElement('div')
                box.className = 'flex items-center justify-between gap-3 rounded-lg border border-gray-200 bg-gray-50 p-3.5 my-3'
                box.innerHTML = `<div class="flex items-center gap-3 min-w-0"><span class="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-amber-600 text-xs font-bold text-white uppercase">${fileName.split('.').pop()}</span><div class="min-w-0"><p class="truncate text-sm font-semibold text-gray-900">${fileName}</p><p class="text-xs text-gray-500">Material descargable de la sesión</p></div></div><a href="${src}" target="_blank" download class="shrink-0 rounded-md bg-gray-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-gray-800">Descargar presentación</a>`
                img.replaceWith(box)
            }
        })
    }, 400)
	startTimer()
	// Keep the app sidebar open for admins/instructors so they can navigate
	// while reviewing; only collapse it for students to maximise reading space.
	if (!isCourseAdmin()) {
		sidebarStore.isSidebarCollapsed = true
		collapsedByLesson = true
	}
	document.addEventListener('fullscreenchange', attachFullscreenEvent)
	socket.on('update_lesson_progress', onLessonProgress)
})

const onLessonProgress = (data: LessonProgressEvent): void => {
	if (data.course !== props.courseName) return
	lessonProgress.value = data.progress
	// A quiz or an assignment completes its lesson by calling
	// mark_lesson_progress directly, never touching this page's progress
	// resource, so this event is the only signal that they unlocked the next
	// lesson. The server now addresses it to the completing member alone.
	// Skip the ones the progress resource already reloaded for.
	if (data.lesson !== completedLesson.value) outline.reload()
}

const attachFullscreenEvent = () => {
	if (document.fullscreenElement) {
		zenModeEnabled.value = true
		allowDiscussions.value = false
	} else {
		zenModeEnabled.value = false
		if (!hasQuiz.value) {
			allowDiscussions.value = true
		}
	}
}

onBeforeUnmount(() => {
	document.removeEventListener('fullscreenchange', attachFullscreenEvent)
	// Without this the handler outlives the page, and every revisit adds another
	// one — so a single progress event fires one outline reload per past visit.
	socket.off('update_lesson_progress', onLessonProgress)
	if (collapsedByLesson) sidebarStore.isSidebarCollapsed = false
	trackVideoWatchDuration()
})

const lesson = createResource({
	url: 'lms.lms.utils.get_lesson',
	makeParams(values?: { chapter: string; lesson: string }) {
		return {
			course: props.courseName,
			chapter: values ? values.chapter : props.chapterNumber,
			lesson: values ? values.lesson : props.lessonNumber,
		}
	},
	auto: true,
})

// The stored body would not parse, so there is nothing to render and nothing
// the student can do about it. Say so rather than show a lesson with no body.
const contentUnreadable = ref(false)

// A single stored block is EditorJS's empty default, so notes only count from
// two up. Unreadable notes render nothing at all.
const hasInstructorNotesToRender = (
	instructorContent: string | null | undefined
): instructorContent is string =>
	(parseStoredEditorJs(instructorContent)?.blocks?.length ?? 0) > 1

const setupLesson = (data: LessonPayload): void => {
	if (Object.keys(data).length === 0) {
		router.push({
			name: 'CourseDetail',
			params: { courseName: props.courseName },
		})
		return
	}
	if (data.locked) {
		return
	}
	if (data.is_scorm_package) {
		router.push({
			name: 'SCORMChapter',
			params: {
				courseName: props.courseName,
				chapterName: data.chapter_name,
			},
		})
	}
	lessonProgress.value = data.membership?.progress ?? 0
	contentUnreadable.value = false
	if (data.content) {
		editor.value = renderEditor('editor', data.content)
		contentUnreadable.value = !editor.value
	}
	if (hasInstructorNotesToRender(data.instructor_content))
		instructorEditor.value = renderEditor(
			'instructor-content',
			data.instructor_content
		)
	editor.value?.isReady.then(() => {
		checkIfDiscussionsAllowed()
	})
	checkQuiz()
}

const checkQuiz = () => {
	if (!editor.value && lesson.body) {
		const quizRegex = /\{\{ Quiz\(".*"\) \}\}/
		hasQuiz.value = quizRegex.test(lesson.body)
		if (!hasQuiz.value && !zenModeEnabled) {
			allowDiscussions.value = true
		} else {
			allowDiscussions.value = false
		}
	}
}

// Returns null when the stored payload will not parse. Throwing aborts
// setupLesson mid-way and takes the timer, video sources and notes with it.
const openLinksInNewTab = (holder: string): void => {
	const root = document.getElementById(holder)
	if (!root) return
	root.querySelectorAll('a').forEach((a) => {
		a.setAttribute('target', '_blank')
		a.setAttribute('rel', 'noopener noreferrer')
	})
}

const renderEditor = (holder: string, content: string): EditorJS | null => {
	const data = parseStoredEditorJs(content)
	if (!data) return null
	// A fresh child per editor, so a late destroy() of the previous one cannot
	// empty it. Attached after render: the holder is under v-if="lesson.data".
	const host = document.createElement('div')
	nextTick(() => document.getElementById(holder)?.replaceChildren(host))
	return new EditorJS({
		holder: host,
		tools: getEditorTools(false, {}, { studentView: isStudentView.value }),
		data: sanitizeEditorJs(data),
		readOnly: true,
		defaultBlock: 'embed',
		i18n: {
			direction: document.documentElement.dir === 'rtl' ? 'rtl' : 'ltr',
		},
		onReady: () => openLinksInNewTab(holder),
	})
}

// Video-ended fires markProgress + trackVideoWatchDuration in parallel,
// and trackVideoWatchDuration's getPlyrSourceDetails calls markProgress
// again. Without an in-flight guard the two save_progress requests race
// and the second one fails with TimestampMismatchError on LMS Enrollment.
let progressSubmitting = false
const markProgress = () => {
	if (progressSubmitting) return
	// Only enrolled students record progress; a moderator previewing has no
	// membership row so save_progress would no-op server-side but still
	// flip the in-memory `completedLesson` and show a green tick that
	// vanishes on refresh.
	if (
		!user.data ||
		!lesson.data ||
		!lesson.data.membership ||
		lesson.data.progress
	)
		return
	progressSubmitting = true
	progress.submit(
		{},
		{
			onSuccess() {
				progressSubmitting = false
			},
			onError(err: unknown) {
				progressSubmitting = false
				console.error(err)
			},
		}
	)
}

const progress = createResource({
	url: 'lms.lms.doctype.course_lesson.course_lesson.save_progress',
	makeParams() {
		return {
			lesson: lesson.data.name,
			course: props.courseName,
		}
	},
	onSuccess(data: number) {
		lessonProgress.value = data
		completedLesson.value = lesson.data?.name
		// Reload here rather than waiting on the socket, so this page's own
		// completion unlocks the next lesson even where realtime is unavailable.
		outline.reload()
	},
})

const notes = createListResource({
	doctype: 'LMS Lesson Note',
	filters: {
		lesson: lesson.data?.name,
		member: user.data?.name,
	},
	fields: ['name', 'color', 'highlighted_text', 'note'],
	onSuccess(data: Note[]) {
		data.forEach((note) => {
			setTimeout(() => {
				highlightText(note)
			}, 500)
		})
	},
})

const breadcrumbs = computed(() => {
	const crumbs: Crumb[] = [{ label: __('Cursos'), route: { name: 'Courses' } }]
	crumbs.push({
		label: lesson?.data?.course_title,
		route: { name: 'CourseDetail', params: { courseName: props.courseName } },
	})
	crumbs.push({
		label: lesson?.data?.title,
		route: {
			name: 'Lesson',
			params: {
				courseName: props.courseName,
				chapterNumber: props.chapterNumber,
				lessonNumber: props.lessonNumber,
			},
			query: studentViewQuery.value,
		},
	})
	return crumbs
})

const outline = createResource({
	url: 'lms.lms.utils.get_course_outline',
	cache: ['course_outline_student', props.courseName, 'progress'],
	makeParams() {
		return {
			course: props.courseName,
			progress: true,
		}
	},
	auto: false,
})
outline.fetch()

watch(
	() => props.courseName,
	() => outline.reload()
)

const lessonNumbers = computed<string[]>(() =>
	(outline.data ?? []).flatMap(
		(c: OutlineChapter) => c.lessons?.map((l) => l.number) ?? []
	)
)
const currentIndex = computed(() =>
	lessonNumbers.value.indexOf(`${props.chapterNumber}-${props.lessonNumber}`)
)
const lessonTotal = computed(() => lessonNumbers.value.length)
const progressLabel = computed(() =>
	__('{0}% completed').format(Math.ceil(lesson.data?.membership?.progress ?? 0))
)
const lessonIndex = computed(() =>
	currentIndex.value >= 0 ? currentIndex.value + 1 : 0
)
const hasPrev = computed(() => currentIndex.value > 0)
const hasNext = computed(
	() => currentIndex.value >= 0 && currentIndex.value < lessonTotal.value - 1
)
const outlineLessons = computed(() =>
	(outline.data ?? []).flatMap((c: OutlineChapter) => c.lessons ?? [])
)
const nextLessonLocked = computed(
	() => !!outlineLessons.value[currentIndex.value + 1]?.locked
)
const outlineReady = computed(() => Array.isArray(outline.data))
// Next used to be outline-independent (v-if="lesson.data.next"). Keep that
// behaviour until the outline resolves, and if it never does: an unresolved,
// errored or rate-limited outline would otherwise hide Next AND the Back to
// Course fallback, leaving no forward affordance at all — on ungated courses too.
const canGoNext = computed(() => {
	if (!outlineReady.value) return !!lesson.data?.next
	return hasNext.value && !nextLessonLocked.value
})

const goToLessonNumber = (
	number: string,
	{ replace = false }: { replace?: boolean } = {}
): void => {
	trackVideoWatchDuration()
	const [chapterNumber, lessonNumber] = number.split('-')
	const target = {
		name: 'Lesson',
		params: {
			courseName: props.courseName,
			chapterNumber,
			lessonNumber,
		},
		query: studentViewQuery.value,
	}
	if (replace) router.replace(target)
	else router.push(target)
}

const goToCurrentLesson = () => {
	if (lesson.data?.redirect_to)
		goToLessonNumber(lesson.data.redirect_to, { replace: true })
}

const goPrev = () => {
	if (hasPrev.value)
		goToLessonNumber(lessonNumbers.value[currentIndex.value - 1])
}

const goNext = () => {
	// The mobile pager is driven by the outline, so it needs the outline-derived
	// index too — canGoNext alone can be true before the outline resolves.
	if (canGoNext.value && hasNext.value)
		goToLessonNumber(lessonNumbers.value[currentIndex.value + 1])
}

const switchLesson = (direction: 'prev' | 'next'): void => {
	if (direction === 'next' && !canGoNext.value) return
	trackVideoWatchDuration()
	let target =
		direction === 'prev'
			? lesson.data.prev.split('.')
			: lesson.data.next.split('.')

	const [chapterNumber, lessonNumber] = target
	router.push({
		name: 'Lesson',
		params: {
			courseName: props.courseName,
			chapterNumber,
			lessonNumber,
		},
		query: studentViewQuery.value,
	})
}

watch(
	[() => route.params.chapterNumber, () => route.params.lessonNumber],
	async (
		[newChapterNumber, newLessonNumber],
		[oldChapterNumber, oldLessonNumber]
	) => {
		if (newChapterNumber || newLessonNumber) {
			plyrSources.value = []
			await nextTick()
			resetLessonState(newChapterNumber, newLessonNumber)
			updateNotes()
			checkIfDiscussionsAllowed()
			checkQuiz()
		}
	}
)

const resetLessonState = (
	newChapterNumber: string | string[],
	newLessonNumber: string | string[]
): void => {
	destroyEditors()
	allowDiscussions.value = false
	lesson.submit({
		chapter: newChapterNumber,
		lesson: newLessonNumber,
	})
	videoFallbackArmed = false
	fallbackGeneration++
	clearInterval(timerInterval)
	timer.value = 0
}

const trackVideoWatchDuration = () => {
	if (!lesson.data?.membership) return
	let videoDetails = getVideoDetails()
	videoDetails = videoDetails.concat(getPlyrSourceDetails())
	call('lms.lms.api.track_video_watch_duration', {
		lesson: lesson.data.name,
		videos: videoDetails,
	})
}

const getVideoDetails = (): WatchedVideo[] => {
	const details: WatchedVideo[] = []
	const videos = document.querySelectorAll('video')
	if (videos.length > 0) {
		videos.forEach((video) => {
			if (isVideoComplete(video.currentTime, video.duration)) markProgress()
			details.push({
				source: video.src,
				watch_time: video.currentTime,
			})
		})
	}
	return details
}

const getPlyrSourceDetails = (): WatchedVideo[] => {
	const details: WatchedVideo[] = []
	plyrSources.value.forEach((source) => {
		if (isVideoComplete(source.currentTime, source.duration)) markProgress()
		let src = cleanYouTubeUrl(source.source)
		details.push({
			source: src,
			watch_time: source.currentTime,
		})
	})
	return details
}

const cleanYouTubeUrl = (url: string): string => {
	if (!url) return url
	const urlObj = new URL(url)
	urlObj.searchParams.delete('t')
	return urlObj.toString()
}

watch(
	() => lesson.data,
	async (data: LessonPayload) => {
		setupLesson(data)
		// Settings drive dwell + enforcement; if they haven't resolved yet
		// the timer reads undefined and falls back to 30s. Await the
		// resource so the admin-configured dwell time wins from the first
		// lesson load.
		if (settingsStore.settings?.promise) {
			try {
				await settingsStore.settings.promise
			} catch {}
		}
		startTimer()
		await getPlyrSource()
		updateNotes()
		const hasVideoListener =
			plyrSources.value.length > 0 || !!document.querySelector('video')
		const enforceVideo = Boolean(
			Number(settingsStore.settings?.data?.enforce_video_completion ?? 0)
		)
		// When the lesson has video AND enforcement is on, suppress dwell so
		// completion is gated on play-to-end. When enforcement is off, dwell
		// runs for every lesson type (including YouTube/Plyr), so admins can
		// set a short dwell to mark video lessons complete without a full
		// playthrough.
		if (!shouldStartDwellTimer({ hasVideo: hasVideoListener, enforceVideo })) {
			clearInterval(timerInterval)
		}
		if (
			shouldAttachVideoFallback({ hasVideo: hasVideoListener, enforceVideo })
		) {
			document.querySelectorAll<TrackedVideo>('video').forEach((video) => {
				if (video._lmsErrorAttached) return
				video._lmsErrorAttached = true
				const gen = fallbackGeneration
				video.addEventListener(
					'error',
					() => {
						if (gen !== fallbackGeneration) return
						fallbackToDwellTimer('html5-video-error')
					},
					{ once: true }
				)
			})
		}
	}
)

const getPlyrSource = async () => {
	await nextTick()
	if (plyrSources.value.length == 0) {
		plyrSources.value = await enablePlyr()
		const enforceVideo = Boolean(
			Number(settingsStore.settings?.data?.enforce_video_completion ?? 0)
		)
		if (
			shouldAttachVideoFallback({
				hasVideo: plyrSources.value.length > 0,
				enforceVideo,
			})
		) {
			plyrSources.value.forEach((player) => {
				let readyFired = false
				const gen = fallbackGeneration
				player.on('ready', () => {
					readyFired = true
				})
				player.on('error', (event) => {
					if (gen !== fallbackGeneration) return
					fallbackToDwellTimer(
						'plyr-error: ' + (event?.detail?.message || 'unknown')
					)
				})
				setTimeout(() => {
					if (!readyFired && gen === fallbackGeneration) {
						fallbackToDwellTimer('plyr-no-ready-15s')
					}
				}, 15000)
			})
		}
	}
	updateVideoWatchDuration()
}

const updateVideoWatchDuration = () => {
	if (lesson.data.videos && lesson.data.videos.length > 0) {
		lesson.data.videos.forEach((video: WatchedVideo) => {
			if (video.source.includes('youtube') || video.source.includes('vimeo')) {
				updatePlyrVideoTime(video)
			} else {
				updateVideoTime(video)
			}
		})
	}
	attachVideoEndedListeners()
}

const attachVideoEndedListeners = () => {
	const onVideoEnded = () => {
		markProgress()
		trackVideoWatchDuration()
	}

	document.querySelectorAll<TrackedVideo>('video').forEach((video) => {
		if (!video._lmsEndedAttached) {
			video.addEventListener('ended', onVideoEnded)
			video._lmsEndedAttached = true
		}
	})

	plyrSources.value.forEach((plyrSource) => {
		if (!plyrSource._lmsEndedAttached) {
			plyrSource.on('ended', onVideoEnded)
			plyrSource.on('statechange', (event) => {
				if (event.detail?.code === 0) onVideoEnded()
			})
			plyrSource._lmsEndedAttached = true
		}
	})
}

const updatePlyrVideoTime = (video: WatchedVideo): void => {
	plyrSources.value.forEach((plyrSource) => {
		let lastWatchedTime = 0
		let isSeeking = false

		plyrSource.on('ready', () => {
			if (plyrSource.source === video.source) {
				plyrSource.embed.seekTo(video.watch_time, true)
				plyrSource.play()
				plyrSource.pause()
			}
		})
	})
}

const updateVideoTime = (video: WatchedVideo): void => {
	const videos = document.querySelectorAll('video')
	if (videos.length > 0) {
		videos.forEach((vid) => {
			if (vid.src === video.source) {
				let watch_time = video.watch_time < vid.duration ? video.watch_time : 0
				if (vid.readyState >= 1) {
					vid.currentTime = watch_time
				} else {
					vid.addEventListener('loadedmetadata', () => {
						vid.currentTime = watch_time
					})
				}
			}
		})
	}
}

let videoFallbackArmed = false
let fallbackGeneration = 0
const fallbackToDwellTimer = (reason: string): void => {
	// The dwell fallback only matters for an enrolled student tracking progress.
	// Don't surface the "mark as viewed" toast in student view or to
	// non-enrolled viewers (admins/instructors reviewing the lesson).
	if (isStudentView.value || !lesson.data?.membership) return
	if (videoFallbackArmed) return
	videoFallbackArmed = true
	console.warn('[Lesson] video fallback engaged:', reason)
	toast.warning(
		__(
			'Video failed to load. This lesson will still be marked complete after you spend some time on it.'
		)
	)
	clearInterval(timerInterval)
	timer.value = 0
	startTimer()
}

const startTimer = () => {
	if (!lesson.data?.membership) return
	const dwell = resolveDwellSeconds(
		settingsStore.settings?.data?.lesson_dwell_time
	)
	if (dwell === null) return
	timerInterval = setInterval(() => {
		timer.value++
		if (timer.value >= dwell) {
			clearInterval(timerInterval)
			markProgress()
		}
	}, 1000)
}

onBeforeUnmount(() => {
	clearInterval(timerInterval)
	destroyEditors()
})

// destroy() runs each block tool's destroy(), which unmounts the inline
// assessment apps. Waits for isReady: destroy() throws on a starting editor.
const destroyEditor = (instance: EditorJS | null): void => {
	instance?.isReady.then(() => instance.destroy()).catch(() => {})
}

const destroyEditors = (): void => {
	destroyEditor(editor.value)
	destroyEditor(instructorEditor.value)
	editor.value = null
	instructorEditor.value = null
}

const checkIfDiscussionsAllowed = () => {
	hasQuiz.value = false
	if (lesson.data?.content) {
		try {
			JSON.parse(lesson.data.content)?.blocks?.forEach(
				(block: { type: string }) => {
					if (block.type === 'quiz') {
						hasQuiz.value = true
					}
				}
			)
		} catch {
			// legacy markdown lessons
		}
	}

	if (
		!hasQuiz.value &&
		!zenModeEnabled.value &&
		(lesson.data?.membership ||
			user.data?.is_moderator ||
			user.data?.is_instructor)
	) {
		allowDiscussions.value = true
	} else {
		allowDiscussions.value = false
	}
}

const isAdmin = computed(() => {
	let isInstructor = lesson.data?.instructors?.includes(user.data?.name)
	return user.data?.is_moderator || isInstructor
})

// Student view is a mode, not a destination: every hop that stays on a lesson
// has to carry the flag, or Prev / Next / the sidebar silently drops the
// moderator back into their own identity mid-course.
const studentViewQuery = computed(() =>
	isStudentView.value ? { studentView: 1 } : undefined
)

// Reads the real user, not the student-view shadow, so the way back to the
// editor survives ?studentView=1.
const canEditLesson = computed(() => {
	const isInstructor = lesson.data?.instructors?.includes(realUser.data?.name)
	return realUser.data?.is_moderator || isInstructor
})

const allowInstructorContent = () => {
	if (window.read_only_mode) return false
	return isAdmin.value
}

const enrollment = createResource({
	url: 'frappe.client.insert',
	makeParams() {
		return {
			doc: {
				doctype: 'LMS Enrollment',
				course: props.courseName,
				member: user.data?.name,
			},
		}
	},
})

const enrollStudent = () => {
	enrollment.submit(
		{},
		{
			onSuccess() {
				window.location.reload()
			},
			onError(err: FrappeResourceError) {
				toast.error(__(err.messages?.[0] || err.message))
				console.error(err)
			},
		}
	)
}

const toggleInlineMenu = async (): Promise<void> => {
	showInlineMenu.value = false
	await nextTick()
	if (isLessonSelection(window.getSelection())) {
		showInlineMenu.value = true
	}
}

const canGoZen = () => {
	if (
		user.data?.is_moderator ||
		user.data?.is_instructor ||
		user.data?.is_evaluator
	)
		return true
	if (lesson.data?.membership) return true
	return false
}

type VendorFullscreen = HTMLElement & {
	mozRequestFullScreen?: () => void
	webkitRequestFullscreen?: () => void
	msRequestFullscreen?: () => void
}

const goFullScreen = (): void => {
	const container = lessonContainer.value as VendorFullscreen | null
	if (!container) return
	if (container.requestFullscreen) {
		container.requestFullscreen()
	} else if (container.mozRequestFullScreen) {
		container.mozRequestFullScreen()
	} else if (container.webkitRequestFullscreen) {
		container.webkitRequestFullscreen()
	} else if (container.msRequestFullscreen) {
		container.msRequestFullscreen()
	}
}

const showDiscussionsInZenMode = () => {
	if (allowDiscussions.value) {
		allowDiscussions.value = false
	} else {
		allowDiscussions.value = true
		currentTab.value = 'Community'
		scrollDiscussionsIntoView()
	}
}

const scrollDiscussionsIntoView = () => {
	nextTick(() => {
		discussionsContainer.value?.scrollIntoView({
			behavior: 'smooth',
			block: 'center',
			inline: 'nearest',
		})
	})
}

const updateNotes = () => {
	if (!user.data) return
	notes.update({
		filters: {
			lesson: lesson.data?.name,
			member: user.data?.name,
		},
	})
	notes.reload()
}

const isStudentPreviewMode = computed(() => route.query?.studentView === '1')
const canManageSession = computed(() => {
    if (isStudentPreviewMode.value) return false
    return Boolean(isAdmin.value || user.data?.is_moderator || user.data?.is_instructor)
})

const uploadingSessionFile = ref(false)
const uploadSessionAsset = async (event: Event, onUploaded: (url: string) => void) => {
    const target = event.target as HTMLInputElement
    const file = target?.files?.[0]
    if (!file) return
    uploadingSessionFile.value = true
    try {
        const formData = new FormData()
        formData.append('file', file, file.name)
        formData.append('is_private', '0')
        const resp = await fetch('/api/method/upload_file', {
            method: 'POST',
            headers: {
                'X-Frappe-CSRF-Token': (window as any).csrf_token || '',
            },
            body: formData,
        })
        const data = await resp.json()
        const fileUrl = data?.message?.file_url
        if (fileUrl) {
            onUploaded(fileUrl)
            toast.success('Archivo subido correctamente')
        } else {
            toast.error('No se pudo obtener la URL del archivo')
        }
    } catch (e) {
        toast.error('Error al subir el archivo')
    } finally {
        uploadingSessionFile.value = false
        target.value = ''
    }
}
const showSessionConfig = ref(true)
const showTeamsSetup = ref(false)
const generatingMeetingLink = ref(false)
const savingTeamsCredentials = ref(false)
const conferencingProviders = reactive({
    zoom: [] as Array<{ name: string; account_name?: string }>,
    google_meet: [] as Array<{ name: string; account_name?: string; google_calendar?: string }>,
    teams: {
        configured: false,
        tenant_id: '',
        client_id: '',
        organizer_user_id: '',
    },
})
const meetingGenerator = reactive({
    provider: 'Zoom',
    account_name: '',
    duration_minutes: 90,
})
const teamsCredentials = reactive({
    tenant_id: '',
    client_id: '',
    client_secret: '',
    organizer_user_id: '',
})

const loadConferencingProviders = async () => {
    if (!canManageSession.value) return
    try {
        const res = await call('lms.lms.api.get_conferencing_providers')
        if (res) {
            conferencingProviders.zoom = res.zoom || []
            conferencingProviders.google_meet = res.google_meet || []
            if (res.teams) {
                conferencingProviders.teams = res.teams
                teamsCredentials.tenant_id = res.teams.tenant_id || ''
                teamsCredentials.client_id = res.teams.client_id || ''
                teamsCredentials.organizer_user_id = res.teams.organizer_user_id || ''
            }
        }
    } catch (e) {
        console.error(e)
    }
}

const saveTeamsSetup = async () => {
    if (!teamsCredentials.tenant_id || !teamsCredentials.client_id || !teamsCredentials.organizer_user_id) {
        toast.warning('Completa Tenant ID, Client ID y Organizer User ID')
        return
    }
    savingTeamsCredentials.value = true
    try {
        await call('lms.lms.api.save_teams_credentials', {
            tenant_id: teamsCredentials.tenant_id,
            client_id: teamsCredentials.client_id,
            client_secret: teamsCredentials.client_secret,
            organizer_user_id: teamsCredentials.organizer_user_id,
        })
        teamsCredentials.client_secret = ''
        showTeamsSetup.value = false
        await loadConferencingProviders()
        toast.success('Credenciales de Microsoft Teams guardadas')
    } catch (e: any) {
        toast.error(e?.messages?.[0] || 'No se pudieron guardar las credenciales de Teams')
    } finally {
        savingTeamsCredentials.value = false
    }
}

const generateSessionMeeting = async () => {
    if (!lesson.data?.name) return
    generatingMeetingLink.value = true
    try {
        const res = await call('lms.lms.api.generate_session_meeting_link', {
            lesson: lesson.data.name,
            provider: meetingGenerator.provider,
            account_name: meetingGenerator.account_name,
            session_datetime: sessionForm.session_datetime
                ? sessionForm.session_datetime.replace('T', ' ')
                : '',
            duration_minutes: meetingGenerator.duration_minutes || 90,
        })
        if (res?.join_url) {
            sessionForm.live_class_link = res.join_url
            if (res.session_datetime) {
                sessionForm.session_datetime = res.session_datetime.replace(' ', 'T')
            }
            toast.success(`Enlace de ${meetingGenerator.provider} generado y guardado en la sesión`)
        }
    } catch (e: any) {
        const msg = e?.messages?.[0] || e?.message || `No se pudo generar el enlace de ${meetingGenerator.provider}`
        toast.error(msg)
    } finally {
        generatingMeetingLink.value = false
    }
}
const savingSessionResources = ref(false)
const sessionForm = reactive({
    session_datetime: '',
    live_class_link: '',
    recorded_class_link: '',
    materials: [
        {
            type: 'Presentación (PPT/Slides)',
            title: '',
            url: '',
        },
    ] as Array<{ type: string; title: string; url: string }>,
    assignment: {
        title: '',
        due_date: '',
        link: '',
        instructions: '',
    },
})

const hasPublishedSessionResources = computed(() => {
    const hasMats = sessionForm.materials.some((m) => (m.title || '').trim() || (m.url || '').trim())
    return Boolean(
        sessionForm.session_datetime ||
            sessionForm.live_class_link ||
            sessionForm.recorded_class_link ||
            hasMats ||
            sessionForm.assignment.title ||
            sessionForm.assignment.instructions
    )
})

const addSessionMaterial = () => {
    sessionForm.materials.push({
        type: 'Presentación (PPT/Slides)',
        title: '',
        url: '',
    })
}

const loadSessionResources = async () => {
    if (!lesson.data?.name) return
    try {
        const res = await call('lms.lms.api.get_session_resources', {
            lesson: lesson.data.name,
        })
        if (res) {
            sessionForm.session_datetime = res.session_datetime ? res.session_datetime.replace(' ', 'T') : ''
            sessionForm.live_class_link = res.live_class_link || ''
            sessionForm.recorded_class_link = res.recorded_class_link || ''
            sessionForm.materials =
                Array.isArray(res.materials) && res.materials.length
                    ? res.materials
                    : [{ type: 'Presentación (PPT/Slides)', title: '', url: '' }]
            sessionForm.assignment = {
                title: res.assignment?.title || '',
                due_date: res.assignment?.due_date ? res.assignment.due_date.replace(' ', 'T') : '',
                link: res.assignment?.link || '',
                instructions: res.assignment?.instructions || '',
            }
        }
    } catch (e) {
        console.error(e)
    }
}

const submitSessionResources = async () => {
    if (!lesson.data?.name) return
    savingSessionResources.value = true
    try {
        const cleanMaterials = sessionForm.materials.filter(
            (m) => (m.title || '').trim() || (m.url || '').trim()
        )
        await call('lms.lms.api.save_session_resources', {
            lesson: lesson.data.name,
            session_datetime: sessionForm.session_datetime
                ? sessionForm.session_datetime.replace('T', ' ')
                : '',
            live_class_link: sessionForm.live_class_link,
            recorded_class_link: sessionForm.recorded_class_link,
            materials_json: JSON.stringify(cleanMaterials),
            assignment_title: sessionForm.assignment.title,
            assignment_due_date: sessionForm.assignment.due_date
                ? sessionForm.assignment.due_date.replace('T', ' ')
                : '',
            assignment_link: sessionForm.assignment.link,
            assignment_instructions: sessionForm.assignment.instructions,
        })
        toast.success('Programación y recursos de la sesión guardados')
    } catch (e) {
        toast.error('No se pudo guardar la programación de la sesión')
    } finally {
        savingSessionResources.value = false
    }
}

const courseAnnouncements = ref<any[]>([])
const newAnnouncementTitle = ref('')
const newAnnouncementContent = ref('')
const publishingAnnouncement = ref(false)

const loadCourseAnnouncements = async () => {
    const activeCourse = lesson.data?.course || props.courseName
	if (!activeCourse) return
    try {
        const res = await call('lms.lms.api.get_course_announcements', {
            course: lesson.data?.course || props.courseName,
        })
        courseAnnouncements.value = Array.isArray(res) ? res : []
    } catch (e) {
        console.error(e)
    }
}

const submitCourseAnnouncement = async () => {
    if (!newAnnouncementTitle.value.trim() || !newAnnouncementContent.value.trim()) {
        toast.warning('Completa el título y el mensaje del aviso')
        return
    }
    publishingAnnouncement.value = true
    try {
        await call('lms.lms.api.create_course_announcement', {
            course: lesson.data?.course || props.courseName,
            title: newAnnouncementTitle.value,
            content: newAnnouncementContent.value,
        })
        newAnnouncementTitle.value = ''
        newAnnouncementContent.value = ''
        await loadCourseAnnouncements()
        toast.success('Aviso publicado para los estudiantes')
    } catch (e) {
        toast.error('No se pudo publicar el aviso')
    } finally {
        publishingAnnouncement.value = false
    }
}

const removeCourseAnnouncement = async (name: string) => {
    try {
        await call('lms.lms.api.delete_course_announcement', { name })
        await loadCourseAnnouncements()
        toast.success('Aviso eliminado')
    } catch (e) {
        toast.error('No se pudo eliminar el aviso')
    }
}

const openFaqIdx = ref<number | null>(0)
const courseFaqs = [
    {
        q: '¿Cómo se registra mi avance y se habilita mi certificado?',
        a: 'Tu progreso se registra automáticamente al completar cada lección y aprobar las evaluaciones del curso. Al completar el 100 % del curso podrás descargar tu certificado desde tu perfil.',
    },
    {
        q: '¿Dónde encuentro los enlaces de clases en vivo, grabaciones y materiales?',
        a: 'En la sección «Sala Virtual, Materiales y Actividades de la Sesión» ubicada justo debajo del contenido de cada lección encontrarás los enlaces sincrónicos, grabaciones, diapositivas, bibliografía y tareas.',
    },
    {
        q: '¿Cómo realizo consultas académicas al docente o debato con el grupo?',
        a: 'Puedes publicar tus preguntas o comentarios en la pestaña «Foro» de cada lección para recibir respuesta del equipo docente y de tus compañeros.',
    },
    {
        q: '¿Qué hago si tengo dudas sobre mi inscripción o pago por Yape?',
        a: 'Los pagos mediante Yape se validan con el código de operación o por el equipo administrativo de CCOMUNES. Si necesitas soporte adicional, comunícate a través del Foro o los canales oficiales del curso.',
    },
]

watch(
    () => lesson.data?.name,
    (newName) => {
        if (newName) {
            loadSessionResources()
            loadCourseAnnouncements()
        }
    },
    { immediate: true }
)
watch(
    [allowDiscussions, canManageSession, () => lesson.data?.name],
    () => {
        if (canManageSession.value) loadConferencingProviders()
        const desiredTabs = canManageSession.value
            ? [
                    { label: __('Avisos'), value: 'Announcements' },
                    { label: __('FAQ'), value: 'FAQ' },
                    { label: __('Foro'), value: 'Forum' },
              ]
            : [
                    { label: __('Notas'), value: 'Notes' },
                    { label: __('Avisos'), value: 'Announcements' },
                    { label: __('FAQ'), value: 'FAQ' },
                    { label: __('Foro'), value: 'Forum' },
              ]
        tabs.value = desiredTabs
        if (!currentTab.value || !desiredTabs.some((t) => t.value === currentTab.value)) {
            currentTab.value = desiredTabs[0].value
        }
    },
    { immediate: true }
)

const redirectToLogin = () => {
	window.location.href = `/login?redirect-to=${getLmsRoute(
		`courses/${props.courseName}`
	)}`
}

usePageMeta(() => {
	return {
		title: lesson?.data?.title,
		icon: brand.favicon,
	}
})
</script>
<style>
.lesson-experience {
	min-height: 100vh;
	background: var(--surface-gray-1);
}

.lesson-experience__layout {
	margin: 1rem 1.25rem 2rem;
	overflow: hidden;
	border: 1px solid var(--outline-gray-2);
	border-radius: 1.25rem;
	background: var(--surface-base);
	box-shadow: 0 8px 28px color-mix(in srgb, var(--ink-base) 6%, transparent);
}

.lesson-experience__layout > aside {
	border-inline-start: 1px solid var(--surface-green-2);
	background: var(--surface-base);
}

.lesson-experience .ProseMirror {
	color: var(--ink-gray-8);
	font-size: 1rem;
	line-height: 1.8;
}

.lesson-experience .ProseMirror h1,
.lesson-experience .ProseMirror h2,
.lesson-experience .ProseMirror h3 {
	color: var(--ink-base);
	font-weight: 700;
	line-height: 1.3;
}

@media (max-width: 767px) {
	.lesson-experience__layout {
		margin: 0.75rem;
		border-radius: 1rem;
	}
}

.avatar-group {
	display: inline-flex;
	align-items: center;
}

.avatar-group .avatar {
	transition: margin 0.1s ease-in-out;
}

.codex-editor__redactor {
	padding-bottom: 0px !important;
}

.codeBoxSelectItem:hover {
	opacity: 0.7;
}

.codeBoxSelectedItem {
	background-color: lightblue !important;
}
</style>




