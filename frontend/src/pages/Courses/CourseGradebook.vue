<template>
	<div class="gradebook-page space-y-5">

                <!-- PANEL DE VALIDACIÓN DOCENTE VIGESIMAL (0 - 20) Y EMISIÓN DE CERTIFICADOS / CONSTANCIAS -->
                <div class="rounded-2xl border border-[#CBD5E1] bg-white p-5 shadow-sm space-y-4">
                    <div class="flex flex-wrap items-center justify-between gap-3 border-b border-[#E2E8F0] pb-3">
                        <div>
                            <h3 class="text-base font-extrabold text-[#0F2744]">
                                Acta de Calificación Final (Escala Vigesimal 0 – 20) y Validación de Credenciales
                            </h3>
                            <p class="text-xs text-ink-gray-6 mt-0.5">
                                Nota ≥ 18: <strong>Destacado</strong> | Nota ≥ 12.5 (13): <strong>Aprobado</strong> | ≥ 4 sesiones aprobadas: <strong>Certificado</strong> | ≤ 3 sesiones aprobadas: <strong>Constancia de Aprobación</strong> | ≥ 50% asistencia/tareas: <strong>Constancia de Participación</strong>.
                            </p>
                        </div>
                        <Button appearance="secondary" size="sm" @click="loadCcomunesRoster()">
                            Recargar Acta
                        </Button>
                    </div>

                    <div v-if="ccomunesRoster.length" class="overflow-x-auto">
                        <table class="min-w-full divide-y divide-[#E2E8F0] text-sm">
                            <thead class="bg-[#F8FAFC] text-left text-xs font-bold uppercase text-[#475569]">
                                <tr>
                                    <th class="px-3 py-2.5">Estudiante</th>
                                    <th class="px-3 py-2.5">Participación (Sesiones)</th>
                                    <th class="px-3 py-2.5">Nota Final (0–20)</th>
                                    <th class="px-3 py-2.5">Estado / Mención</th>
                                    <th class="px-3 py-2.5">Credencial Correspondiente</th>
                                    <th class="px-3 py-2.5 text-right">Acción Docente</th>
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-[#E2E8F0]">
                                <tr v-for="st in ccomunesRoster" :key="st.name" class="hover:bg-[#F8FBFF]">
                                    <td class="px-3 py-2.5 font-semibold text-[#0F2744]">
                                        {{ st.member_name || st.member }}
                                        <div class="text-xs font-normal text-ink-gray-5">{{ st.member }}</div>
                                    </td>
                                    <td class="px-3 py-2.5">
                                        <div class="flex items-center gap-1.5">
                                            <input
                                                v-model.number="st.attended_sessions_count"
                                                type="number"
                                                min="0"
                                                :max="st.total_sessions_count || 20"
                                                class="w-16 rounded-lg border border-[#CBD5E1] px-2 py-1 text-xs font-semibold"
                                            />
                                            <span class="text-xs text-ink-gray-6">/ {{ st.total_sessions_count }} ({{ st.participation_percentage }}%)</span>
                                        </div>
                                    </td>
                                    <td class="px-3 py-2.5">
                                        <input
                                            v-model.number="st.final_grade_vigesimal"
                                            type="number"
                                            step="0.5"
                                            min="0"
                                            max="20"
                                            class="w-20 rounded-lg border border-[#0878D1] bg-[#F8FBFF] px-2.5 py-1 text-sm font-bold text-[#0F2744]"
                                        />
                                    </td>
                                    <td class="px-3 py-2.5">
                                        <span
                                            class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-bold"
                                            :class="
                                                Number(st.final_grade_vigesimal) >= 18
                                                    ? 'bg-amber-100 text-amber-800 border border-amber-300'
                                                    : Number(st.final_grade_vigesimal) >= 12.5
                                                      ? 'bg-emerald-100 text-emerald-800 border border-emerald-300'
                                                      : 'bg-rose-50 text-rose-700 border border-rose-200'
                                            "
                                        >
                                            {{
                                                Number(st.final_grade_vigesimal) >= 18
                                                    ? '★ Destacado (' + Number(st.final_grade_vigesimal).toFixed(1) + ')'
                                                    : Number(st.final_grade_vigesimal) >= 12.5
                                                      ? 'Aprobado (' + Number(st.final_grade_vigesimal).toFixed(1) + ')'
                                                      : st.teacher_validated
                                                        ? 'Desaprobado (' + Number(st.final_grade_vigesimal || 0).toFixed(1) + ')'
                                                        : 'Pendiente validar'
                                            }}
                                        </span>
                                    </td>
                                    <td class="px-3 py-2.5 text-xs">
                                        <div class="font-bold text-[#0B5CAD]">{{ st.issued_document_type || 'Por evaluar' }}</div>
                                        <a
                                            v-if="st.certificate"
                                            :href="'/api/method/lms.lms.api.render_ccomunes_credential?certificate=' + encodeURIComponent(st.certificate)"
                                            target="_blank"
                                            class="inline-flex items-center gap-1 text-[11px] font-semibold text-[#116728] underline mt-0.5"
                                        >
                                            Ver / Descargar ({{ st.verification_code || st.certificate }})
                                        </a>
                                    </td>
                                    <td class="px-3 py-2.5 text-right">
                                        <button
                                            type="button"
                                            class="rounded-lg bg-[#116728] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0d5220]"
                                            @click="validateStudentRow(st)"
                                        >
                                            Validar y Emitir
                                        </button>
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>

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
			<div class="gb-overview">
                                <div class="gb-metrics">
                                        <div class="gb-metric">
                                                <span class="gb-metric-icon">♙</span>
                                                <div>
                                                        <div class="gb-metric-label">{{ __('Estudiantes') }}</div>
                                                        <div class="gb-metric-value">{{ gradebook.data.students.length }}</div>
                                                </div>
                                        </div>

                                        <div class="gb-metric">
                                                <span class="gb-metric-icon">▤</span>
                                                <div>
                                                        <div class="gb-metric-label">{{ __('Cuestionarios') }}</div>
                                                        <div class="gb-metric-value">{{ assessmentCount('LMS Quiz') }}</div>
                                                </div>
                                        </div>

                                        <div class="gb-metric">
                                                <span class="gb-metric-icon">▣</span>
                                                <div>
                                                        <div class="gb-metric-label">{{ __('Tareas') }}</div>
                                                        <div class="gb-metric-value">{{ assessmentCount('LMS Assignment') }}</div>
                                                </div>
                                        </div>
                                </div>

                                <section class="gb-settings">
                                        <div class="gb-settings-heading">
                                                {{ __('Evaluación del curso') }}
                                        </div>

                                        <div class="gb-settings-content">
                                                <span class="gb-settings-title">
                                                        {{ __('Ponderación') }}
                                                </span>

                                                <div class="gb-settings-badges">
                                                        <span class="gb-settings-badge">{{ __('Cuestionarios: 50%') }}</span>
                                                        <span class="gb-settings-badge">{{ __('Tareas: 50%') }}</span>
                                                        <span class="gb-settings-badge">{{ __('Escala: 0 a 20') }}</span>
                                                </div>
                                        </div>

                                        <div class="gb-settings-note">
                                                {{ __('Las actividades sin calificación no se consideran en los promedios. Una nota de cero sí se considera una calificación válida.') }}
                                        </div>
                                </section>
                        </div>

                        <div
				v-if="!gradebook.data.assessments?.some(a => a.type === 'LMS Quiz' || a.type === 'LMS Assignment')"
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
														rowspan="2"
														class="sticky left-0 z-20 w-64 min-w-[16rem] max-w-[16rem] border-b bg-surface-gray-1 px-4 py-3 text-left font-semibold text-ink-gray-8"
													>
														{{ __('Estudiante') }}
													</th>

													<th
														v-if="gradebook.data.assessments.some(a => a.type === 'LMS Quiz')"
														:colspan="gradebook.data.assessments.filter(a => a.type === 'LMS Quiz').length"
														class="border-b border-r px-3 py-3 text-center font-semibold text-ink-gray-8"
													>
														{{ __('Cuestionarios') }}
													</th>

													<th
														v-if="gradebook.data.assessments.some(a => a.type === 'LMS Assignment')"
														:colspan="gradebook.data.assessments.filter(a => a.type === 'LMS Assignment').length"
														class="border-b border-r px-3 py-3 text-center font-semibold text-ink-gray-8"
													>
														{{ __('Tareas') }}
													</th>

													<th
														colspan="2"
														class="border-b border-r px-3 py-3 text-center font-semibold text-ink-gray-8 gb-average-group"
													>
														{{ __('Promedios') }}
													</th>

													<th
														rowspan="2"
														class="w-36 min-w-[9rem] max-w-[9rem] border-b bg-surface-gray-1 px-3 py-3 text-center font-semibold text-ink-gray-8 gb-total-head"
													>
														{{ __('Total') }}
													</th>
                                                                                                    <th
                                                                                                            rowspan="2"
                                                                                                            class="w-36 min-w-[9rem] border-b bg-surface-gray-1 px-3 py-3 text-center font-semibold text-ink-gray-8"
                                                                                                    >
                                                                                                            {{ __('Estado') }}
                                                                                                    </th>
												</tr>

												<tr class="bg-surface-gray-1">
													<th
														v-for="assessment in [
															...gradebook.data.assessments.filter(a => a.type === 'LMS Quiz'),
															...gradebook.data.assessments.filter(a => a.type === 'LMS Assignment')
														]"
														:key="assessment.id"
														class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center font-semibold text-ink-gray-8 break-words gb-individual-head"
													>
														<div>{{ assessment.title }}</div>
														<div class="mt-1 text-xs font-normal text-ink-gray-6">
															{{ assessmentTypeLabel(assessment.type) }}
														</div>
													</th>

													<th class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center font-semibold text-ink-gray-8 gb-average-head">
														{{ __('Cuestionarios 50%') }}
													</th>

													<th class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center font-semibold text-ink-gray-8 gb-average-head">
														{{ __('Tareas 50%') }}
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
									v-for="assessment in [
													...gradebook.data.assessments.filter(a => a.type === 'LMS Quiz'),
													...gradebook.data.assessments.filter(a => a.type === 'LMS Assignment')
											]"
									:key="assessment.id"
									class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center whitespace-nowrap gb-individual-cell"
								>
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
                        <span class="gb-grade-number">{{ formatGrade(getGrade(student, assessment.id)?.grade) }}</span><span class="gb-grade-scale">/20</span>
                </span>

                <span
                        v-else
                        class="gb-grade-pending"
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
                        <span class="gb-grade-number">{{ formatGrade(getGrade(student, assessment.id)?.grade) }}</span><span class="gb-grade-scale">/20</span>
                </div>

                <div v-else class="gb-grade-pending">
                        {{ gradeStatusLabel(getGrade(student, assessment.id)) }}
                </div>
        </template>
								</td>

								<td class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center whitespace-nowrap gb-average-cell">
									<span
										v-if="student.quiz_average !== null &&
											student.quiz_average !== undefined"
										class="font-medium text-ink-gray-9"
									>
										<span class="gb-grade-number">{{ formatGrade(student.quiz_average) }}</span><span class="gb-grade-scale">/20</span>
									</span>
									<span v-else class="gb-grade-pending">
										{{ __('Pendiente') }}
									</span>
								</td>

								<td class="w-36 min-w-[9rem] max-w-[9rem] border-b px-3 py-3 text-center whitespace-nowrap gb-average-cell">
									<span
										v-if="student.assignment_average !== null &&
											student.assignment_average !== undefined"
										class="font-medium text-ink-gray-9"
									>
										<span class="gb-grade-number">{{ formatGrade(student.assignment_average) }}</span><span class="gb-grade-scale">/20</span>
									</span>
									<span v-else class="gb-grade-pending">
										{{ __('Pendiente') }}
									</span>
								</td>

								<td
									class="w-36 min-w-[9rem] max-w-[9rem] border-b bg-surface-base px-3 py-3 text-center whitespace-nowrap gb-total-cell"
								>
									<span
										v-if="student.average !== null &&
											student.average !== undefined"
										class="font-bold text-ink-gray-9"
									>
										<span class="gb-grade-number">{{ formatGrade(student.average) }}</span><span class="gb-grade-scale">/20</span>
									</span>
									<span
										v-else
										class="text-xs font-medium text-ink-gray-6"
									>
										{{ __('Pendiente') }}
									</span>
								</td>
                                                            <td class="w-36 min-w-[9rem] border-b bg-surface-base px-3 py-3 text-center whitespace-nowrap">
                                                                    <span
                                                                            v-if="student.status === 'Aprobado'"
                                                                            class="font-semibold text-ink-green-7"
                                                                    >
                                                                            {{ __('Aprobado') }}
                                                                    </span>
                                                                    <span
                                                                            v-else-if="student.status === 'Desaprobado'"
                                                                            class="font-semibold text-ink-red-7"
                                                                    >
                                                                            {{ __('Desaprobado') }}
                                                                    </span>
                                                                    <span v-else class="text-xs font-medium text-ink-gray-6">
                                                                            {{ __('Pendiente') }}
                                                                    </span>
                                                            </td>
							</tr>
						</tbody>
					</table>
				</div>
			</div>
		</template>

    <!-- Bandeja Docente de Solicitudes de Revisión de Evaluaciones -->
    <div class="mt-6 rounded-xl border border-amber-200 bg-white p-5 shadow-sm">
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-3.5">
        <div>
          <div class="flex items-center gap-2">
            <h3 class="text-base font-semibold text-gray-900">Solicitudes de Revisión de Evaluaciones</h3>
            <span
              v-if="pendingReviewsCount > 0"
              class="inline-flex items-center rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800"
            >
              {{ pendingReviewsCount }} pendiente(s)
            </span>
          </div>
          <p class="text-xs text-gray-500 mt-0.5">
            Revisa las evidencias enviadas por los estudiantes (archivos o enlaces), corrige o ratifica la nota y adjunta tu sustento escrito.
          </p>
        </div>
        <button
          type="button"
          @click="loadGradeReviews"
          class="rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
        >
          Actualizar solicitudes
        </button>
      </div>

      <div v-if="reviewsLoading" class="py-6 text-center text-xs text-gray-500">
        Cargando solicitudes de revisión...
      </div>

      <div v-else-if="gradeReviews.length === 0" class="py-6 text-center text-xs text-gray-500">
        No hay solicitudes de revisión de evaluaciones registradas en este curso.
      </div>

      <div v-else class="mt-4 space-y-4">
        <div
          v-for="req in gradeReviews"
          :key="req.name"
          class="rounded-lg border p-4"
          :class="req.status === 'Pendiente' ? 'border-amber-300 bg-amber-50/40' : 'border-gray-200 bg-gray-50/50'"
        >
          <div class="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div class="flex flex-wrap items-center gap-2">
                <span class="text-sm font-semibold text-gray-900">{{ req.student_name || req.student }}</span>
                <span class="rounded bg-gray-200 px-2 py-0.5 text-xs font-medium text-gray-700">
                  {{ req.evaluation_type }} · {{ req.evaluation_reference }}
                </span>
                <span
                  class="rounded-full px-2.5 py-0.5 text-xs font-semibold"
                  :class="{
                    'bg-amber-100 text-amber-800': req.status === 'Pendiente',
                    'bg-emerald-100 text-emerald-800': req.status === 'Corregida',
                    'bg-blue-100 text-blue-800': req.status === 'Ratificada',
                  }"
                >
                  {{ req.status }}
                </span>
              </div>
              <p class="mt-1 text-xs text-gray-600">
                Nota registrada: <strong>{{ req.current_grade }}</strong>
                <span v-if="req.status !== 'Pendiente'"> · Nota final tras revisión: <strong>{{ req.updated_grade }}</strong></span>
              </p>
            </div>

            <button
              type="button"
              @click="openReviewModal(req)"
              class="rounded-lg bg-gray-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-gray-800"
            >
              {{ req.status === 'Pendiente' ? 'Revisar y responder' : 'Editar respuesta' }}
            </button>
          </div>

          <div class="mt-3 rounded-md bg-white p-3 border border-gray-200 text-xs text-gray-800">
            <p class="font-semibold text-gray-600 mb-1">Sustento del estudiante:</p>
            <p class="whitespace-pre-line">{{ req.requested_reason }}</p>

            <div v-if="(req.student_files && req.student_files.length) || req.student_evidence_links" class="mt-2.5 pt-2 border-t border-gray-100 flex flex-wrap gap-2">
              <a
                v-for="(f, idx) in req.student_files"
                :key="idx"
                :href="f.file_url"
                target="_blank"
                class="inline-flex items-center gap-1 rounded border border-gray-300 bg-gray-50 px-2.5 py-1 text-xs font-medium text-gray-800 hover:bg-gray-100"
              >
                📎 {{ f.file_name || 'Archivo adjunto' }}
              </a>
              <a
                v-if="req.student_evidence_links"
                :href="req.student_evidence_links"
                target="_blank"
                class="inline-flex items-center gap-1 rounded border border-blue-200 bg-blue-50 px-2.5 py-1 text-xs font-medium text-blue-700 hover:bg-blue-100"
              >
                🔗 Enlace de evidencia
              </a>
            </div>
          </div>

          <div v-if="req.teacher_response" class="mt-2.5 rounded-md bg-emerald-50/70 p-3 border border-emerald-200 text-xs text-gray-800">
            <p class="font-semibold text-emerald-900 mb-1">Respuesta del docente ({{ req.status }}):</p>
            <p class="whitespace-pre-line">{{ req.teacher_response }}</p>
            <div v-if="(req.teacher_files && req.teacher_files.length) || req.teacher_evidence_links" class="mt-2 flex flex-wrap gap-2">
              <a
                v-for="(tf, idx) in req.teacher_files"
                :key="idx"
                :href="tf.file_url"
                target="_blank"
                class="inline-flex items-center gap-1 rounded border border-emerald-300 bg-white px-2.5 py-1 text-xs font-medium text-emerald-900 hover:bg-emerald-50"
              >
                📎 {{ tf.file_name || 'Archivo docente' }}
              </a>
              <a
                v-if="req.teacher_evidence_links"
                :href="req.teacher_evidence_links"
                target="_blank"
                class="inline-flex items-center gap-1 rounded border border-blue-200 bg-white px-2.5 py-1 text-xs font-medium text-blue-700"
              >
                🔗 Enlace adjunto del docente
              </a>
            </div>
          </div>
        </div>
      </div>

      <!-- Modal de Resolución Docente -->
      <div v-if="activeReview" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
        <div class="w-full max-w-xl rounded-xl bg-white p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
          <div class="flex items-center justify-between border-b border-gray-100 pb-3">
            <h4 class="text-base font-semibold text-gray-900">
              Resolver solicitud · {{ activeReview.student_name || activeReview.student }}
            </h4>
            <button type="button" @click="activeReview = null" class="text-gray-400 hover:text-gray-600 text-sm">✕</button>
          </div>

          <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label class="block text-xs font-medium text-gray-700 mb-1">Resolución docente</label>
              <select
                v-model="reviewForm.decision"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
              >
                <option value="Corregida">Corregir calificación</option>
                <option value="Ratificada">Ratificar misma nota</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-700 mb-1">
                {{ reviewForm.decision === 'Corregida' ? 'Nueva nota (0 - 20)' : 'Nota ratificada' }}
              </label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="20"
                v-model.number="reviewForm.updated_grade"
                :disabled="reviewForm.decision === 'Ratificada'"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800 disabled:bg-gray-100"
              />
            </div>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-700 mb-1">Respuesta escrita y retroalimentación *</label>
            <textarea
              rows="4"
              v-model="reviewForm.teacher_response"
              placeholder="Explica detalladamente los criterios aplicados para corregir o mantener la calificación..."
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
            ></textarea>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-700 mb-1">Enlace en línea de sustento / rúbrica (opcional)</label>
            <input
              type="url"
              v-model="reviewForm.teacher_links"
              placeholder="https://..."
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
            />
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-700 mb-1">
              Adjuntar archivos de respaldo (Imagen, Video, PDF, Word, TXT, etc.)
            </label>
            <input
              type="file"
              multiple
              accept="image/*,video/*,.pdf,.doc,.docx,.txt,.xlsx,.pptx"
              @change="handleTeacherFileUpload"
              class="block w-full text-xs text-gray-600 file:mr-3 file:rounded-lg file:border-0 file:bg-gray-900 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white hover:file:bg-gray-800"
            />
            <p v-if="uploadingTeacherFiles" class="mt-1 text-xs text-amber-700">Subiendo archivo(s)...</p>
            <div v-if="reviewForm.teacher_files.length" class="mt-2 flex flex-wrap gap-2">
              <span
                v-for="(f, i) in reviewForm.teacher_files"
                :key="i"
                class="inline-flex items-center gap-1.5 rounded bg-gray-100 px-2.5 py-1 text-xs text-gray-800"
              >
                📎 {{ f.file_name }}
                <button type="button" @click="reviewForm.teacher_files.splice(i, 1)" class="text-red-600 font-bold">×</button>
              </span>
            </div>
          </div>

          <div class="flex justify-end gap-2 border-t border-gray-100 pt-3">
            <button
              type="button"
              @click="activeReview = null"
              class="rounded-lg border border-gray-300 px-4 py-2 text-xs font-medium text-gray-700 hover:bg-gray-50"
            >
              Cancelar
            </button>
            <button
              type="button"
              @click="submitTeacherResolution"
              :disabled="resolvingReview"
              class="rounded-lg bg-emerald-700 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-800 disabled:opacity-50"
            >
              {{ resolvingReview ? 'Guardando...' : 'Guardar y notificar al estudiante' }}
            </button>
          </div>
        </div>
      </div>
    </div>

	</div>
