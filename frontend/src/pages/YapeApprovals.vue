<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { call, toast } from 'frappe-ui'
import { usersStore } from '@/stores/user'
import { safeUrl } from '@/utils/safeUrl'

interface YapePayment {
    name: string
    member: string
    billing_name?: string
    payment_for_document_type?: string
    payment_for_document?: string
    amount: number
    currency: string
    yape_operation_number: string
    payment_receipt: string
    payment_submitted_on?: string
    creation?: string
}

const { userResource } = usersStore()

const canReview = computed(() => Boolean(
    userResource.data?.is_moderator ||
    userResource.data?.is_system_manager ||
    userResource.data?.is_administrator
))

const payments = ref<YapePayment[]>([])
const loading = ref(false)
const error = ref('')
const start = ref(0)
const pageLength = 50
const hasMore = ref(false)
const processingPayment = ref('')
const rejectingPayment = ref<YapePayment | null>(null)
const rejectionReason = ref('')
const rejecting = ref(false)

async function loadPayments() {
    if (!canReview.value) return

    loading.value = true
    error.value = ''

    try {
        const result = await call(
            'lms.lms.yape.get_pending_yape_payments',
            {
                start: start.value,
                page_length: pageLength,
            },
        )

        payments.value = result?.data || []
        hasMore.value = Boolean(result?.pagination?.has_more)
    } catch (err: any) {
        error.value =
            err?.messages?.[0] ||
            err?.message ||
            'No se pudieron cargar los pagos pendientes.'
        toast.error(error.value)
    } finally {
        loading.value = false
    }
}

async function approvePayment(payment: YapePayment) {
    const confirmed = window.confirm(
        `¿Confirmas la aprobación del pago ${payment.name}? Esta acción también procesará la matrícula.`,
    )

    if (!confirmed) return

    processingPayment.value = payment.name

    try {
        const result = await call(
            'lms.lms.yape.approve_yape_payment',
            { payment_name: payment.name },
        )

        toast.success(
            result?.message || 'El pago fue aprobado correctamente.',
        )

        await loadPayments()
    } catch (err: any) {
        toast.error(
            err?.messages?.[0] ||
            err?.message ||
            'No se pudo aprobar el pago.',
        )
    } finally {
        processingPayment.value = ''
    }
}

function openRejectDialog(payment: YapePayment) {
    rejectingPayment.value = payment
    rejectionReason.value = ''
}

function closeRejectDialog() {
    if (rejecting.value) return
    rejectingPayment.value = null
    rejectionReason.value = ''
}

async function rejectPayment() {
    const payment = rejectingPayment.value
    const reason = rejectionReason.value.trim()

    if (!payment || !reason) {
        toast.error('Debes indicar el motivo del rechazo.')
        return
    }

    rejecting.value = true
    processingPayment.value = payment.name

    try {
        const result = await call(
            'lms.lms.yape.reject_yape_payment',
            {
                payment_name: payment.name,
                reason,
            },
        )

        toast.success(result?.message || 'El pago fue rechazado.')

        rejectingPayment.value = null
        rejectionReason.value = ''

        await loadPayments()
    } catch (err: any) {
        toast.error(
            err?.messages?.[0] ||
            err?.message ||
            'No se pudo rechazar el pago.',
        )
    } finally {
        rejecting.value = false
        processingPayment.value = ''
    }
}

function previousPage() {
    if (start.value === 0 || loading.value) return
    start.value = Math.max(0, start.value - pageLength)
    loadPayments()
}

function nextPage() {
    if (!hasMore.value || loading.value) return
    start.value += pageLength
    loadPayments()
}

function formatAmount(payment: YapePayment) {
    try {
        return new Intl.NumberFormat('es-PE', {
            style: 'currency',
            currency: payment.currency || 'PEN',
        }).format(Number(payment.amount || 0))
    } catch {
        return `${payment.currency || 'PEN'} ${Number(payment.amount || 0).toFixed(2)}`
    }
}

function formatDate(value?: string) {
    if (!value) return 'No disponible'

    const date = new Date(value.replace(' ', 'T'))

    if (Number.isNaN(date.getTime())) return value

    return new Intl.DateTimeFormat('es-PE', {
        dateStyle: 'medium',
        timeStyle: 'short',
    }).format(date)
}

onMounted(async () => {
    try {
        await userResource.promise
    } catch {
        return
    }

    if (canReview.value) {
        await loadPayments()
    }
})

watch(canReview, async (allowed, previous) => {
    if (allowed && !previous) {
        start.value = 0
        await loadPayments()
    }

    if (!allowed) {
        payments.value = []
        hasMore.value = false
    }
})
</script>

