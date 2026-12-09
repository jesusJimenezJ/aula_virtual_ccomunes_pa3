<template>
  <div class="min-h-screen bg-surface-gray-1 pb-12">
    <!-- Cabecera institucional -->
    <div class="bg-gradient-to-r from-[#0B2A4F] via-[#0A5DA8] to-[#0878D1] text-white shadow-md">
      <div class="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span class="inline-flex items-center gap-1.5 rounded-full border border-white/25 bg-white/15 px-3 py-1 text-xs font-semibold tracking-wide uppercase">
              Guía Operativa Oficial · Rol Docente y Soporte
            </span>
            <h1 class="mt-3 text-2xl font-extrabold sm:text-3xl">
              Manual de Uso de la Plataforma para Docentes
            </h1>
            <p class="mt-2 max-w-3xl text-sm text-slate-100 sm:text-base">
              Tutorial paso a paso para gestionar tus cursos, publicar sílabos y cronogramas, programar sesiones sincrónicas, evaluar con cuestionarios y controlar la asistencia en el Aula Virtual CCOMUNES.
            </p>
          </div>
          <div class="w-full sm:w-72">
            <input
              v-model="searchQuery"
              type="text"
              placeholder="Buscar tema (ej. sílabo, quiz, asistencia)..."
              class="w-full rounded-xl border border-white/30 bg-white/95 px-4 py-2.5 text-sm text-slate-900 placeholder-slate-500 shadow-sm focus:border-white focus:outline-none"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- Contenido principal -->
    <div class="mx-auto mt-8 max-w-6xl px-4 sm:px-6 lg:px-8">
      <!-- Índice rápido de módulos -->
      <div class="mb-6 flex flex-wrap gap-2">
        <button
          v-for="mod in filteredModules"
          :key="mod.id"
          type="button"
          class="rounded-full border border-blue-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#0B5CAD] shadow-sm transition hover:bg-blue-50"
          @click="scrollToSection(mod.id)"
        >
          {{ mod.badge }} · {{ mod.title }}
        </button>
      </div>

      <div v-if="filteredModules.length === 0" class="rounded-2xl border border-outline-gray-2 bg-white p-8 text-center shadow-sm">
        <p class="text-base font-semibold text-ink-gray-8">No se encontraron secciones para "{{ searchQuery }}".</p>
        <button
          type="button"
          class="mt-3 rounded-lg bg-[#0878D1] px-4 py-2 text-xs font-semibold text-white hover:bg-[#0A5DA8]"
          @click="searchQuery = ''"
        >
          Mostrar todo el manual
        </button>
      </div>

      <div class="space-y-6">
        <section
          v-for="mod in filteredModules"
          :id="mod.id"
          :key="mod.id"
          class="rounded-2xl border border-outline-gray-2 border-t-4 border-t-[#0878D1] bg-white p-6 shadow-sm"
        >
          <div class="flex flex-wrap items-center justify-between gap-2 border-b border-outline-gray-1 pb-4">
            <div>
              <span class="text-xs font-bold tracking-wider text-[#0878D1] uppercase">{{ mod.badge }}</span>
              <h2 class="mt-0.5 text-xl font-extrabold text-[#0F2744]">{{ mod.title }}</h2>
              <p class="mt-1 text-sm text-ink-gray-6">{{ mod.summary }}</p>
            </div>
            <span
              v-if="mod.adminOnly"
              class="rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800"
            >
              Solo Soporte / Administración
            </span>
          </div>

          <ol class="mt-5 space-y-3.5">
            <li
              v-for="(step, idx) in mod.steps"
              :key="idx"
              class="flex items-start gap-3.5 rounded-xl bg-slate-50/80 p-3.5"
            >
              <span class="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#0878D1] text-xs font-bold text-white">
                {{ idx + 1 }}
              </span>
              <div class="text-sm leading-relaxed text-ink-gray-8">
                <p class="font-semibold text-[#0F2744]">{{ step.heading }}</p>
                <p class="mt-0.5 text-ink-gray-7">{{ step.detail }}</p>
                <p
                  v-if="step.tip"
                  class="mt-1.5 rounded-lg border border-blue-100 bg-blue-50/70 px-3 py-1.5 text-xs text-[#0B5CAD]"
                >
                  <strong>Consejo operativo:</strong> {{ step.tip }}
                </p>
              </div>
            </li>
          </ol>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { usersStore } from '@/stores/user'

const { userResource } = usersStore()
const searchQuery = ref('')

const isSupportOrAdmin = computed(() =>
  Boolean(
    userResource.data?.is_moderator ||
      userResource.data?.is_system_manager ||
      userResource.data?.is_administrator
  )
)