</template>

<script setup lang="ts">
import { watch } from 'vue'

import { ref as vueRef, onMounted as vueOnMounted, ref, computed, onMounted } from 'vue'
import { call as frappeCall, toast as frappeToast } from 'frappe-ui'

const ccomunesRoster = vueRef([])
async function loadCcomunesRoster() {
    const courseName = props?.course?.name || props?.courseName || window.location.pathname.split('/')[3]
    if (!courseName) return
    try {
        const res = await frappeCall('lms.lms.api.get_course_academic_roster', { course: courseName })
        ccomunesRoster.value = res || []
    } catch (e) {}
}
async function validateStudentRow(st) {
    const courseName = props?.course?.name || props?.courseName || window.location.pathname.split('/')[3]
    try {
        const res = await frappeCall('lms.lms.api.validate_grade_and_issue_credential', {
            course: courseName,
            member: st.member,
            final_grade: st.final_grade_vigesimal || 0,
            attended_sessions: st.attended_sessions_count,
        })
        Object.assign(st, res)
        frappeToast.success(`Nota validada (${res.academic_status}) - Credencial: ${res.issued_document_type}`)
        await loadCcomunesRoster()
    } catch (e) {
        frappeToast.error(e?.message || 'Error al validar la nota')
    }
}
vueOnMounted(() => {
    loadCcomunesRoster()
})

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
	status: 'Aprobado' | 'Desaprobado' | null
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

