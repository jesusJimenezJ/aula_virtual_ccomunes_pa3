<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { call, toast } from 'frappe-ui'
import { usersStore } from '@/stores/user'

type Status = 'Presente' | 'Tardanza' | 'Ausente' | 'Justificado'
type Tab = 'register' | 'history' | 'report'

interface Course {
    name: string
    title: string
}

interface Student {
    name: string
    full_name: string
}

interface AttendanceRow {
    student: string
    student_name: string
    status: Status
    remarks: string
}

interface Session {
    name: string
    session_title: string
    session_date: string
    record_count?: number
}

interface ReportStudent {
    student: string
    student_name: string
    Presente: number
    Tardanza: number
    Ausente: number
    Justificado: number
    percentage: number | null
}

const { userResource } = usersStore()

const statuses: Status[] = [
    'Presente',
    'Tardanza',
    'Ausente',
    'Justificado',
]

const tabs: { id: Tab; label: string }[] = [
    { id: 'register', label: 'Registrar asistencia' },
    { id: 'history', label: 'Historial' },
    { id: 'report', label: 'Reporte' },
]

const courses = ref<Course[]>([])
const selectedCourse = ref('')
const students = ref<Student[]>([])
const rows = ref<AttendanceRow[]>([])
const sessions = ref<Session[]>([])
const reportStudents = ref<ReportStudent[]>([])
const totals = ref<Record<string, number>>({})

const activeTab = ref<Tab>('register')
const selectedSession = ref('')
const sessionTitle = ref('')
const sessionDate = ref(new Date().toLocaleDateString('en-CA'))
const startDate = ref('')
const endDate = ref('')

const loading = ref(false)
const loadingStudents = ref(false)
const saving = ref(false)
const error = ref('')

const canManage = computed(() => Boolean(
    userResource.data?.is_instructor ||
    userResource.data?.is_moderator ||
    userResource.data?.is_system_manager ||
    userResource.data?.is_administrator
))

function unwrap<T>(result: any): T {
    return (result?.data ?? result?.message ?? result) as T
}

function getError(err: any, fallback: string) {
    return err?.messages?.[0] || err?.message || fallback
}

function emptyRows(list: Student[]): AttendanceRow[] {
    return list.map((student) => ({
        student: student.name,
        student_name: student.full_name || student.name,
        status: 'Ausente',
        remarks: '',
    }))
}

async function loadCourses() {
    loading.value = true
    error.value = ''

    try {
        const result = await call(
            'lms.lms.attendance_api.get_attendance_courses',
        )
        courses.value = unwrap<Course[]>(result) || []

        if (courses.value.length && !selectedCourse.value) {
            selectedCourse.value = courses.value[0].name
        }
    } catch (err: any) {
        error.value = getError(err, 'No se pudieron cargar los cursos.')
        toast.error(error.value)
    } finally {
        loading.value = false
    }
}

async function loadStudents() {
    if (!selectedCourse.value) {
        students.value = []
        rows.value = []
        return
    }

    loadingStudents.value = true

    try {
        const result = await call(
            'lms.lms.attendance_api.get_course_students',
            { course: selectedCourse.value },
        )
        students.value = unwrap<Student[]>(result) || []
        rows.value = emptyRows(students.value)
    } catch (err: any) {
        toast.error(getError(err, 'No se pudieron cargar los estudiantes.'))
    } finally {
        loadingStudents.value = false
    }
}

async function loadSessions() {
    if (!selectedCourse.value) return

    loading.value = true

    try {
        const result = await call(
            'lms.lms.attendance_api.get_attendance_sessions',
            {
                course: selectedCourse.value,
                start_date: startDate.value || undefined,
                end_date: endDate.value || undefined,
            },
        )
        sessions.value = unwrap<Session[]>(result) || []
    } catch (err: any) {
        toast.error(getError(err, 'No se pudo cargar el historial.'))
    } finally {
        loading.value = false
    }
}

