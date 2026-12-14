<template>
    <div class="mt-6 mb-12 space-y-6">
        <div class="rounded-2xl bg-gradient-to-r from-[#0B2A4F] via-[#0F3D6E] to-[#116728] p-6 text-white shadow-md">
            <div class="flex flex-wrap items-center justify-between gap-4">
                <div>
                    <div class="text-xs font-bold uppercase tracking-wider text-emerald-300">
                        Trayectoria Académica · Ccomunes
                    </div>
                    <h2 class="mt-1 text-2xl font-extrabold">
                        Mis Logros, Certificados, Constancias y Becas
                    </h2>
                    <p class="mt-1 text-sm text-slate-200">
                        Gestiona tus credenciales institucionales verificadas, tu historial de cursos y tus beneficios por mérito académico.
                    </p>
                </div>
                <div class="flex flex-wrap gap-3">
                    <div class="rounded-xl bg-white/10 px-4 py-2.5 text-center backdrop-blur-sm border border-white/15">
                        <div class="text-2xl font-black text-amber-300">{{ dashboard?.summary?.certificates_count || 0 }}</div>
                        <div class="text-[11px] font-semibold uppercase text-slate-200">Credenciales</div>
                    </div>
                    <div class="rounded-xl bg-white/10 px-4 py-2.5 text-center backdrop-blur-sm border border-white/15">
                        <div class="text-2xl font-black text-emerald-300">{{ dashboard?.summary?.approved || 0 }}</div>
                        <div class="text-[11px] font-semibold uppercase text-slate-200">Aprobados</div>
                    </div>
                    <div class="rounded-xl bg-white/10 px-4 py-2.5 text-center backdrop-blur-sm border border-white/15">
                        <div class="text-2xl font-black text-sky-300">{{ dashboard?.summary?.distinguished || 0 }}</div>
                        <div class="text-[11px] font-semibold uppercase text-slate-200">Destacados</div>
                    </div>
                </div>
            </div>
        </div>

        <div class="flex flex-wrap gap-2 border-b border-[#E2E8F0] pb-2">
            <button
                v-for="tab in tabs"
                :key="tab.id"
                type="button"
                class="inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-bold transition"
                :class="
                    activeTab === tab.id
                        ? 'bg-[#0F2744] text-white shadow-xs'
                        : 'bg-[#F8FAFC] text-[#475569] hover:bg-[#EFF6FF] hover:text-[#0B5CAD]'
                "
                @click="activeTab = tab.id"
            >
                <span>{{ tab.icon }}</span>
                <span>{{ tab.label }}</span>
            </button>
        </div>

        <div v-if="activeTab === 'credentials'" class="space-y-4">
            <div v-if="dashboard?.certificates?.length" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                <div
                    v-for="cert in dashboard.certificates"
                    :key="cert.name"
                    class="flex flex-col justify-between rounded-2xl border border-[#CBD5E1] bg-white p-5 shadow-xs hover:border-[#0878D1] transition"
                >
                    <div>
                        <div class="flex items-center justify-between gap-2 mb-3">
                            <span
                                class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-extrabold"
                                :class="
                                    cert.document_type === 'Certificado'
                                        ? 'bg-blue-50 text-[#0B5CAD] border border-blue-200'
                                        : cert.document_type === 'Constancia de Aprobación'
                                          ? 'bg-emerald-50 text-[#116728] border border-emerald-200'
                                          : 'bg-amber-50 text-amber-800 border border-amber-200'
                                "
                            >
                                {{ cert.document_type || 'Certificado' }}
                            </span>
                            <span
                                v-if="cert.is_distinguished"
                                class="inline-flex items-center rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-extrabold text-amber-900"
                            >
                                ★ Destacado
                            </span>
                        </div>

                        <h3 class="font-extrabold text-base text-[#0F2744] leading-snug">
                            {{ cert.course_title }}
                        </h3>

                        <div class="mt-3 space-y-1 text-xs text-ink-gray-6">
                            <div>Emitido: <strong>{{ dayjs(cert.issue_date).format('DD/MM/YYYY') }}</strong></div>
                            <div v-if="cert.final_grade >= 12.5">Nota final: <strong>{{ Number(cert.final_grade).toFixed(1) }} / 20</strong></div>
                            <div>Código: <code class="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-800">{{ cert.verification_code || cert.name }}</code></div>
                        </div>
                    </div>

                    <div class="mt-5 pt-3 border-t border-[#E2E8F0] flex items-center justify-between gap-2">
                        <a
                            :href="credentialUrl(cert.name)"
                            target="_blank"
                            rel="noopener noreferrer"
                            class="w-full text-center rounded-xl bg-[#116728] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#0d5220]"
                        >
                            Ver y Descargar PDF Oficial
                        </a>
                    </div>
                </div>
            </div>
            <div v-else class="rounded-2xl border border-dashed border-[#CBD5E1] bg-[#F8FAFC] p-8 text-center text-sm text-ink-gray-6">
                Aún no tienes certificados ni constancias emitidas. Completa tus sesiones y evaluaciones para obtenerlos automáticamente.
            </div>
        </div>

        <div v-if="activeTab === 'courses'" class="space-y-4">
            <div class="flex flex-wrap gap-2">
                <button
                    v-for="f in courseFilters"
                    :key="f.id"
                    type="button"
                    class="rounded-full px-3.5 py-1.5 text-xs font-bold border transition"
                    :class="
                        courseFilter === f.id
                            ? 'bg-[#0878D1] text-white border-[#0878D1]'
                            : 'bg-white text-ink-gray-7 border-[#CBD5E1] hover:bg-slate-50'
                    "
                    @click="courseFilter = f.id"
                >
                    {{ f.label }} ({{ f.count }})
                </button>
            </div>

            <div v-if="filteredCourses.length" class="overflow-x-auto rounded-2xl border border-[#E2E8F0] bg-white">
                <table class="min-w-full divide-y divide-[#E2E8F0] text-sm">
                    <thead class="bg-[#F8FAFC] text-left text-xs font-bold uppercase text-[#475569]">
                        <tr>
                            <th class="px-4 py-3">Curso / Actividad</th>
                            <th class="px-4 py-3">Participación</th>
                            <th class="px-4 py-3">Nota (0–20)</th>
                            <th class="px-4 py-3">Estado Académico</th>
                            <th class="px-4 py-3">Credencial</th>
                        </tr>
                    </thead>
                    <tbody class="divide-y divide-[#E2E8F0]">
                        <tr v-for="c in filteredCourses" :key="c.enrollment" class="hover:bg-[#F8FBFF]">
                            <td class="px-4 py-3 font-bold text-[#0F2744]">
                                {{ c.course_title }}
                                <span v-if="c.paid_course" class="ml-2 rounded bg-blue-50 px-1.5 py-0.5 text-[10px] font-bold text-[#0B5CAD]">Curso de pago</span>
                            </td>
                            <td class="px-4 py-3 text-xs text-ink-gray-7">
                                {{ c.attended_sessions }} / {{ c.total_sessions }} sesiones ({{ c.participation_percentage }}%)
                            </td>
                            <td class="px-4 py-3 font-extrabold text-[#0F2744]">
                                {{ c.teacher_validated ? Number(c.final_grade).toFixed(1) + ' / 20' : 'Pendiente' }}
                            </td>
                            <td class="px-4 py-3">
                                <span
                                    class="inline-flex rounded-full px-2.5 py-0.5 text-xs font-bold"
                                    :class="
                                        c.is_distinguished
                                            ? 'bg-amber-100 text-amber-900'
                                            : c.is_approved
                                              ? 'bg-emerald-100 text-emerald-800'
                                              : c.is_failed
                                                ? 'bg-rose-100 text-rose-800'
                                                : 'bg-sky-100 text-sky-800'
                                    "
                                >
                                    {{ c.academic_status }}
                                </span>
                            </td>
                            <td class="px-4 py-3 text-xs">
                                <a
                                    v-if="c.certificate"
                                    :href="credentialUrl(c.certificate.name)"
                                    target="_blank"
                                    class="font-bold text-[#116728] underline"
                                >
                                    {{ c.issued_document_type }}
                                </a>
                                <span v-else class="text-ink-gray-5">{{ c.issued_document_type }}</span>
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>
            <div v-else class="rounded-2xl border border-dashed border-[#CBD5E1] p-6 text-center text-sm text-ink-gray-6">
                No hay cursos registrados en esta categoría.
            </div>
        </div>

        <div v-if="activeTab === 'achievements'">
            <div v-if="dashboard?.achievements?.length" class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
                <div
                    v-for="ach in dashboard.achievements"
                    :key="ach.id"
                    class="flex items-center gap-4 rounded-2xl border border-[#E2E8F0] bg-white p-4 shadow-xs"
                >
                    <div
                        class="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl text-2xl"
                        :class="ach.badge_type === 'destacado' ? 'bg-amber-100 text-amber-700' : 'bg-emerald-100 text-[#116728]'"
                    >
                        {{ ach.badge_type === 'destacado' ? '🏆' : '🎖️' }}
                    </div>
                    <div>
                        <div class="text-xs font-extrabold uppercase text-[#116728]">{{ ach.title }}</div>
                        <div class="font-bold text-sm text-[#0F2744] mt-0.5">{{ ach.course_title }}</div>
                        <div class="text-[11px] text-ink-gray-5 mt-0.5">Obtenido: {{ ach.issued_on }}</div>
                    </div>
                </div>
            </div>
            <div v-else class="rounded-2xl border border-dashed border-[#CBD5E1] p-6 text-center text-sm text-ink-gray-6">
                Aún no tienes insignias desbloqueadas. Aprueba tus cursos con nota ≥ 13 (o ≥ 18 para Mención Destacada).
            </div>
        </div>

        <div v-if="activeTab === 'scholarships'" class="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div
                v-for="sch in (dashboard?.scholarships || [])"
                :key="sch.id"
                class="rounded-2xl border p-5 space-y-3"
                :class="sch.unlocked ? 'border-emerald-300 bg-emerald-50/40' : 'border-[#CBD5E1] bg-white'"
            >
                <div class="flex items-center justify-between gap-2">
                    <span class="text-base font-extrabold text-[#0F2744]">{{ sch.title }}</span>
                    <span
                        class="rounded-full px-2.5 py-0.5 text-xs font-extrabold"
                        :class="sch.unlocked ? 'bg-[#116728] text-white' : 'bg-slate-100 text-slate-600'"
                    >
                        {{ sch.unlocked ? 'DESBLOQUEADA' : 'EN PROGRESO' }}
                    </span>
                </div>
                <p class="text-xs text-ink-gray-7 leading-relaxed">{{ sch.description }}</p>
                <div class="space-y-1">
                    <div class="flex justify-between text-xs font-bold text-[#0F2744]">
                        <span>Progreso alcanzado</span>
                        <span>{{ sch.current }} / {{ sch.required }} cursos</span>
                    </div>
                    <div class="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                        <div
                            class="h-full rounded-full bg-[#116728] transition-all"
                            :style="{ width: Math.min(100, Math.round((sch.current / sch.required) * 100)) + '%' }"
                        ></div>
                    </div>
                </div>
                <div v-if="sch.unlocked" class="pt-2">
                    <div class="rounded-xl border border-emerald-300 bg-white px-3.5 py-2 flex items-center justify-between">
                        <span class="text-xs font-semibold text-ink-gray-7">Código de beneficio:</span>
                        <code class="font-mono text-sm font-black text-[#116728]">{{ sch.code }}</code>
                    </div>
                </div>
            </div>
        </div>
    
    <!-- Sección Estudiante: Solicitar Revisión de Evaluación y Seguimiento -->
    <div style="margin-top:20px; border:1px solid #d1d5db; border-radius:12px; background:#ffffff; padding:20px; box-shadow:0 1px 2px rgba(0,0,0,0.04);">
      <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px; border-bottom:1px solid #f3f4f6; padding-bottom:14px;">
        <div>
          <h3 style="margin:0; font-size:16px; font-weight:700; color:#111827;">Solicitudes de Revisión de Evaluaciones</h3>
          <p style="margin:4px 0 0 0; font-size:12px; color:#6b7280;">
            Si consideras que una tarea, cuestionario o calificación final requiere recalificación, adjunta tu evidencia y sustento para el docente.
          </p>
        </div>
        <button
          type="button"
          @click="openNewReviewModal"
          style="display:inline-flex; align-items:center; gap:6px; background:#047857; color:#ffffff; border:none; border-radius:8px; padding:9px 16px; font-size:13px; font-weight:600; cursor:pointer; box-shadow:0 1px 2px rgba(0,0,0,0.08);"
        >
          + Solicitar revisión de nota
        </button>
      </div>

      <div v-if="studentReviewsLoading" style="padding:24px 0; text-align:center; font-size:13px; color:#6b7280;">
        Cargando tus solicitudes de revisión...
      </div>

      <div v-else-if="!studentReviews || studentReviews.length === 0" style="padding:24px 0; text-align:center;">
        <p style="margin:0 0 12px 0; font-size:13px; color:#6b7280;">No has enviado solicitudes de revisión de evaluación todavía.</p>
        <button
          type="button"
          @click="openNewReviewModal"
          style="display:inline-flex; align-items:center; gap:6px; background:#065f46; color:#ffffff; border:none; border-radius:8px; padding:9px 18px; font-size:13px; font-weight:600; cursor:pointer;"
        >
          + Crear primera solicitud de revisión
        </button>
      </div>

      <div v-else style="margin-top:16px; display:flex; flex-direction:column; gap:14px;">
        <div
          v-for="req in studentReviews"
          :key="req.name"
          style="border:1px solid #e5e7eb; border-radius:10px; background:#f9fafb; padding:16px;"
        >
          <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px;">
            <div>
              <span style="font-size:14px; font-weight:700; color:#111827;">{{ req.course_title || req.course }}</span>
              <span style="margin-left:8px; background:#e5e7eb; color:#374151; border-radius:6px; padding:2px 8px; font-size:12px; font-weight:600;">
                {{ req.evaluation_type }} · {{ req.evaluation_reference }}
              </span>
            </div>
            <span
              :style="{
                padding: '3px 10px',
                borderRadius: '999px',
                fontSize: '12px',
                fontWeight: '700',
                background: req.status === 'Corregida' ? '#d1fae5' : (req.status === 'Ratificada' ? '#dbeafe' : '#fef3c7'),
                color: req.status === 'Corregida' ? '#065f46' : (req.status === 'Ratificada' ? '#1e40af' : '#92400e')
              }"
            >
              {{ req.status }}
            </span>
          </div>

          <p style="margin:8px 0 0 0; font-size:12px; color:#374151;">
            Nota anterior: <strong>{{ req.current_grade }}</strong>
            <span v-if="req.status !== 'Pendiente'"> · Nota final tras revisión: <strong>{{ req.updated_grade }}</strong></span>
          </p>

          <div style="margin-top:10px; background:#ffffff; border:1px solid #e5e7eb; border-radius:8px; padding:12px; font-size:12px; color:#1f2937;">
            <strong style="color:#4b5563; display:block; margin-bottom:4px;">Tu sustento enviado:</strong>
            <div style="white-space:pre-line;">{{ req.requested_reason }}</div>
            <div v-if="(req.student_files && req.student_files.length) || req.student_evidence_links" style="margin-top:8px; padding-top:8px; border-top:1px solid #f3f4f6; display:flex; flex-wrap:wrap; gap:8px;">
              <a
                v-for="(f, i) in req.student_files"
                :key="i"
                :href="f.file_url"
                target="_blank"
                style="display:inline-flex; align-items:center; gap:4px; border:1px solid #d1d5db; background:#f9fafb; border-radius:6px; padding:4px 10px; font-size:12px; color:#111827; text-decoration:none;"
              >
                📎 {{ f.file_name || 'Archivo adjunto' }}
              </a>
              <a
                v-if="req.student_evidence_links"
                :href="req.student_evidence_links"
                target="_blank"
                style="display:inline-flex; align-items:center; gap:4px; border:1px solid #bfdbfe; background:#eff6ff; border-radius:6px; padding:4px 10px; font-size:12px; color:#1d4ed8; text-decoration:none;"
              >
                🔗 Enlace de evidencia
              </a>
            </div>
          </div>

          <div v-if="req.teacher_response" style="margin-top:10px; background:#ecfdf5; border:1px solid #a7f3d0; border-radius:8px; padding:12px; font-size:12px; color:#064e3b;">
            <strong style="display:block; margin-bottom:4px;">Respuesta del docente ({{ req.status }}):</strong>
            <div style="white-space:pre-line;">{{ req.teacher_response }}</div>
            <div v-if="(req.teacher_files && req.teacher_files.length) || req.teacher_evidence_links" style="margin-top:8px; display:flex; flex-wrap:wrap; gap:8px;">
              <a
                v-for="(tf, i) in req.teacher_files"
                :key="i"
                :href="tf.file_url"
                target="_blank"
                style="display:inline-flex; align-items:center; gap:4px; border:1px solid #6ee7b7; background:#ffffff; border-radius:6px; padding:4px 10px; font-size:12px; color:#065f46; text-decoration:none;"
              >
                📎 {{ tf.file_name || 'Archivo del docente' }}
              </a>
              <a
                v-if="req.teacher_evidence_links"
                :href="req.teacher_evidence_links"
                target="_blank"
                style="display:inline-flex; align-items:center; gap:4px; border:1px solid #bfdbfe; background:#ffffff; border-radius:6px; padding:4px 10px; font-size:12px; color:#1d4ed8; text-decoration:none;"
              >
                🔗 Enlace del docente
              </a>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showNewReviewModal" @click.self="showNewReviewModal = false" style="position:fixed; inset:0; z-index:99999; background:rgba(17,24,39,0.65); display:flex; align-items:center; justify-content:center; padding:16px; overflow-y:auto;">
        <div style="background:#ffffff; border-radius:14px; width:100%; max-width:600px; max-height:90vh; overflow-y:auto; padding:24px; box-shadow:0 20px 25px -5px rgba(0,0,0,0.25); border:1px solid #e5e7eb; display:flex; flex-direction:column; gap:14px;">
          <div class="flex items-center justify-between border-b border-gray-100 pb-3">
            <h4 class="text-base font-semibold text-gray-900">Solicitar Revisión de Evaluación</h4>
            <button type="button" @click="showNewReviewModal = false" class="text-gray-400 hover:text-gray-600 text-sm">✕</button>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-700 mb-1">Curso *</label>
            <select
              v-model="newReview.course"
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
            >
              <option value="" disabled>Selecciona un curso...</option>
              <option v-for="c in availableCourses" :key="c.name" :value="c.name">
                {{ c.title || c.name }}
              </option>
            </select>
          </div>

          <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div>
              <label class="block text-xs font-medium text-gray-700 mb-1">Tipo</label>
              <select
                v-model="newReview.evaluation_type"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
              >
                <option value="Tarea">Tarea</option>
                <option value="Cuestionario">Cuestionario</option>
                <option value="Nota Final / Acta">Nota Final / Acta</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-700 mb-1">Nombre / Sesión *</label>
              <input
                type="text"
                v-model="newReview.evaluation_reference"
                placeholder="Ej. Tarea Sesión 1"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
              />
            </div>
            <div>
              <label class="block text-xs font-medium text-gray-700 mb-1">Nota actual</label>
              <input
                type="number"
                step="0.5"
                min="0"
                max="20"
                v-model.number="newReview.current_grade"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
              />
            </div>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-700 mb-1">Motivo y sustento de la solicitud *</label>
            <textarea
              rows="4"
              v-model="newReview.requested_reason"
              placeholder="Detalla qué pregunta, criterio o entrega solicitas revisar..."
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
            ></textarea>
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-700 mb-1">Enlace en línea de evidencia (Drive, Video, Docs, etc.)</label>
            <input
              type="url"
              v-model="newReview.evidence_links"
              placeholder="https://..."
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800"
            />
          </div>

          <div>
            <label class="block text-xs font-medium text-gray-700 mb-1">
              Adjuntar archivos de evidencia (Imagen, Video, PDF, Word, TXT, etc.)
            </label>
            <input
              type="file"
              multiple
              accept="image/*,video/*,.pdf,.doc,.docx,.txt,.xlsx,.pptx"
              @change="handleStudentEvidenceUpload"
              class="block w-full text-xs text-gray-600 file:mr-3 file:rounded-lg file:border-0 file:bg-gray-900 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white hover:file:bg-gray-800"
            />
            <p v-if="uploadingStudentFiles" class="mt-1 text-xs text-amber-700">Subiendo archivo(s) de evidencia...</p>
            <div v-if="newReview.evidence_files.length" class="mt-2 flex flex-wrap gap-2">
              <span
                v-for="(f, i) in newReview.evidence_files"
                :key="i"
                class="inline-flex items-center gap-1.5 rounded bg-gray-100 px-2.5 py-1 text-xs text-gray-800"
              >
                📎 {{ f.file_name }}
                <button type="button" @click="newReview.evidence_files.splice(i, 1)" class="text-red-600 font-bold">×</button>
              </span>
            </div>
          </div>

          <div class="flex justify-end gap-2 border-t border-gray-100 pt-3">
            <button
              type="button"
              @click="showNewReviewModal = false"
              class="rounded-lg border border-gray-300 px-4 py-2 text-xs font-medium text-gray-700 hover:bg-gray-50"
            >
              Cancelar
            </button>
            <button
              type="button"
              @click="submitStudentReview" style="background:#047857; color:#ffffff; border:none; border-radius:8px; padding:8px 16px; font-size:13px; font-weight:600; cursor:pointer;"
              :disabled="submittingStudentReview"
              class="rounded-lg bg-emerald-700 px-4 py-2 text-xs font-medium text-white hover:bg-emerald-800 disabled:opacity-50"
            >
              {{ submittingStudentReview ? 'Enviando...' : 'Enviar solicitud al docente' }}
            </button>
          </div>
        </div>
      </div>
    </div>