const gradeReviews = ref([])
const reviewsLoading = ref(false)
const activeReview = ref(null)
const resolvingReview = ref(false)
const uploadingTeacherFiles = ref(false)
const reviewForm = ref({
  decision: 'Corregida',
  updated_grade: 0,
  teacher_response: '',
  teacher_links: '',
  teacher_files: [],
})

const pendingReviewsCount = computed(() =>
  (gradeReviews.value || []).filter((r) => r.status === 'Pendiente').length
)

async function loadGradeReviews() {
  reviewsLoading.value = true
  try {
    const cid = courseName.value || props.course?.data?.name || window.location.pathname.split('/courses/')[1]?.split('/')[0]?.split('#')[0] || ''
    const resp = await fetch('/api/method/lms.lms.grade_review.get_grade_review_requests', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Frappe-CSRF-Token': window.csrf_token || '',
      },
      body: JSON.stringify({
        course: cid || null,
      }),
    })
    const j = await resp.json()
    gradeReviews.value = j?.message || []
  } catch (e) {
    gradeReviews.value = []
  } finally {
    reviewsLoading.value = false
  }
}

function openReviewModal(req) {
  activeReview.value = req
  reviewForm.value = {
    decision: req.status === 'Ratificada' ? 'Ratificada' : 'Corregida',
    updated_grade: Number(req.updated_grade ?? req.current_grade ?? 0),
    teacher_response: req.teacher_response || '',
    teacher_links: req.teacher_evidence_links || '',
    teacher_files: Array.isArray(req.teacher_files) ? [...req.teacher_files] : [],
  }
}