const modules = [
  {
    id: 'mod-curso-documentos',
    badge: 'Módulo 1',
    title: 'Configuración del Curso, Sílabo y Cronograma PDF',
    summary: 'Prepara la ficha académica del curso y publica los documentos oficiales descargables para los estudiantes.',
    adminOnly: false,
    steps: [
      {
        heading: 'Ingresar al curso asignado',
        detail: 'Dirígete a Cursos en la barra lateral izquierda y selecciona el curso donde figuras como instructor.',
      },
      {
        heading: 'Revisar datos generales y estado de publicación',
        detail: 'En la pestaña Configuración verifica el título, descripción breve, categoría, precio (S/.) e imagen de portada. Activa el interruptor Publicado cuando el curso esté listo.',
      },
      {
        heading: 'Subir Sílabo y Cronograma oficial en PDF',
        detail: 'En la pestaña Resumen, baja hasta el bloque Material Académico — Sílabo y cronograma y haz clic en Agregar PDF dentro de cada tarjeta para cargar o reemplazar el documento correspondiente.',
        tip: 'Sube archivos exclusivamente en formato PDF para garantizar la vista previa y descarga directa en dispositivos móviles y escritorio.',
      },
    ],
  },
  {
    id: 'mod-sesiones-cronograma',
    badge: 'Módulo 2',
    title: 'Programación de Sesiones Sincrónicas y Grabaciones',
    summary: 'Actualiza la tabla Calendario y Cronograma del Curso visible en la portada de cada asignatura.',
    adminOnly: false,
    steps: [
      {
        heading: 'Abrir el Editor del curso',
        detail: 'Desde la vista del curso haz clic en la pestaña Editor del curso, expande el módulo o unidad y abre la lección correspondiente (por ejemplo, Sesión 1-1).',
      },
      {
        heading: 'Definir fecha, hora y enlace de videollamada',
        detail: 'Registra la fecha y hora de la sesión sincrónica y pega el enlace de Google Meet o Zoom. Esto reemplazará automáticamente el estado "Por programar" en la tabla principal.',
      },
      {
        heading: 'Publicar grabación y materiales de clase',
        detail: 'Al finalizar la clase en vivo, ingresa el enlace de la grabación y adjunta diapositivas o lecturas. El contador de materiales y el botón de grabación se actualizarán al instante para los alumnos.',
        tip: 'Si realizas cambios recientes y no los ves reflejados en el navegador, recarga la página con Ctrl + Shift + R.',
      },
    ],
  },
  {
    id: 'mod-cuestionarios',
    badge: 'Módulo 3',
    title: 'Creación y Gestión de Cuestionarios (Quizzes)',
    summary: 'Evalúa el aprendizaje mediante cuestionarios autocalificables integrados en cada unidad.',
    adminOnly: false,
    steps: [
      {
        heading: 'Acceder a Cuestionarios',
        detail: 'Ingresa desde el menú de navegación a Cuestionarios o crea una evaluación directamente dentro de una lección en el Editor del curso.',
      },
      {
        heading: 'Configurar reglas de evaluación',
        detail: 'Establece el título del cuestionario, el puntaje mínimo aprobatorio (%), el número máximo de intentos permitidos y el tiempo límite si corresponde.',
      },
      {
        heading: 'Agregar preguntas y revisar calificaciones',
        detail: 'Añade preguntas de opción múltiple o respuesta única marcando la alternativa correcta. Las notas obtenidas por los estudiantes se consolidan automáticamente en la pestaña Libreta de notas.',
      },
    ],
  },
  {
    id: 'mod-asistencia-seguimiento',
    badge: 'Módulo 4',
    title: 'Control de Asistencia y Seguimiento Académico',
    summary: 'Registra la participación por sesión y monitorea el avance de cada estudiante matriculado.',
    adminOnly: false,
    steps: [
      {
        heading: 'Abrir el módulo Control de asistencia',
        detail: 'Haz clic en tu perfil en la esquina inferior izquierda y selecciona Control de asistencia.',
      },
      {
        heading: 'Seleccionar curso y sesión',
        detail: 'Elige el curso activo, crea o selecciona la sesión de clase del día y marca el estado de cada estudiante (Presente, Tardanza o Ausente).',
      },
      {
        heading: 'Consultar progreso y libreta de notas',
        detail: 'Dentro de tu curso, utiliza las pestañas Panel y Libreta de notas para verificar el porcentaje de lecciones completadas y el rendimiento general del grupo.',
      },
    ],
  },
  {
    id: 'mod-soporte-yape',
    badge: 'Módulo 5',
    title: 'Validación de Pagos Yape y Soporte Operativo',
    summary: 'Procedimiento de auditoría de matrículas con pago Yape y administración de red local.',
    adminOnly: true,
    steps: [
      {
        heading: 'Revisar comprobantes en Revisión de pagos Yape',
        detail: 'Desde el menú de usuario (perfil inferior izquierdo), ingresa a Revisión de pagos Yape para consultar los pagos registrados por los estudiantes y su estado de validación automática.',
      },
      {
        heading: 'Aprobación manual ante incidencias de red',
        detail: 'Si un estudiante realizó el pago por Yape pero la notificación móvil sufrió demora de red, valida el código de operación contra el extracto Yape institucional y aprueba la matrícula.',
      },
      {
        heading: 'Activar puente de webhook en entorno local Windows + Docker',
        detail: 'Para pruebas o recepción local en servidor Windows, abre PowerShell como Administrador y ejecuta .\\docker\\start-yape-bridge.ps1 para enlazar el puerto 8080 hacia Docker.',
      },
    ],
  },
]

const filteredModules = computed(() => {
  const allowed = modules.filter((m) => !m.adminOnly || isSupportOrAdmin.value)
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return allowed
  return allowed.filter(
    (m) =>
      m.title.toLowerCase().includes(q) ||
      m.summary.toLowerCase().includes(q) ||
      m.steps.some(
        (s) =>
          s.heading.toLowerCase().includes(q) ||
          s.detail.toLowerCase().includes(q) ||
          (s.tip && s.tip.toLowerCase().includes(q))
      )
  )
})

function scrollToSection(id) {
  const el = document.getElementById(id)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}
</script>