async function loadReport() {
    if (!selectedCourse.value) return

    loading.value = true

    try {
        const result = await call(
            'lms.lms.attendance_api.get_attendance_report',
            {
                course: selectedCourse.value,
                start_date: startDate.value || undefined,
                end_date: endDate.value || undefined,
            },
        )
        const report = unwrap<any>(result)
        reportStudents.value = report?.students || []
        totals.value = report?.totals || {}
    } catch (err: any) {
        toast.error(getError(err, 'No se pudo cargar el reporte.'))
    } finally {
        loading.value = false
    }
}

async function createSession() {
    if (!selectedCourse.value || !sessionTitle.value.trim() || !sessionDate.value) {
        toast.error('Completa el curso, título y fecha.')
        return
    }

    if (startDate.value && endDate.value && startDate.value > endDate.value) {
        toast.error('La fecha inicial no puede ser posterior a la final.')
        return
    }

    if (!rows.value.length) {
        toast.error('El curso no tiene estudiantes matriculados.')
        return
    }

    saving.value = true

    try {
        const result = await call(
            'lms.lms.attendance_api.create_attendance_session',
            {
                course: selectedCourse.value,
                session_title: sessionTitle.value.trim(),
                session_date: sessionDate.value,
                records: rows.value.map((row) => ({
                    student: row.student,
                    status: row.status,
                    remarks: row.remarks || '',
                })),
            },
        )

        const created = unwrap<any>(result)
        toast.success('La sesión de asistencia fue creada.')
        sessionTitle.value = ''
        selectedSession.value = created?.name || ''
        await loadSessions()
        await loadReport()
        activeTab.value = 'history'
    } catch (err: any) {
        toast.error(getError(err, 'No se pudo crear la sesión.'))
    } finally {
        saving.value = false
    }
}

async function openSession(name: string) {
    loadingStudents.value = true

    try {
        const result = await call(
            'lms.lms.attendance_api.get_attendance_session',
            { session: name },
        )
        const detail = unwrap<any>(result)

        selectedSession.value = name
        sessionTitle.value = detail.session_title
        sessionDate.value = detail.session_date
        rows.value = (detail.records || []).map((row: any) => ({
            student: row.student,
            student_name: row.student_name,
            status: row.status as Status,
            remarks: row.remarks || '',
        }))
        activeTab.value = 'register'
    } catch (err: any) {
        toast.error(getError(err, 'No se pudo abrir la sesión.'))
    } finally {
        loadingStudents.value = false
    }
}

async function saveSessionChanges() {
    if (!selectedSession.value) return

    saving.value = true

    try {
        await call(
            'lms.lms.attendance_api.update_attendance_records',
            {
                session: selectedSession.value,
                records: rows.value.map((row) => ({
                    student: row.student,
                    status: row.status,
                    remarks: row.remarks || '',
                })),
            },
        )

        toast.success('La asistencia fue actualizada.')
        selectedSession.value = ''
        sessionTitle.value = ''
        await loadStudents()
        await loadSessions()
        await loadReport()
        activeTab.value = 'history'
    } catch (err: any) {
        toast.error(getError(err, 'No se pudo actualizar la asistencia.'))
    } finally {
        saving.value = false
    }
}

function cancelEdit() {
    selectedSession.value = ''
    sessionTitle.value = ''
    loadStudents()
}

function formatPercentage(value: number | null) {
    return value === null || value === undefined
        ? '—'
        : `${Number(value).toFixed(2)}%`
}

watch(selectedCourse, async () => {
    selectedSession.value = ''
    sessionTitle.value = ''
    await loadStudents()
    await loadSessions()
    await loadReport()
})

onMounted(async () => {
    try {
        await userResource.promise
    } catch {
        return
    }

    if (!canManage.value) {
        error.value = 'No tienes permisos para administrar asistencias.'
        return
    }

    await loadCourses()
})
</script>