async function handleTeacherFileUpload(e) {
  const files = Array.from(e.target.files || [])
  if (!files.length) return
  uploadingTeacherFiles.value = true
  try {
    for (const f of files) {
      const fd = new FormData()
      fd.append('file', f, f.name)
      fd.append('is_private', '0')
      const r = await fetch('/api/method/upload_file', {
        method: 'POST',
        headers: { 'X-Frappe-CSRF-Token': window.csrf_token || '' },
        body: fd,
      })
      const j = await r.json()
      const url = j?.message?.file_url
      if (url) {
        reviewForm.value.teacher_files.push({ name: f.name, url })
      }
    }
  } finally {
    uploadingTeacherFiles.value = false
    e.target.value = ''
  }
}

async function submitTeacherResolution() {
  if (!activeReview.value) return
  if (!reviewForm.value.teacher_response.trim()) {
    alert('Por favor ingresa una respuesta o sustento escrito para el estudiante.')
    return
  }
  submittingReview.value = true
  try {
    const resp = await fetch('/api/method/lms.lms.grade_review.resolve_grade_review_request', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Frappe-CSRF-Token': window.csrf_token || '',
      },
      body: JSON.stringify({
        request_name: activeReview.value.name,
        decision: reviewForm.value.decision,
        updated_grade: reviewForm.value.updated_grade,
        teacher_response: reviewForm.value.teacher_response,
        teacher_files: JSON.stringify(reviewForm.value.teacher_files),
        teacher_links: reviewForm.value.teacher_links,
      }),
    })
    const data = await resp.json()
    if (!resp.ok || data?.exc) {
      alert('No se pudo guardar la resolución: ' + (data?._server_messages || data?.exception || resp.statusText))
      return
    }
    activeReview.value = null
    await loadGradeReviews()
    if (gradebook && typeof gradebook.reload === 'function') {
      gradebook.reload()
    }
  } catch (err) {
    alert('Error al guardar resolución: ' + (err?.message || err))
  } finally {
    submittingReview.value = false
  }
}