<template>
    <main class="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <header class="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
                <h1 class="text-2xl font-bold text-ink-gray-9">
                    Revisión de pagos Yape
                </h1>
                <p class="mt-1 text-sm text-ink-gray-6">
                    Verifica los comprobantes y administra las solicitudes de pago.
                </p>
            </div>

            <button
                type="button"
                class="rounded-6 border border-outline-gray-3 px-4 py-2 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2 disabled:opacity-50"
                :disabled="loading"
                @click="loadPayments"
            >
                {{ loading ? 'Actualizando...' : 'Actualizar listado' }}
            </button>
        </header>

        <section
            v-if="!canReview"
            class="rounded-7 border border-outline-red-2 bg-surface-red-1 p-6 text-ink-red-7"
        >
            <h2 class="font-semibold">Acceso no autorizado</h2>
            <p class="mt-1 text-sm">
                Necesitas permisos de Moderador o Administrador para revisar estos pagos.
            </p>
        </section>

        <template v-else>
            <section class="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div class="rounded-7 border bg-surface-base p-5 shadow-sm">
                    <p class="text-sm text-ink-gray-6">Pagos pendientes en esta página</p>
                    <p class="mt-2 text-3xl font-bold text-ink-gray-9">
                        {{ payments.length }}
                    </p>
                </div>

                <div class="rounded-7 border bg-surface-base p-5 shadow-sm">
                    <p class="text-sm text-ink-gray-6">Estado del listado</p>
                    <p class="mt-2 text-lg font-semibold text-ink-amber-5">
                        Pendientes de revisión
                    </p>
                </div>
            </section>

            <div
                v-if="error"
                class="mb-5 rounded-6 border border-outline-red-2 bg-surface-red-1 p-4 text-sm text-ink-red-7"
            >
                {{ error }}
            </div>

            <section class="overflow-hidden rounded-7 border bg-surface-base shadow-sm">
                <div class="border-b px-5 py-4">
                    <h2 class="font-semibold text-ink-gray-9">
                        Solicitudes recibidas
                    </h2>
                    <p class="mt-1 text-sm text-ink-gray-6">
                        Los pagos se muestran desde el más antiguo enviado.
                    </p>
                </div>

                <div v-if="loading && !payments.length" class="p-10 text-center text-ink-gray-6">
                    Cargando pagos pendientes...
                </div>

                <div
                    v-else-if="!payments.length"
                    class="p-10 text-center"
                >
                    <h3 class="font-semibold text-ink-gray-8">
                        No hay pagos pendientes
                    </h3>
                    <p class="mt-2 text-sm text-ink-gray-6">
                        Cuando un alumno envíe su comprobante, aparecerá aquí.
                    </p>
                </div>

                <div v-else class="divide-y">
                    <article
                        v-for="payment in payments"
                        :key="payment.name"
                        class="p-5"
                    >
                        <div class="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
                            <div class="min-w-0 flex-1">
                                <div class="flex flex-wrap items-center gap-2">
                                    <h3 class="font-semibold text-ink-gray-9">
                                        {{ payment.billing_name || payment.member }}
                                    </h3>
                                    <span class="rounded-full bg-surface-amber-2 px-2.5 py-1 text-xs font-medium text-ink-amber-5">
                                        Pendiente
                                    </span>
                                </div>

                                <dl class="mt-4 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
                                    <div>
                                        <dt class="text-ink-gray-6">Código de pago</dt>
                                        <dd class="mt-1 font-medium text-ink-gray-9">
                                            {{ payment.name }}
                                        </dd>
                                    </div>

                                    <div>
                                        <dt class="text-ink-gray-6">Alumno</dt>
                                        <dd class="mt-1 text-ink-gray-9">
                                            {{ payment.member }}
                                        </dd>
                                    </div>

                                    <div>
                                        <dt class="text-ink-gray-6">Curso o documento</dt>
                                        <dd class="mt-1 text-ink-gray-9">
                                            {{ payment.payment_for_document || 'No especificado' }}
                                        </dd>
                                    </div>

                                    <div>
                                        <dt class="text-ink-gray-6">Importe</dt>
                                        <dd class="mt-1 font-semibold text-ink-gray-9">
                                            {{ formatAmount(payment) }}
                                        </dd>
                                    </div>

                                    <div>
                                        <dt class="text-ink-gray-6">Número de operación</dt>
                                        <dd class="mt-1 font-medium text-ink-gray-9">
                                            {{ payment.yape_operation_number }}
                                        </dd>
                                    </div>

                                    <div>
                                        <dt class="text-ink-gray-6">Fecha de envío</dt>
                                        <dd class="mt-1 text-ink-gray-9">
                                            {{ formatDate(payment.payment_submitted_on || payment.creation) }}
                                        </dd>
                                    </div>
                                </dl>

                                <a
                                    v-if="payment.payment_receipt"
                                    :href="safeUrl(payment.payment_receipt)"
                                    v-external
                                    class="mt-4 inline-flex items-center gap-2 text-sm font-medium text-ink-blue-5 underline hover:underline"
                                >
                                    Ver comprobante de pago
                                </a>
                                <p v-else class="mt-4 text-sm text-ink-red-5">
                                    No se encontró la ruta del comprobante.
                                </p>
                            </div>

                            <div class="flex shrink-0 flex-col gap-2 sm:flex-row lg:w-36 lg:flex-col">
                                <button
                                    type="button"
                                    class="rounded-6 bg-surface-green-2 px-4 py-2.5 text-sm font-semibold text-ink-green-8 hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
                                    :disabled="Boolean(processingPayment)"
                                    @click="approvePayment(payment)"
                                >
                                    {{ processingPayment === payment.name ? 'Procesando...' : 'Aprobar pago' }}
                                </button>

                                <button
                                    type="button"
                                    class="rounded-6 border border-outline-red-3 px-4 py-2.5 text-sm font-semibold text-ink-red-7 hover:bg-surface-red-1 disabled:cursor-not-allowed disabled:opacity-50"
                                    :disabled="Boolean(processingPayment)"
                                    @click="openRejectDialog(payment)"
                                >
                                    Rechazar
                                </button>
                            </div>
                        </div>
                    </article>
                </div>

                <footer class="flex items-center justify-between border-t px-5 py-4">
                    <span class="text-sm text-ink-gray-6">
                        Mostrando {{ payments.length }} pagos
                    </span>

                    <div class="flex gap-2">
                        <button
                            type="button"
                            class="rounded-6 border px-3 py-2 text-sm disabled:opacity-40"
                            :disabled="start === 0 || loading"
                            @click="previousPage"
                        >
                            Anterior
                        </button>
                        <button
                            type="button"
                            class="rounded-6 border px-3 py-2 text-sm disabled:opacity-40"
                            :disabled="!hasMore || loading"
                            @click="nextPage"
                        >
                            Siguiente
                        </button>
                    </div>
                </footer>
            </section>
        </template>

        <div
            v-if="rejectingPayment"
            class="fixed inset-0 z-50 flex items-center justify-center bg-black-overlay-200 dark:bg-black-overlay-700 p-4"
            @click.self="closeRejectDialog"
        >
            <section
                class="w-full max-w-lg rounded-7 bg-surface-base p-6 shadow-xl"
                role="dialog"
                aria-modal="true"
                aria-labelledby="reject-title"
            >
                <h2 id="reject-title" class="text-lg font-bold text-ink-gray-9">
                    Rechazar pago Yape
                </h2>

                <p class="mt-2 text-sm text-ink-gray-6">
                    Pago: {{ rejectingPayment.name }}
                </p>

                <form class="mt-5 space-y-4" @submit.prevent="rejectPayment">
                    <div>
                        <label
                            for="rejection-reason"
                            class="mb-2 block text-sm font-medium text-ink-gray-7"
                        >
                            Motivo del rechazo
                        </label>
                        <textarea
                            id="rejection-reason"
                            v-model="rejectionReason"
                            rows="4"
                            maxlength="1000"
                            required
                            class="w-full rounded-6 border border-outline-gray-3 p-3 text-sm focus:border-outline-gray-4 focus:outline-none"
                            placeholder="Explica por qué no se puede validar el pago..."
                        />
                    </div>

                    <div class="flex justify-end gap-3">
                        <button
                            type="button"
                            class="rounded-6 border px-4 py-2 text-sm font-medium text-ink-gray-7"
                            :disabled="rejecting"
                            @click="closeRejectDialog"
                        >
                            Cancelar
                        </button>

                        <button
                            type="submit"
                            class="rounded-6 bg-surface-red-2 px-4 py-2 text-sm font-semibold text-ink-red-7 hover:opacity-90 disabled:opacity-50"
                            :disabled="rejecting || !rejectionReason.trim()"
                        >
                            {{ rejecting ? 'Rechazando...' : 'Confirmar rechazo' }}
                        </button>
                    </div>
                </form>
            </section>
        </div>
    </main>
</template>