</template>

<script setup>
import { call } from 'frappe-ui'
import { computed, inject, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

const dayjs = inject('$dayjs')
const route = useRoute()
const props = defineProps({
    profile: {
        type: Object,
        required: true,
    },
})

const dashboard = ref(null)
const activeTab = ref('credentials')
const courseFilter = ref('all')

const tabs = [
    { id: 'credentials', label: 'Certificados y Constancias', icon: '📜' },
    { id: 'courses', label: 'Historial de Cursos', icon: '📚' },
    { id: 'achievements', label: 'Logros e Insignias', icon: '🏆' },
    { id: 'scholarships', label: 'Semibecas y Becas', icon: '🎓' },
]

const courseFilters = computed(() => {
    const list = dashboard.value?.courses || []
    return [
        { id: 'all', label: 'Todos', count: list.length },
        { id: 'concluded', label: 'Concluidos', count: list.filter((c) => c.is_concluded).length },
        { id: 'in_progress', label: 'En proceso', count: list.filter((c) => !c.is_concluded).length },
        { id: 'approved', label: 'Aprobados', count: list.filter((c) => c.is_approved).length },
        { id: 'failed', label: 'Desaprobados', count: list.filter((c) => c.is_failed).length },
    ]
})

const filteredCourses = computed(() => {
    const list = dashboard.value?.courses || []
    if (courseFilter.value === 'concluded') return list.filter((c) => c.is_concluded)
    if (courseFilter.value === 'in_progress') return list.filter((c) => !c.is_concluded)
    if (courseFilter.value === 'approved') return list.filter((c) => c.is_approved)
    if (courseFilter.value === 'failed') return list.filter((c) => c.is_failed)
    return list
})

const credentialUrl = (certName) =>
    `/api/method/lms.lms.api.render_ccomunes_credential?certificate=${encodeURIComponent(certName)}`

const loadDashboard = async () => {
    const memberId = props.profile?.data?.name || route.params?.username
    if (!memberId) return
    try {
        dashboard.value = await call('lms.lms.api.get_student_achievements_dashboard', {
            member: memberId,
        })
    } catch (e) {}
}

watch(
    () => [props.profile?.data?.name, route.params?.username],
    () => {
        loadDashboard()
    },
    { immediate: true }
)

const studentReviews = ref([])
const availableCourses = ref([])
const showNewReviewModal = ref(false)
function openNewReviewModal() {
  if (!availableCourses.value || availableCourses.value.length === 0) {
    loadStudentReviews()
  }
  showNewReviewModal.value = true
}
const uploadingStudentFiles = ref(false)
const submittingStudentReview = ref(false)
const newReview = ref({
  course: '',
  evaluation_type: 'Tarea',
  evaluation_reference: '',
  current_grade: 0,
  requested_reason: '',
  evidence_links: '',
  evidence_files: [],
})

async function loadStudentReviews() {
  try {
    const r = await fetch('/api/method/lms.lms.grade_review.get_grade_review_requests', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Frappe-CSRF-Token': window.csrf_token || '',
      },
      body: JSON.stringify({}),
    })
    const j = await r.json()
    studentReviews.value = j?.message || []
  } catch (e) {
    studentReviews.value = []
  }
  try {
    const r2 = await fetch('/api/method/lms.lms.grade_review.get_student_courses_for_review', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Frappe-CSRF-Token': window.csrf_token || '',
      },
      body: JSON.stringify({}),
    })
    const j2 = await r2.json()
    availableCourses.value = j2?.message || []
    if (availableCourses.value.length && !newReview.value.course) {
      newReview.value.course = availableCourses.value[0].name
    }
  } catch (e) {}
}