watch(courseName, (val) => {
  if (val) loadGradeReviews()
}, { immediate: true })

onMounted(() => { loadGradeReviews() })
</script>


<style scoped>
/* =========================================
   COURSE GRADEBOOK - DISEÑO COMPACTO
   Referencia académica azul y blanco
   Solo presentación visual
========================================= */

.gradebook-page {
    --gb-primary: #176B9A;
    --gb-dark: #104D70;
    --gb-soft: #EAF3FC;
    --gb-soft-2: #F2F7FC;
    --gb-border: #DCE6F1;
    --gb-text: #33485C;
    --gb-muted: #7B8998;

    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
    color: var(--gb-text);
}

/* Eliminar los espacios verticales heredados de Tailwind */
.gradebook-page > * + * {
    margin-top: 0 !important;
}

/* =========================================
   ENCABEZADO
========================================= */

.gradebook-page > .flex:first-child {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 10px;
    padding: 0 0 10px;
    border-bottom: 1px solid var(--gb-border);
}

.gradebook-page h2 {
    margin: 0;
    color: var(--gb-dark);
    font-size: 21px;
    font-weight: 750;
    letter-spacing: -0.5px;
    line-height: 1.25;
}

.gradebook-page > .flex:first-child p {
    margin-top: 3px;
    color: var(--gb-muted);
    font-size: 13px;
    line-height: 1.4;
}

.gradebook-page > .flex:first-child :deep(button) {
    min-height: 36px;
    padding: 0 16px;
    border: 1px solid var(--gb-primary);
    border-radius: 8px;
    background: var(--gb-primary) !important;
    color: #FFFFFF !important;
    font-size: 13px;
    font-weight: 700;
    box-shadow: none !important;
}