<template>
    <main class="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <header class="mb-8">
            <h1 class="text-2xl font-bold text-ink-gray-9">
                Control de asistencia
            </h1>
            <p class="mt-1 text-sm text-ink-gray-6">
                Registra, consulta y analiza la asistencia de tus estudiantes.
            </p>
        </header>

        <section
            v-if="!canManage"
            class="rounded-7 border border-outline-red-2 bg-surface-red-1 p-6 text-ink-red-7"
        >
            <h2 class="font-semibold">Acceso no autorizado</h2>
            <p class="mt-1 text-sm">
                Necesitas permisos para administrar asistencias.
            </p>
        </section>

        <template v-else>
            <section class="mb-6 rounded-7 border bg-surface-base p-5 shadow-sm">
                <label class="mb-2 block text-sm font-medium text-ink-gray-7">
                    Curso
                </label>
                <select
                    v-model="selectedCourse"
                    class="w-full rounded-6 border border-outline-gray-3 bg-surface-base px-3 py-2.5 text-sm"
                    :disabled="loading || !courses.length"
                >
                    <option value="" disabled>Selecciona un curso</option>
                    <option
                        v-for="course in courses"
                        :key="course.name"
                        :value="course.name"
                    >
                        {{ course.title }}
                    </option>
                </select>
                <p v-if="!loading && !courses.length" class="mt-2 text-sm text-ink-gray-6">
                    No hay cursos disponibles para administrar.
                </p>
            </section>

            <nav class="mb-6 flex flex-wrap gap-2 border-b border-outline-gray-2">
                <button
                    v-for="tab in tabs"
                    :key="tab.id"
                    type="button"
                    class="border-b-2 px-4 py-3 text-sm font-medium"
                    :class="activeTab === tab.id
                        ? 'border-outline-blue-5 text-ink-blue-5'
                        : 'border-transparent text-ink-gray-6 hover:text-ink-gray-9'"
                    @click="activeTab = tab.id"
                >
                    {{ tab.label }}
                </button>
            </nav>

            <section
                v-if="activeTab === 'register'"
                class="rounded-7 border bg-surface-base p-5 shadow-sm"
            >
                <div class="mb-5 flex flex-wrap items-center justify-between gap-3">
                    <div>
                        <h2 class="text-lg font-semibold text-ink-gray-9">
                            {{ selectedSession ? 'Editar sesión' : 'Nueva sesión' }}
                        </h2>
                        <p class="mt-1 text-sm text-ink-gray-6">
                            Selecciona el estado correspondiente a cada estudiante.
                        </p>
                    </div>
                    <button
                        v-if="selectedSession"
                        type="button"
                        class="rounded-6 border px-3 py-2 text-sm"
                        @click="cancelEdit"
                    >
                        Cancelar edición
                    </button>
                </div>

                <div class="mb-6 grid gap-4 sm:grid-cols-2">
                    <label class="text-sm font-medium text-ink-gray-7">
                        Título de la sesión
                        <input
                            v-model="sessionTitle"
                            type="text"
                            maxlength="140"
                            placeholder="Ej. Clase 01 - Introducción"
                            class="mt-2 w-full rounded-6 border border-outline-gray-3 bg-surface-base px-3 py-2.5"
                        />
                    </label>
                    <label class="text-sm font-medium text-ink-gray-7">
                        Fecha
                        <input
                            v-model="sessionDate"
                            type="date"
                            class="mt-2 w-full rounded-6 border border-outline-gray-3 bg-surface-base px-3 py-2.5"
                        />
                    </label>
                </div>

                <div v-if="loadingStudents" class="p-8 text-center text-sm text-ink-gray-6">
                    Cargando estudiantes...
                </div>

                <div v-else-if="!rows.length" class="rounded-6 bg-surface-gray-1 p-6 text-center text-sm text-ink-gray-6">
                    Selecciona un curso con estudiantes matriculados.
                </div>

                <div v-else class="overflow-x-auto">
                    <table class="w-full min-w-[650px] text-left text-sm">
                        <thead class="border-b bg-surface-gray-1 text-ink-gray-6">
                            <tr>
                                <th class="px-3 py-3">Estudiante</th>
                                <th class="px-3 py-3">Estado</th>
                                <th class="px-3 py-3">Observaciones</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y">
                            <tr v-for="row in rows" :key="row.student">
                                <td class="px-3 py-3">
                                    <p class="font-medium text-ink-gray-9">
                                        {{ row.student_name }}
                                    </p>
                                    <p class="text-xs text-ink-gray-6">
                                        {{ row.student }}
                                    </p>
                                </td>
                                <td class="px-3 py-3">
                                    <select
                                        v-model="row.status"
                                        class="w-full rounded-5 border border-outline-gray-3 bg-surface-base px-2 py-2"
                                    >
                                        <option
                                            v-for="status in statuses"
                                            :key="status"
                                            :value="status"
                                        >
                                            {{ status }}
                                        </option>
                                    </select>
                                </td>
                                <td class="px-3 py-3">
                                    <input
                                        v-model="row.remarks"
                                        type="text"
                                        maxlength="500"
                                        placeholder="Opcional"
                                        class="w-full rounded-5 border border-outline-gray-3 bg-surface-base px-2 py-2"
                                    />
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>

                <div class="mt-5 flex justify-end">
                    <button
                        type="button"
                        class="rounded-6 bg-surface-blue-5 px-5 py-2.5 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50"
                        :disabled="saving || loadingStudents || !rows.length"
                        @click="selectedSession ? saveSessionChanges() : createSession()"
                    >
                        {{ saving ? 'Guardando...' : selectedSession ? 'Guardar cambios' : 'Crear sesión' }}
                    </button>
                </div>
            </section>

            <section
                v-else-if="activeTab === 'history'"
                class="rounded-7 border bg-surface-base p-5 shadow-sm"
            >
                <h2 class="mb-4 text-lg font-semibold text-ink-gray-9">
                    Historial de sesiones
                </h2>

                <div class="mb-5 grid gap-3 sm:grid-cols-3">
                    <label class="text-sm text-ink-gray-7">
                        Desde
                        <input
                            v-model="startDate"
                            type="date"
                            class="mt-1 w-full rounded-6 border border-outline-gray-3 bg-surface-base px-3 py-2"
                        />
                    </label>
                    <label class="text-sm text-ink-gray-7">
                        Hasta
                        <input
                            v-model="endDate"
                            type="date"
                            class="mt-1 w-full rounded-6 border border-outline-gray-3 bg-surface-base px-3 py-2"
                        />
                    </label>
                    <div class="flex items-end">
                        <button
                            type="button"
                            class="w-full rounded-6 border px-4 py-2 text-sm font-medium hover:bg-surface-gray-1"
                            :disabled="loading || (startDate && endDate && startDate > endDate)"
                            @click="loadSessions"
                        >
                            Filtrar sesiones
                        </button>
                    </div>
                </div>

                <div v-if="loading" class="p-8 text-center text-sm text-ink-gray-6">
                    Cargando historial...
                </div>
                <div v-else-if="!sessions.length" class="rounded-6 bg-surface-gray-1 p-8 text-center text-sm text-ink-gray-6">
                    No hay sesiones en el período seleccionado.
                </div>
                <div v-else class="divide-y">
                    <article
                        v-for="session in sessions"
                        :key="session.name"
                        class="flex flex-wrap items-center justify-between gap-3 py-4"
                    >
                        <div>
                            <h3 class="font-medium text-ink-gray-9">
                                {{ session.session_title }}
                            </h3>
                            <p class="mt-1 text-sm text-ink-gray-6">
                                {{ session.session_date }} · {{ session.record_count || 0 }} registros
                            </p>
                        </div>
                        <button
                            type="button"
                            class="rounded-6 border px-3 py-2 text-sm font-medium hover:bg-surface-gray-1"
                            @click="openSession(session.name)"
                        >
                            Ver y editar
                        </button>
                    </article>
                </div>
            </section>

            <section
                v-else
                class="rounded-7 border bg-surface-base p-5 shadow-sm"
            >
                <div class="mb-5 flex flex-wrap items-center justify-between gap-3">
                    <div>
                        <h2 class="text-lg font-semibold text-ink-gray-9">
                            Reporte de asistencia
                        </h2>
                        <p class="mt-1 text-sm text-ink-gray-6">
                            Tardanza equivale a media asistencia. Justificado no reduce el porcentaje.
                        </p>
                    </div>
                    <button
                        type="button"
                        class="rounded-6 border px-4 py-2 text-sm"
                        :disabled="loading || (startDate && endDate && startDate > endDate)"
                        @click="loadReport"
                    >
                        Actualizar reporte
                    </button>
                </div>

                <div class="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
                    <div
                        v-for="status in statuses"
                        :key="status"
                        class="rounded-6 bg-surface-gray-1 p-4"
                    >
                        <p class="text-xs text-ink-gray-6">{{ status }}</p>
                        <p class="mt-1 text-2xl font-semibold text-ink-gray-9">
                            {{ totals[status] || 0 }}
                        </p>
                    </div>
                </div>

                <div class="mb-5 grid gap-3 sm:grid-cols-3">
                    <label class="text-sm text-ink-gray-7">
                        Desde
                        <input
                            v-model="startDate"
                            type="date"
                            class="mt-1 w-full rounded-6 border border-outline-gray-3 bg-surface-base px-3 py-2"
                        />
                    </label>
                    <label class="text-sm text-ink-gray-7">
                        Hasta
                        <input
                            v-model="endDate"
                            type="date"
                            class="mt-1 w-full rounded-6 border border-outline-gray-3 bg-surface-base px-3 py-2"
                        />
                    </label>
                    <div class="flex items-end">
                        <button
                            type="button"
                            class="w-full rounded-6 border px-4 py-2 text-sm"
                            :disabled="loading || (startDate && endDate && startDate > endDate)"
                            @click="loadReport"
                        >
                            Aplicar fechas
                        </button>
                    </div>
                </div>

                <div class="overflow-x-auto">
                    <table class="w-full min-w-[700px] text-left text-sm">
                        <thead class="border-b bg-surface-gray-1 text-ink-gray-6">
                            <tr>
                                <th class="px-3 py-3">Estudiante</th>
                                <th class="px-3 py-3">Presente</th>
                                <th class="px-3 py-3">Tardanza</th>
                                <th class="px-3 py-3">Ausente</th>
                                <th class="px-3 py-3">Justificado</th>
                                <th class="px-3 py-3">Porcentaje</th>
                            </tr>
                        </thead>
                        <tbody class="divide-y">
                            <tr v-for="student in reportStudents" :key="student.student">
                                <td class="px-3 py-3 font-medium text-ink-gray-9">
                                    {{ student.student_name }}
                                </td>
                                <td class="px-3 py-3">{{ student.Presente }}</td>
                                <td class="px-3 py-3">{{ student.Tardanza }}</td>
                                <td class="px-3 py-3">{{ student.Ausente }}</td>
                                <td class="px-3 py-3">{{ student.Justificado }}</td>
                                <td class="px-3 py-3 font-semibold">
                                    {{ formatPercentage(student.percentage) }}
                                </td>
                            </tr>
                            <tr v-if="!reportStudents.length">
                                <td colspan="6" class="px-3 py-8 text-center text-ink-gray-6">
                                    No hay estudiantes ni registros para este curso.
                                </td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>
        </template>
    </main>
</template>