async function handleStudentEvidenceUpload(event) {
  const files = Array.from(event.target.files || [])
  if (!files.length) return
  uploadingStudentFiles.value = true
  try {
    for (const file of files) {
      const fd = new FormData()
      fd.append('file', file, file.name)
      fd.append('is_private', '0')
      const resp = await fetch('/api/method/upload_file', {
        method: 'POST',
        headers: { 'X-Frappe-CSRF-Token': window.csrf_token || '' },
        body: fd,
      })
      const json = await resp.json()
      if (json?.message?.file_url) {
        newReview.value.evidence_files.push({
          file_name: file.name,
          file_url: json.message.file_url,
        })
      }
    }
  } finally {
    uploadingStudentFiles.value = false
    event.target.value = ''
  }
}

async function submitStudentReview() {
  if (!newReview.value.course || !newReview.value.requested_reason.trim()) {
    alert('Selecciona el curso y detalla el sustento de tu solicitud.')
    return
  }
  submittingStudentReview.value = true
  try {
    const resp = await fetch('/api/method/lms.lms.grade_review.submit_grade_review_request', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Frappe-CSRF-Token': window.csrf_token || '',
      },
      body: JSON.stringify({
        course: newReview.value.course,
        evaluation_type: newReview.value.evaluation_type,
        evaluation_reference: newReview.value.evaluation_reference || 'Evaluación',
        current_grade: newReview.value.current_grade,
        requested_reason: newReview.value.requested_reason,
        evidence_files: JSON.stringify(newReview.value.evidence_files),
        evidence_links: newReview.value.evidence_links,
      }),
    })
    const data = await resp.json()
    if (!resp.ok || data?.exc) {
      alert('No se pudo registrar la solicitud: ' + (data?._server_messages || data?.exception || resp.statusText))
      return
    }
    showNewReviewModal.value = false
    newReview.value.evaluation_reference = ''
    newReview.value.requested_reason = ''
    newReview.value.evidence_links = ''
    newReview.value.evidence_files = []
    await loadStudentReviews()
  } catch (err) {
    alert('Error al enviar solicitud: ' + (err?.message || err))
  } finally {
    submittingStudentReview.value = false
  }
}

onMounted(() => { loadStudentReviews() })
</script>