.gradebook-page > .flex:first-child :deep(button span),
.gradebook-page > .flex:first-child :deep(button svg) {
    color: #FFFFFF !important;
}

.gradebook-page > .flex:first-child :deep(button:hover),
.gradebook-page > .flex:first-child :deep(button:focus) {
    background: var(--gb-primary) !important;
    color: #FFFFFF !important;
}

/* =========================================
   RESUMEN DE ESTADÍSTICAS
========================================= */

.gradebook-page .gb-overview {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
}

.gradebook-page .gb-metrics {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0;
    overflow: hidden;
    min-width: 0;
    background: #FFFFFF;
    border: 1px solid var(--gb-border);
    border-radius: 10px;
}

.gradebook-page .gb-metric {
    display: flex;
    align-items: center;
    gap: 11px;
    min-width: 0;
    min-height: 68px;
    padding: 10px 16px;
    background: #FFFFFF;
}

.gradebook-page .gb-metric + .gb-metric {
    border-left: 1px solid var(--gb-border);
}

.gradebook-page .gb-metric-icon {
    display: flex;
    flex: 0 0 36px;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: #EDF5FC;
    color: var(--gb-primary);
    font-size: 19px;
}

.gradebook-page .gb-metric-label {
    color: var(--gb-muted);
    font-size: 13px;
    line-height: 1.3;
}

.gradebook-page .gb-metric-value {
    margin-top: 2px;
    color: var(--gb-dark);
    font-size: 22px;
    font-weight: 750;
    line-height: 1.15;
}

/* =========================================
   PANEL DE EVALUACIÓN Y PONDERACIÓN
========================================= */

.gradebook-page .gb-settings {
    overflow: hidden;
    background: #F8FBFF;
    border: 1px solid var(--gb-border);
    border-radius: 10px;
}

.gradebook-page .gb-settings-heading {
    padding: 9px 13px;
    background: #EDF5FD;
    border-bottom: 1px solid var(--gb-border);
    color: var(--gb-dark);
    font-size: 13px;
    font-weight: 750;
    text-transform: uppercase;
    letter-spacing: 0.25px;
}

.gradebook-page .gb-settings-content {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 8px 14px;
    padding: 9px 13px 5px;
}

.gradebook-page .gb-settings-title {
    color: #526B82;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
}

.gradebook-page .gb-settings-badges {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    flex-wrap: wrap;
    gap: 7px;
}

.gradebook-page .gb-settings-badge {
    padding: 5px 10px;
    border: 1px solid #C9DCEC;
    border-radius: 7px;
    background: #EDF5FC;
    color: #365B78;
    font-size: 11px;
    font-weight: 600;
    line-height: 1.2;
}

.gradebook-page .gb-settings-note {
    padding: 2px 13px 9px;
    color: var(--gb-muted);
    font-size: 10px;
    line-height: 1.4;
}

/* =========================================
   CONTENEDOR Y DESPLAZAMIENTO DE TABLA
========================================= */

.gradebook-page .overflow-hidden:has(table) {
    width: 100%;
    max-width: 100%;
    overflow: hidden;
    background: #FFFFFF;
    border: 1px solid var(--gb-border);
    border-radius: 10px;
    box-shadow: 0 2px 7px rgba(28, 66, 100, 0.035);
}

.gradebook-page .overflow-x-auto {
    width: 100%;
    max-width: 100%;
    overflow-x: auto;
    overscroll-behavior-x: contain;
    scrollbar-width: thin;
    scrollbar-color: #9BB9D3 #EDF3F9;
}

.gradebook-page .overflow-x-auto::-webkit-scrollbar {
    height: 8px;
}

.gradebook-page .overflow-x-auto::-webkit-scrollbar-track {
    background: #EDF3F9;
}

.gradebook-page .overflow-x-auto::-webkit-scrollbar-thumb {
    background: #9BB9D3;
    border: 1px solid #EDF3F9;
    border-radius: 20px;
}

/* =========================================
   TABLA
========================================= */

.gradebook-page table {
    width: max-content;
    min-width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    table-layout: fixed;
}

.gradebook-page table th,
.gradebook-page table td {
    box-sizing: border-box;
    vertical-align: middle;
}

/* Encabezados agrupados */
.gradebook-page table thead th {
    position: static;
    z-index: 2;
    padding: 9px 8px !important;
    background: #F1F4F7 !important;
    border-bottom: 1px solid #DCE4EC;
    color: var(--gb-dark) !important;
    font-size: 11px;
    font-weight: 700;
    line-height: 1.3;
    text-align: center;
    white-space: normal;
}

.gradebook-page table thead tr:first-child th {
    height: 38px;
    text-transform: uppercase;
}

.gradebook-page table thead tr:nth-child(2) th {
    height: 58px;
    background: #F7F9FC !important;
    font-size: 11px;
    font-weight: 650;
}

/* Estudiante */
.gradebook-page table thead th:first-child,
.gradebook-page table tbody td:first-child {
    width: 220px !important;
    min-width: 220px !important;
    max-width: 220px !important;
}

.gradebook-page table thead th:first-child {
    position: sticky;
    left: 0;
    z-index: 8;
    background: #F1F4F7 !important;
    text-align: left;
}

/* Evaluaciones individuales */
.gradebook-page table thead th.gb-individual-head {
    width: 120px !important;
    min-width: 120px !important;
    max-width: 120px !important;
    background: #F7F9FC !important;
    border-right: 1px solid #E0E8F0;
}

.gradebook-page table thead th div + div {
    margin-top: 3px;
    color: #718398 !important;
    font-size: 10px;
    font-weight: 400;
}

