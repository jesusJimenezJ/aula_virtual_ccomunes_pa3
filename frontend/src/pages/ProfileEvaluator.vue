<template>
  <div class="space-y-6 py-4">
    <div class="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div class="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-4">
        <div>
          <h3 class="text-base font-semibold text-gray-900">Mi disponibilidad</h3>
          <p class="text-xs text-gray-500 mt-0.5">
            Las horas están expresadas en {{ timezone }} (GMT-5:00). Configura tus franjas semanales para clases en vivo y evaluaciones.
          </p>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            @click="addSlot"
            class="inline-flex items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-xs font-medium text-gray-700 hover:bg-gray-50"
          >
            + Agregar horario
          </button>
          <button
            type="button"
            @click="saveAvailability"
            :disabled="saving"
            class="inline-flex items-center gap-1.5 rounded-lg bg-gray-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-gray-800 disabled:opacity-50"
          >
            {{ saving ? 'Guardando...' : 'Guardar disponibilidad' }}
          </button>
        </div>
      </div>

      <div class="mt-4 overflow-x-auto">
        <table class="w-full text-left text-sm">
          <thead>
            <tr class="border-b border-gray-200 text-xs font-semibold uppercase text-gray-500">
              <th class="py-2.5 pr-4">Día</th>
              <th class="py-2.5 px-4">Hora de inicio</th>
              <th class="py-2.5 px-4">Hora de finalización</th>
              <th class="py-2.5 pl-4 text-right">Acción</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr v-for="(slot, idx) in slots" :key="idx">
              <td class="py-2.5 pr-4">
                <select
                  v-model="slot.day"
                  class="w-full rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-sm text-gray-800 focus:border-emerald-600 focus:outline-none"
                >
                  <option v-for="d in daysOfWeek" :key="d" :value="d">{{ d }}</option>
                </select>
              </td>
              <td class="py-2.5 px-4">
                <input
                  type="time"
                  v-model="slot.start_time"
                  class="rounded-lg border border-gray-300 px-3 py-1.5 text-sm text-gray-800 focus:border-emerald-600 focus:outline-none"
                />
              </td>
              <td class="py-2.5 px-4">
                <input
                  type="time"
                  v-model="slot.end_time"
                  class="rounded-lg border border-gray-300 px-3 py-1.5 text-sm text-gray-800 focus:border-emerald-600 focus:outline-none"
                />
              </td>
              <td class="py-2.5 pl-4 text-right">
                <button
                  type="button"
                  @click="removeSlot(idx)"
                  class="rounded-md px-2.5 py-1 text-xs font-medium text-red-600 hover:bg-red-50"
                >
                  Eliminar
                </button>
              </td>
            </tr>
            <tr v-if="slots.length === 0">
              <td colspan="4" class="py-6 text-center text-sm text-gray-500">
                No hay franjas horarias configuradas. Haz clic en <strong>+ Agregar horario</strong> para definir tus días y horas disponibles.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <h3 class="text-base font-semibold text-gray-900">No estoy disponible</h3>
      <p class="text-xs text-gray-500 mt-0.5">Bloquea un rango de fechas en el que no podrás atender sesiones ni evaluaciones.</p>

      <div class="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 max-w-xl">
        <div>
          <label class="block text-xs font-medium text-gray-700 mb-1">Desde</label>
          <input
            type="date"
            v-model="unavailableFrom"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800 focus:border-emerald-600 focus:outline-none"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-gray-700 mb-1">A</label>
          <input
            type="date"
            v-model="unavailableTo"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800 focus:border-emerald-600 focus:outline-none"
          />
        </div>
      </div>

      <div v-if="statusMsg" class="mt-4 rounded-lg bg-emerald-50 border border-emerald-200 px-3.5 py-2 text-xs font-medium text-emerald-800">
        {{ statusMsg }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { call } from 'frappe-ui'

const route = useRoute()
const timezone = ref(Intl.DateTimeFormat().resolvedOptions().timeZone || 'America/Lima')
const daysOfWeek = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
const slots = ref([])
const unavailableFrom = ref('')
const unavailableTo = ref('')
const saving = ref(false)
const statusMsg = ref('')

const storageKey = () => `ccomunes_availability_${route.params.username || 'Administrator'}`

onMounted(async () => {
  try {
    const saved = localStorage.getItem(storageKey())
    if (saved) {
      const parsed = JSON.parse(saved)
      slots.value = parsed.slots || []
      unavailableFrom.value = parsed.unavailableFrom || ''
      unavailableTo.value = parsed.unavailableTo || ''
    }
  } catch (e) {}
})

function addSlot() {
  slots.value.push({ day: 'Lunes', start_time: '09:00', end_time: '12:00' })
}

function removeSlot(idx) {
  slots.value.splice(idx, 1)
}

async function saveAvailability() {
  saving.value = true
  statusMsg.value = ''
  try {
    localStorage.setItem(
      storageKey(),
      JSON.stringify({
        slots: slots.value,
        unavailableFrom: unavailableFrom.value,
        unavailableTo: unavailableTo.value,
      })
    )
    statusMsg.value = 'Disponibilidad horaria guardada correctamente.'
  } finally {
    saving.value = false
  }
}
</script>
