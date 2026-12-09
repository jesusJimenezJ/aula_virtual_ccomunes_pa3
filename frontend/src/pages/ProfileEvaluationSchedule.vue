<template>
  <div class="space-y-6 py-4">
    <div class="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-4">
        <div>
          <h3 class="text-base font-semibold text-gray-900">Agenda Académica y Sesiones Programadas</h3>
          <p class="text-xs text-gray-500 mt-0.5">
            Cronograma de clases en vivo (Google Meet), sesiones de cursos matriculados o impartidos y evaluaciones pendientes.
          </p>
        </div>
        <button
          type="button"
          @click="loadSchedule"
          class="rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
        >
          Actualizar agenda
        </button>
      </div>

      <div v-if="loading" class="py-8 text-center text-sm text-gray-500">
        Cargando agenda académica...
      </div>

      <div v-else-if="items.length === 0" class="py-10 text-center">
        <p class="text-sm font-medium text-gray-700">No tienes sesiones ni evaluaciones programadas con fecha fija por el momento.</p>
        <p class="text-xs text-gray-500 mt-1">Cuando se programe una clase en vivo o entrega en tus cursos, aparecerá automáticamente aquí.</p>
      </div>

      <div v-else class="mt-4 divide-y divide-gray-100">
        <div
          v-for="(item, i) in items"
          :key="i"
          class="flex flex-wrap items-center justify-between gap-4 py-3.5"
        >
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <span class="inline-flex items-center rounded bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-700 border border-emerald-200">
                {{ item.type }}
              </span>
              <span class="text-xs text-gray-500">{{ item.dateLabel }}</span>
            </div>
            <p class="mt-1 text-sm font-semibold text-gray-900">{{ item.title }}</p>
            <p class="text-xs text-gray-500">{{ item.course }}</p>
          </div>
          <div class="flex items-center gap-2">
            <a
              v-if="item.meetUrl"
              :href="item.meetUrl"
              target="_blank"
              class="rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-800"
            >
              Unirse por Google Meet
            </a>
            <router-link
              v-if="item.courseSlug"
              :to="{ name: 'CourseDetail', params: { courseName: item.courseSlug } }"
              class="rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
            >
              Ir al curso
            </router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { call } from 'frappe-ui'

const loading = ref(true)
const items = ref([])

async function loadSchedule() {
  loading.value = true
  try {
    const res = []
    const liveClasses = await call('frappe.client.get_list', {
      doctype: 'LMS Live Class',
      fields: ['name', 'title', 'date', 'time', 'duration', 'meet_link', 'course'],
      order_by: 'date asc',
      limit_page_length: 20,
    }).catch(() => [])

    for (const lc of liveClasses || []) {
      res.push({
        type: 'Clase en vivo',
        title: lc.title || lc.name,
        course: lc.course || 'Curso Ccomunes',
        courseSlug: lc.course,
        dateLabel: [lc.date, lc.time].filter(Boolean).join(' · ') || 'Fecha por confirmar',
        meetUrl: lc.meet_link || '',
      })
    }

    const courses = await call('frappe.client.get_list', {
      doctype: 'LMS Course',
      fields: ['name', 'title', 'upcoming'],
      filters: { published: 1 },
      limit_page_length: 10,
    }).catch(() => [])

    for (const c of courses || []) {
      res.push({
        type: 'Curso activo',
        title: c.title || c.name,
        course: 'Acceso directo al contenido y cronograma',
        courseSlug: c.name,
        dateLabel: 'En curso',
        meetUrl: '',
      })
    }

    items.value = res
  } finally {
    loading.value = false
  }
}

onMounted(loadSchedule)
</script>