/* Promedios */
.gradebook-page table thead th.gb-average-group,
.gradebook-page table thead th.gb-average-head {
    background: #EAF3FC !important;
    color: var(--gb-dark) !important;
}

.gradebook-page table thead th.gb-average-group {
    border-left: 2px solid #B7CFE5;
}

.gradebook-page table thead th.gb-average-head {
    width: 125px !important;
    min-width: 125px !important;
    max-width: 125px !important;
}

/* Total */
.gradebook-page table thead th.gb-total-head {
    width: 110px !important;
    min-width: 110px !important;
    max-width: 110px !important;
    background: #DCEBFA !important;
    border-left: 2px solid #AFCBE3;
    border-right: 1px solid #D1E1F0;
    color: var(--gb-dark) !important;
}

/* =========================================
   FILAS Y CELDAS
========================================= */

.gradebook-page table tbody td {
    height: 60px;
    padding: 9px 8px !important;
    background: #FFFFFF;
    border-bottom: 1px solid #E7EDF3;
    color: var(--gb-text);
    font-size: 12px;
    text-align: center;
    white-space: nowrap;
}

.gradebook-page table tbody tr:last-child td {
    border-bottom: 0;
}

/* Columna del estudiante */
.gradebook-page table tbody td:first-child {
    position: sticky;
    left: 0;
    z-index: 3;
    background: #FFFFFF !important;
    border-right: 1px solid var(--gb-border);
    text-align: left;
}

.gradebook-page table tbody td:first-child .flex {
    gap: 7px;
}

.gradebook-page table tbody td:first-child img,
.gradebook-page table tbody td:first-child .size-8 {
    width: 30px;
    height: 30px;
    flex-shrink: 0;
}

.gradebook-page table tbody td:first-child .font-medium {
    color: #263F56;
    font-size: 12px;
    font-weight: 700;
}

.gradebook-page table tbody td:first-child .text-xs {
    color: #8795A4;
    font-size: 10px;
}

/* Celdas de evaluaciones individuales */
.gradebook-page table tbody td.gb-individual-cell {
    width: 120px !important;
    min-width: 120px !important;
    max-width: 120px !important;
    background: #FFFFFF;
    border-right: 1px solid #E5EBF1;
}

/* Celdas de promedios */
.gradebook-page table tbody td.gb-average-cell {
    width: 125px !important;
    min-width: 125px !important;
    max-width: 125px !important;
    background: #F0F6FC !important;
    border-left: 1px solid #D7E5F1;
    color: var(--gb-dark);
}

.gradebook-page table tbody td.gb-average-cell:nth-last-child(3) {
    border-left: 2px solid #B7CFE5;
}

/* Total del curso */
.gradebook-page table tbody td.gb-total-cell {
    position: static;
    width: 110px !important;
    min-width: 110px !important;
    max-width: 110px !important;
    background: #E5F0FB !important;
    border-left: 2px solid #AFCBE3;
    color: var(--gb-dark);
}

/* =========================================
   NOTAS Y ESTADOS
========================================= */

.gradebook-page .gb-grade-number {
    color: #104D70 !important;
    font-size: 21px !important;
    font-weight: 800 !important;
    line-height: 1.15;
    letter-spacing: -0.4px;
    font-variant-numeric: tabular-nums;
}

.gradebook-page .gb-grade-scale {
    margin-left: 2px;
    color: #A5AFBA !important;
    font-size: 13px !important;
    font-weight: 400 !important;
}

.gradebook-page .gb-grade-pending {
    display: inline-flex !important;
    align-items: center;
    justify-content: center;
    padding: 4px 9px !important;
    border: 0 !important;
    border-radius: 6px !important;
    background: #EEF0F2 !important;
    color: #7B8793 !important;
    font-size: 11px !important;
    font-weight: 500 !important;
    line-height: 1.3;
    text-decoration: none !important;
}

.gradebook-page .gb-total-cell .gb-grade-number {
    font-size: 23px !important;
}

/* Pendiente en la celda total */
.gradebook-page td.gb-total-cell > span.text-xs {
    display: inline-flex;
    padding: 4px 9px;
    border-radius: 6px;
    background: #EEF0F2;
    color: #7B8793 !important;
    font-size: 11px;
}

/* =========================================
   BOTONES DE REVISIÓN
========================================= */

.gradebook-page table tbody button {
    border: 1px solid transparent;
    border-radius: 7px;
    transition: background-color 0.15s ease;
}

.gradebook-page table tbody button:hover {
    background: #EDF5FC;
    border-color: #D8E6F2;
}

.gradebook-page table tbody button:focus-visible {
    outline: 2px solid #176B9A;
    outline-offset: 2px;
}

/* =========================================
   ESTADOS Y MENSAJES
========================================= */

.gradebook-page > .rounded-5 {
    border-color: var(--gb-border);
    border-radius: 10px;
    background: #FFFFFF;
}

/* =========================================
   RESPONSIVE
========================================= */

@media (max-width: 700px) {
    .gradebook-page {
        gap: 10px;
    }

    .gradebook-page h2 {
        font-size: 19px;
    }

    .gradebook-page .gb-metric {
        min-height: 60px;
        padding: 8px;
        gap: 7px;
    }

    .gradebook-page .gb-metric-icon {
        flex-basis: 29px;
        width: 29px;
        height: 29px;
        font-size: 15px;
    }

    .gradebook-page .gb-metric-label {
        font-size: 11px;
    }

    .gradebook-page .gb-metric-value {
        font-size: 19px;
    }

    .gradebook-page .gb-settings-content {
        align-items: flex-start;
        flex-direction: column;
    }

    .gradebook-page .gb-settings-badges {
        justify-content: flex-start;
    }

    .gradebook-page table thead th:first-child,
    .gradebook-page table tbody td:first-child {
        width: 190px !important;
        min-width: 190px !important;
        max-width: 190px !important;
    }

    .gradebook-page table thead th.gb-individual-head,
    .gradebook-page table tbody td.gb-individual-cell {
        width: 112px !important;
        min-width: 112px !important;
        max-width: 112px !important;
    }

    .gradebook-page .gb-grade-number {
        font-size: 18px !important;
    }
}

@media (max-width: 420px) {
    .gradebook-page .gb-metric {
        flex-direction: column;
        align-items: flex-start;
    }

    .gradebook-page .gb-metric-icon {
        display: none;
    }
}

/* =========================================
   AJUSTES AZUL UNIFICADO
========================================= */

.gradebook-page {
    --gb-primary: #0878D1;
    --gb-dark: #0F2744;
    --gb-border: #BFDBFE;
    padding: 20px;
}

/* Botón Actualizar: mismo azul y hover que el resto de la app */
.gradebook-page > .flex:first-child :deep(button) {
    border-color: #0878D1;
    background: #0878D1 !important;
    box-shadow: 0 4px 10px rgba(8, 120, 209, 0.25) !important;
    transition: background 0.2s ease, transform 0.2s ease;
}
.gradebook-page > .flex:first-child :deep(button:hover),
.gradebook-page > .flex:first-child :deep(button:focus) {
    border-color: #0563B2;
    background: #0563B2 !important;
    transform: translateY(-1px);
}

/* Tarjetas de resumen separadas, con acento azul */
.gradebook-page .gb-metrics {
    gap: 14px;
    overflow: visible;
    border: 0;
    background: transparent;
}
.gradebook-page .gb-metric {
    border: 1px solid #BFDBFE;
    border-left: 4px solid #0878D1;
    border-radius: 12px;
    background: #FFFFFF;
    box-shadow: 0 4px 16px rgba(8, 120, 209, 0.07);
}
.gradebook-page .gb-metric + .gb-metric {
    border-left: 4px solid #0878D1;
}
.gradebook-page .gb-metric-icon {
    background: #EAF3FF;
    color: #0878D1;
}
.gradebook-page .gb-metric-value {
    color: #0F2744;
    font-size: 24px;
}

/* Evaluación del curso */
.gradebook-page .gb-settings {
    border-color: #BFDBFE;
    border-radius: 12px;
    background: #FFFFFF;
    box-shadow: 0 4px 16px rgba(8, 120, 209, 0.07);
}
.gradebook-page .gb-settings-heading {
    background: #EAF3FF;
    border-bottom-color: #BFDBFE;
    color: #0B5CAD;
}
.gradebook-page .gb-settings-badge {
    border-color: #BFDBFE;
    background: #EAF3FF;
    color: #0B5CAD;
}
.gradebook-page .gb-settings-note {
    font-size: 11px;
}

/* Contenedor de la tabla */
.gradebook-page .overflow-hidden:has(table) {
    border-color: #BFDBFE;
    border-radius: 12px;
    box-shadow: 0 4px 16px rgba(8, 120, 209, 0.07);
}

/* Encabezados: grises a azul tenue, un tono por grupo */
.gradebook-page table thead tr:first-child th {
    background: #EAF3FF !important;
    border-bottom-color: #BFDBFE;
    color: #0B5CAD !important;
}
.gradebook-page table thead th:first-child {
    background: #EAF3FF !important;
}
.gradebook-page table thead tr:nth-child(2) th {
    background: #F4F9FF !important;
}
.gradebook-page table thead th.gb-individual-head {
    background: #F4F9FF !important;
    border-right-color: #DCEBFE;
}
.gradebook-page table thead th.gb-average-group,
.gradebook-page table thead th.gb-average-head {
    background: #DCEBFE !important;
    border-left-color: #93C5FD;
}
.gradebook-page table thead th.gb-total-head {
    background: #BFDBFE !important;
    border-left-color: #60A5FA;
    color: #0F2744 !important;
}

/* Filas con hover azul suave */
.gradebook-page table tbody tr:hover td.gb-individual-cell,
.gradebook-page table tbody tr:hover td:first-child {
    background: #F4F9FF !important;
}

/* Promedios y total en azul tenue */
.gradebook-page table tbody td.gb-average-cell {
    background: #EAF3FF !important;
    border-left-color: #BFDBFE;
}
.gradebook-page table tbody td.gb-average-cell:nth-last-child(3) {
    border-left-color: #93C5FD;
}
.gradebook-page table tbody td.gb-total-cell {
    background: #DCEBFE !important;
    border-left-color: #60A5FA;
}

/* Notas: número azul, "/20" tenue, "Pendiente" en azul suave */
.gradebook-page .gb-grade-number {
    color: #0B5CAD !important;
}
.gradebook-page .gb-grade-scale {
    color: #94A3B8 !important;
}
.gradebook-page .gb-grade-pending,
.gradebook-page td.gb-total-cell > span.text-xs {
    background: #EAF3FF !important;
    color: #0B5CAD !important;
}

/* Botón de revisar entrega */
.gradebook-page table tbody button:hover {
    background: #EAF3FF;
    border-color: #BFDBFE;
}
.gradebook-page table tbody button:focus-visible {
    outline-color: #0878D1;
}

/* Barra de desplazamiento */
.gradebook-page .overflow-x-auto {
    scrollbar-color: #60A5FA #EAF3FF;
}
.gradebook-page .overflow-x-auto::-webkit-scrollbar-track {
    background: #EAF3FF;
}
.gradebook-page .overflow-x-auto::-webkit-scrollbar-thumb {
    background: #60A5FA;
    border-color: #EAF3FF;
}

@media (max-width: 700px) {
    .gradebook-page {
        padding: 12px;
    }
    .gradebook-page .gb-metrics {
        gap: 8px;
    }
}
</style>
