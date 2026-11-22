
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
const approvingPayment = ref<YapePayment | null>(null)
const showApproveDialog = ref(false)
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

function approvePayment(payment: YapePayment) {
    if (processingPayment.value) return

    approvingPayment.value = payment
    showApproveDialog.value = true
}

function closeApproveDialog() {
    if (processingPayment.value) return

    showApproveDialog.value = false
    approvingPayment.value = null
}

async function confirmApprovePayment() {
    const payment = approvingPayment.value

    if (!payment || processingPayment.value) return

    processingPayment.value = payment.name

    try {
        const result = await call(
            'lms.lms.yape.approve_yape_payment',
            { payment_name: payment.name },
        )

        toast.success(
            result?.message || 'El pago fue aprobado correctamente.',
        )

        showApproveDialog.value = false
        approvingPayment.value = null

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
    <main class="yape-approvals mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <!-- Encabezado -->
        <header class="page-header">
            <div class="min-w-0">
                <span class="page-eyebrow">GESTIÓN DE PAGOS</span>
                <h1>Revisión de pagos Yape</h1>
                <p>
                    Verifica los comprobantes y administra las solicitudes de pago.
                </p>
            </div>

            <button
                type="button"
                class="refresh-button"
                :disabled="loading"
                @click="loadPayments"
            >
                <span class="refresh-icon" aria-hidden="true">⟳</span>
                {{ loading ? 'Actualizando...' : 'Actualizar listado' }}
            </button>
        </header>

        <!-- Acceso no autorizado -->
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
            <!-- Estadísticas -->
            <section class="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div class="stat-card">
                    <div>
                        <p class="stat-label">Pagos pendientes en esta página</p>
                        <p class="stat-number">{{ payments.length }}</p>
                    </div>
                    <div class="stat-symbol blue-symbol" aria-hidden="true">
                        <span>S/</span>
                    </div>
                </div>

                <div class="stat-card">
                    <div>
                        <p class="stat-label">Estado del listado</p>
                        <p class="stat-status">
                            <span class="status-indicator"></span>
                            Pendientes de revisión
                        </p>
                    </div>
                    <div class="stat-symbol blue-symbol" aria-hidden="true">
                        <span>✓</span>
                    </div>
                </div>
            </section>

            <!-- Error -->
            <div
                v-if="error"
                class="mb-5 rounded-6 border border-outline-red-2 bg-surface-red-1 p-4 text-sm text-ink-red-7"
            >
                {{ error }}
            </div>

            <!-- Panel de solicitudes -->
            <section class="requests-panel">
                <div class="requests-header">
                    <div>
                        <span class="section-eyebrow">BANDEJA DE ENTRADA</span>
                        <h2>Solicitudes recibidas</h2>
                        <p>
                            Los pagos se muestran desde el más antiguo enviado.
                        </p>
                    </div>
                    <span class="requests-count">
                        {{ payments.length }} {{ payments.length === 1 ? 'pago' : 'pagos' }}
                    </span>
                </div>

                <!-- Cargando -->
                <div
                    v-if="loading && !payments.length"
                    class="empty-state"
                >
                    <div class="loading-icon" aria-hidden="true">⟳</div>
                    <h3>Cargando pagos pendientes...</h3>
                </div>

                <!-- Estado vacío -->
                <div
                    v-else-if="!payments.length"
                    class="empty-state"
                >
                    <div class="empty-illustration" aria-hidden="true">
                        <svg
                            viewBox="0 0 100 90"
                            fill="none"
                            xmlns="http://www.w3.org/2000/svg"
                        >
                            <circle cx="77" cy="16" r="13" fill="var(--surface-blue-1)" />
                            <path
                                d="M77 9V16L81 19"
                                stroke="var(--ink-blue-7)"
                                stroke-width="2"
                                stroke-linecap="round"
                            />
                            <path
                                d="M15 29L43 14C46 12 49 13 51 16L59 29"
                                fill="var(--surface-blue-2)"
                                stroke="var(--ink-gray-9)"
                                stroke-width="2"
                                stroke-linejoin="round"
                            />
                            <path
                                d="M15 29L43 22L57 29"
                                fill="var(--surface-blue-4)"
                                stroke="var(--ink-gray-9)"
                                stroke-width="2"
                                stroke-linejoin="round"
                            />
                            <rect
                                x="13"
                                y="27"
                                width="59"
                                height="48"
                                rx="7"
                                fill="var(--surface-gray-1)"
                                stroke="var(--ink-gray-9)"
                                stroke-width="2"
                            />
                            <path
                                d="M65 43H77C80 43 82 45 82 48V55C82 58 80 60 77 60H65C60 60 57 56 57 52C57 47 60 43 65 43Z"
                                fill="var(--ink-blue-7)"
                                stroke="var(--ink-gray-9)"
                                stroke-width="2"
                            />
                            <circle cx="69" cy="51.5" r="2" fill="white" />
                            <path
                                d="M22 34H49"
                                stroke="var(--outline-gray-2)"
                                stroke-width="2"
                                stroke-linecap="round"
                            />
                        </svg>
                    </div>

                    <h3>No hay pagos pendientes</h3>
                    <p>
                        Cuando un alumno envíe su comprobante, aparecerá aquí.
                    </p>
                </div>

                <!-- Lista de pagos -->
                <div v-else class="payment-list">
                    <article
                        v-for="payment in payments"
                        :key="payment.name"
                        class="payment-card"
                    >
                        <!-- Cabecera de la solicitud -->
                        <div class="payment-top">
                            <div class="payment-person">
                                <div class="person-avatar" aria-hidden="true">
                                    {{ (payment.billing_name || payment.member || 'A').charAt(0).toUpperCase() }}
                                </div>
                                <div class="min-w-0">
                                    <div class="person-heading">
                                        <h3>
                                            {{ payment.billing_name || payment.member }}
                                        </h3>
                                        <span class="payment-badge">
                                            <span class="badge-dot"></span>
                                            Pendiente
                                        </span>
                                    </div>
                                    <p class="payment-code">
                                        Código: {{ payment.name }}
                                    </p>
                                </div>
                            </div>

                            <div class="payment-amount">
                                <span>IMPORTE</span>
                                <strong>{{ formatAmount(payment) }}</strong>
                            </div>
                        </div>

                        <!-- Curso o documento -->
                        <div class="course-block">
                            <span class="detail-label">CURSO O DOCUMENTO</span>
                            <h4>
                                {{ payment.payment_for_document || 'No especificado' }}
                            </h4>
                        </div>

                        <!-- Datos del pago -->
                        <dl class="payment-details">
                            <div class="detail-item">
                                <dt>Alumno</dt>
                                <dd>{{ payment.member }}</dd>
                            </div>

                            <div class="detail-item">
                                <dt>Número de operación</dt>
                                <dd>{{ payment.yape_operation_number }}</dd>
                            </div>

                            <div class="detail-item">
                                <dt>Fecha de envío</dt>
                                <dd>
                                    {{ formatDate(payment.payment_submitted_on || payment.creation) }}
                                </dd>
                            </div>
                        </dl>

                        <!-- Comprobante -->
                        <div class="receipt-section">
                            <a
                                v-if="payment.payment_receipt"
                                :href="safeUrl(payment.payment_receipt)"
                                v-external
                                class="receipt-button"
                            >
                                <span class="receipt-icon" aria-hidden="true">▤</span>
                                Ver comprobante de pago
                                <span class="receipt-arrow" aria-hidden="true">↗</span>
                            </a>

                            <p v-else class="receipt-missing">
                                No se encontró la ruta del comprobante.
                            </p>
                        </div>

                        <!-- Acciones -->
                        <div class="payment-actions">
                            <button
                                type="button"
                                class="approve-button"
                                :disabled="Boolean(processingPayment)"
                                @click="approvePayment(payment)"
                            >
                                <span aria-hidden="true">✓</span>
                                {{ processingPayment === payment.name ? 'Procesando...' : 'Aprobar pago' }}
                            </button>

                            <button
                                type="button"
                                class="reject-button"
                                :disabled="Boolean(processingPayment)"
                                @click="openRejectDialog(payment)"
                            >
                                Rechazar
                            </button>
                        </div>
                    </article>
                </div>

                <!-- Paginación -->
                <footer class="pagination-footer">
                    <span class="pagination-info">
                        Mostrando <strong>{{ payments.length }}</strong>
                        {{ payments.length === 1 ? 'pago' : 'pagos' }}
                    </span>

                    <div class="pagination-actions">
                        <button
                            type="button"
                            class="pagination-button"
                            :disabled="start === 0 || loading"
                            @click="previousPage"
                        >
                            <span aria-hidden="true">‹</span>
                            Anterior
                        </button>

                        <button
                            type="button"
                            class="pagination-button pagination-next"
                            :disabled="!hasMore || loading"
                            @click="nextPage"
                        >
                            Siguiente
                            <span aria-hidden="true">›</span>
                        </button>
                    </div>
                </footer>
            </section>
        </template>

        <!-- Modal moderno de confirmación de aprobación -->
        <div
            v-if="showApproveDialog && approvingPayment"
            class="approval-overlay"
            @click.self="closeApproveDialog"
        >
            <section
                class="approval-dialog"
                role="dialog"
                aria-modal="true"
                aria-labelledby="approval-title"
                aria-describedby="approval-description"
            >
                <button
                    type="button"
                    class="approval-close"
                    aria-label="Cerrar"
                    :disabled="Boolean(processingPayment)"
                    @click="closeApproveDialog"
                >
                    ×
                </button>

                <div class="approval-icon" aria-hidden="true">
                    <svg
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        stroke-width="1.8"
                        stroke-linecap="round"
                        stroke-linejoin="round"
                    >
                        <path d="M12 3L20 7V12C20 16.5 16.8 20 12 21C7.2 20 4 16.5 4 12V7L12 3Z" />
                        <path d="M8.5 12L11 14.5L15.8 9.5" />
                    </svg>
                </div>

                <span class="approval-eyebrow">CONFIRMACIÓN DE PAGO</span>
                <h2 id="approval-title">¿Aprobar este pago?</h2>
                <p id="approval-description" class="approval-description">
                    Estás a punto de aprobar el comprobante de pago. Esta acción también procesará la matrícula del alumno.
                </p>

                <div class="approval-summary">
                    <div class="approval-summary-top">
                        <div class="approval-student">
                            <span class="summary-label">ALUMNO</span>
                            <strong>{{ approvingPayment.billing_name || approvingPayment.member }}</strong>
                        </div>
                        <span class="approval-status">
                            <span></span>
                            Pendiente
                        </span>
                    </div>

                    <div class="approval-summary-bottom">
                        <div>
                            <span class="summary-label">CÓDIGO DE PAGO</span>
                            <strong>{{ approvingPayment.name }}</strong>
                        </div>
                        <div class="summary-amount">
                            <span class="summary-label">IMPORTE</span>
                            <strong>{{ formatAmount(approvingPayment) }}</strong>
                        </div>
                    </div>
                </div>

                <div class="approval-warning">
                    <span aria-hidden="true">ⓘ</span>
                    <p>Verifica que el comprobante y el número de operación sean correctos antes de continuar.</p>
                </div>

                <div class="approval-actions">
                    <button
                        type="button"
                        class="approval-cancel"
                        :disabled="Boolean(processingPayment)"
                        @click="closeApproveDialog"
                    >
                        Cancelar
                    </button>
                    <button
                        type="button"
                        class="approval-confirm"
                        :disabled="Boolean(processingPayment)"
                        @click="confirmApprovePayment"
                    >
                        <span v-if="processingPayment" class="approval-spinner" aria-hidden="true"></span>
                        <span v-else aria-hidden="true">✓</span>
                        {{ processingPayment ? 'Procesando...' : 'Sí, aprobar pago' }}
                    </button>
                </div>
            </section>
        </div>

        <!-- Modal de rechazo -->
        <div
            v-if="rejectingPayment"
            class="fixed inset-0 z-50 flex items-center justify-center bg-black-overlay-200 p-4 dark:bg-black-overlay-700"
            @click.self="closeRejectDialog"
        >
            <section
                class="reject-dialog w-full max-w-lg rounded-7 bg-surface-base p-6 shadow-xl"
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
                            class="cancel-button rounded-6 border px-4 py-2 text-sm font-medium text-ink-gray-7"
                            :disabled="rejecting"
                            @click="closeRejectDialog"
                        >
                            Cancelar
                        </button>

                        <button
                            type="submit"
                            class="confirm-reject-button rounded-6 px-4 py-2 text-sm font-semibold disabled:opacity-50"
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

<style scoped>
/* =========================================
   YAPE APPROVALS - REFINAMIENTO VISUAL AZUL
========================================= */

.yape-approvals {
    --yape-primary: var(--surface-blue-7);
    --yape-primary-dark: var(--surface-blue-8);
    --yape-blue: var(--ink-blue-7);
    --yape-border: #C8D6E5;
    --yape-text: #172B43;
    --yape-muted: #52657A;

    color: var(--yape-text);
}

/* Encabezado */

.yape-approvals .page-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.5rem;
    margin-bottom: 2rem;
}

.yape-approvals .page-eyebrow,
.yape-approvals .section-eyebrow {
    display: block;
    margin-bottom: 0.4rem;
    color: var(--yape-primary-dark);
    font-size: 0.68rem;
    font-weight: 750;
    letter-spacing: 0.11em;
}

.yape-approvals .page-header h1 {
    color: var(--yape-primary-dark);
    font-size: 1.75rem;
    font-weight: 850;
    letter-spacing: -0.04em;
    line-height: 1.2;
}

.yape-approvals .page-header p {
    margin-top: 0.5rem;
    color: var(--ink-gray-5);
    font-size: 0.95rem;
    line-height: 1.5;
}

.yape-approvals .refresh-button {
    display: inline-flex;
    min-height: 44px;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    gap: 0.6rem;
    padding: 0.7rem 1.1rem;
    border: 1px solid #0878D1;
    border-radius: 12px;
    background: #0878D1;
    color: #FFFFFF;
    font-size: 0.875rem;
    font-weight: 700;
    transition: background 0.2s ease, transform 0.2s ease;
}

.yape-approvals .refresh-button:hover:not(:disabled) {
    border-color: #0563B2;
    background: #0563B2;
    transform: translateY(-1px);
}

.yape-approvals .refresh-button:disabled {
    cursor: not-allowed;
    opacity: 0.55;
}

.yape-approvals .refresh-icon {
    font-size: 1.3rem;
    line-height: 1;
}

/* Estadísticas */

.yape-approvals .stat-card {
    display: flex;
    min-height: 112px;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 1.4rem 1.5rem;
    border: 1px solid #D2DEEA;
    border-radius: 17px;
    background: #FFFFFF;
    box-shadow: 0 8px 24px var(--surface-alpha-gray-3);
    transition: box-shadow 0.2s ease, transform 0.2s ease;
}

.yape-approvals .stat-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px var(--surface-alpha-gray-3);
}

.yape-approvals .stat-label {
    color: var(--ink-gray-5);
    font-size: 0.85rem;
    font-weight: 500;
}

.yape-approvals .stat-number {
    margin-top: 0.35rem;
    color: var(--yape-blue);
    font-size: 2rem;
    font-weight: 800;
    line-height: 1.1;
}

.yape-approvals .stat-status {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    margin-top: 0.6rem;
    color: var(--ink-gray-9);
    font-size: 1rem;
    font-weight: 700;
}

.yape-approvals .status-indicator {
    width: 10px;
    height: 10px;
    flex: 0 0 10px;
    border-radius: 50%;
    background: var(--yape-primary);
    box-shadow: 0 0 0 4px var(--surface-blue-1);
}

.yape-approvals .stat-symbol {
    display: flex;
    width: 44px;
    height: 44px;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    border-radius: 13px;
    font-size: 1.25rem;
    font-weight: 800;
}

.yape-approvals .blue-symbol {
    background: var(--surface-blue-1);
    color: var(--ink-blue-8);
}

/* Panel de solicitudes */

.yape-approvals .requests-panel {
    overflow: hidden;
    border: 1px solid #C8D6E5;
    border-radius: 20px;
    background: #F0F6FD;
    box-shadow: 0 12px 32px var(--surface-alpha-gray-3);
}

.yape-approvals .requests-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 1.4rem 1.6rem;
    border-bottom: 1px solid #D5E0EC;
    background: #F0F6FD;
}

.yape-approvals .requests-header h2 {
    color: var(--ink-gray-9);
    font-size: 1.08rem;
    font-weight: 800;
    letter-spacing: -0.02em;
}

.yape-approvals .requests-header p {
    margin-top: 0.35rem;
    color: var(--yape-muted);
    font-size: 0.875rem;
}

.yape-approvals .requests-count {
    flex-shrink: 0;
    padding: 0.35rem 0.7rem;
    border: 1px solid var(--outline-blue-2);
    border-radius: 999px;
    background: var(--surface-blue-1);
    color: var(--ink-blue-8);
    font-size: 0.75rem;
    font-weight: 700;
}

/* Carga y estado vacío */

.yape-approvals .empty-state {
    display: flex;
    min-height: 220px;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 2rem 1rem;
    text-align: center;
}

.yape-approvals .empty-illustration {
    width: 100px;
    height: 90px;
    margin-bottom: 0.6rem;
}

.yape-approvals .empty-illustration svg {
    display: block;
    width: 100%;
    height: 100%;
}

.yape-approvals .empty-state h3 {
    margin-top: 0.25rem;
    color: var(--ink-gray-9);
    font-size: 1rem;
    font-weight: 750;
}

.yape-approvals .empty-state p {
    margin-top: 0.4rem;
    color: var(--yape-muted);
    font-size: 0.875rem;
}

.yape-approvals .loading-icon {
    color: var(--yape-primary);
    font-size: 2.2rem;
    animation: yape-spin 1s linear infinite;
}

@keyframes yape-spin {
    to {
        transform: rotate(360deg);
    }
}

/* Lista y tarjetas individuales */

.yape-approvals .payment-list {
    display: flex;
    flex-direction: column;
}

.yape-approvals .payment-card {
    padding: 1.75rem;
    border-bottom: 1px solid #D5E0EC;
    background: #F0F6FD;
    transition: none;
}

.yape-approvals .payment-card:last-child {
    border-bottom: 0;
}

.yape-approvals .payment-card:hover {
    background: #F0F6FD;
}

.yape-approvals .payment-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1.5rem;
    padding-bottom: 1.2rem;
    border-bottom: 1px solid var(--outline-gray-1);
}

.yape-approvals .payment-person {
    display: flex;
    min-width: 0;
    align-items: center;
    gap: 0.85rem;
}

.yape-approvals .person-avatar {
    display: flex;
    width: 43px;
    height: 43px;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    border: 1px solid var(--outline-blue-2);
    border-radius: 13px;
    background: var(--surface-blue-1);
    color: var(--ink-blue-8);
    font-size: 1rem;
    font-weight: 800;
}

.yape-approvals .person-heading {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.65rem;
}

.yape-approvals .person-heading h3 {
    overflow-wrap: anywhere;
    color: var(--ink-gray-9);
    font-size: 1rem;
    font-weight: 800;
}

.yape-approvals .payment-code {
    margin-top: 0.25rem;
    color: var(--ink-gray-5);
    font-size: 0.78rem;
}

.yape-approvals .payment-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.3rem 0.65rem;
    border: 1px solid var(--outline-amber-2);
    border-radius: 999px;
    background: var(--surface-amber-1);
    color: var(--ink-amber-8);
    font-size: 0.7rem;
    font-weight: 750;
    white-space: nowrap;
}

.yape-approvals .badge-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--ink-amber-7);
}

.yape-approvals .payment-amount {
    display: flex;
    flex-shrink: 0;
    flex-direction: column;
    align-items: flex-end;
    gap: 0.2rem;
}

.yape-approvals .payment-amount span {
    color: var(--ink-gray-5);
    font-size: 0.65rem;
    font-weight: 750;
    letter-spacing: 0.1em;
}

.yape-approvals .payment-amount strong {
    color: var(--yape-primary-dark);
    font-size: 1.75rem;
    font-weight: 850;
    letter-spacing: -0.035em;
}

/* Curso o documento */

.yape-approvals .course-block {
    padding: 1.15rem 0 1rem;
}

.yape-approvals .detail-label {
    display: block;
    margin-bottom: 0.35rem;
    color: var(--ink-gray-5);
    font-size: 0.68rem;
    font-weight: 750;
    letter-spacing: 0.08em;
}

.yape-approvals .course-block h4 {
    color: var(--ink-gray-9);
    font-size: 1.08rem;
    font-weight: 750;
    line-height: 1.45;
    overflow-wrap: anywhere;
}

/* Detalles del pago */

.yape-approvals .payment-details {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1rem 2rem;
    padding: 1rem 0;
    border-top: 1px solid var(--outline-gray-1);
}

.yape-approvals .detail-item dt {
    margin-bottom: 0.3rem;
    color: #52657A;
    font-size: 0.8rem;
}

.yape-approvals .detail-item dd {
    color: var(--ink-gray-9);
    font-size: 0.9rem;
    font-weight: 600;
    line-height: 1.45;
    overflow-wrap: anywhere;
}

/* Comprobante */

.yape-approvals .receipt-section {
    padding-top: 0.5rem;
}

.yape-approvals .receipt-button {
    display: inline-flex;
    min-height: 48px;
    align-items: center;
    gap: 0.7rem;
    padding: 0.75rem 1.15rem;
    border: 1px solid #F2D58A;
    border-radius: 11px;
    background: #FFF3CD;
    color: #805B00;
    font-size: 0.9rem;
    font-weight: 750;
    text-decoration: none;
    transition: background 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    box-shadow: 0 4px 12px rgba(180, 135, 30, 0.10);
}

.yape-approvals .receipt-button:hover {
    border-color: #E8C66F;
    background: #FFE8A3;
    color: #704B00;
    transform: translateY(-2px);
    box-shadow: 0 7px 16px rgba(180, 135, 30, 0.16);
}

.yape-approvals .receipt-icon {
    font-size: 1.2rem;
    color: #805B00;
}

.yape-approvals .receipt-arrow {
    margin-left: 0.2rem;
    font-size: 1.1rem;
    color: #805B00;
    font-weight: 800;
}

.yape-approvals .receipt-missing {
    color: var(--ink-red-7);
    font-size: 0.85rem;
}

/* Acciones */

.yape-approvals .payment-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 0.65rem;
    margin-top: 1.2rem;
    padding-top: 1rem;
    border-top: 1px solid var(--outline-gray-1);
}

.yape-approvals .approve-button,
.yape-approvals .reject-button {
    display: inline-flex;
    min-height: 42px;
    align-items: center;
    justify-content: center;
    gap: 0.45rem;
    padding: 0.65rem 1.2rem;
    border-radius: 10px;
    font-size: 0.875rem;
    font-weight: 750;
    transition: background 0.2s ease, transform 0.2s ease;
}

.yape-approvals .approve-button {
    border: 1px solid var(--outline-blue-3);
    background: var(--surface-blue-7);
    color: var(--surface-base);
}

.yape-approvals .approve-button:hover:not(:disabled) {
    background: var(--surface-blue-8);
    transform: translateY(-1px);
}

.yape-approvals .reject-button {
    border: 1px solid #C62828;
    background: #DC3545;
    color: #FFFFFF;
}

.yape-approvals .reject-button:hover:not(:disabled) {
    background: #C62828;

    border-color: #C62828;

    color: #FFFFFF;

    transform: none;
}

.yape-approvals .approve-button:disabled,
.yape-approvals .reject-button:disabled {
    cursor: not-allowed;
    opacity: 0.5;
}

/* Paginación */

.yape-approvals .pagination-footer {
    display: flex;
    min-height: 70px;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 1rem 1.5rem;
    border-top: 1px solid #D5E0EC;
    background: #F0F6FD;
}

.yape-approvals .pagination-info {
    color: var(--ink-gray-5);
    font-size: 0.85rem;
}

.yape-approvals .pagination-info strong {
    color: var(--ink-gray-9);
}

.yape-approvals .pagination-actions {
    display: flex;
    gap: 0.55rem;
}

.yape-approvals .pagination-button {
    display: inline-flex;
    min-width: 100px;
    min-height: 40px;
    align-items: center;
    justify-content: center;
    gap: 0.4rem;
    padding: 0.55rem 0.85rem;
    border: 1px solid var(--outline-blue-2);
    border-radius: 10px;
    background: var(--surface-base);
    color: var(--ink-blue-8);
    font-size: 0.85rem;
    font-weight: 700;
    transition: background 0.2s ease, border-color 0.2s ease;
}

.yape-approvals .pagination-button span {
    font-size: 1.2rem;
    line-height: 0.8;
}

.yape-approvals .pagination-button:hover:not(:disabled) {
    border-color: var(--yape-primary);
    background: var(--surface-blue-1);
}

.yape-approvals .pagination-button.pagination-next {
    border-color: var(--yape-primary);
    background: var(--yape-primary);
    color: var(--surface-base);
}

.yape-approvals .pagination-button.pagination-next:hover:not(:disabled) {
    background: var(--yape-primary-dark);
}

.yape-approvals .pagination-button:disabled {
    cursor: not-allowed;
    opacity: 0.4;
}

/* Modal moderno de aprobación */

.yape-approvals .approval-overlay {
    position: fixed;
    inset: 0;
    z-index: 1000;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 1rem;
    background: var(--surface-alpha-gray-5);
    backdrop-filter: blur(6px);
    -webkit-backdrop-filter: blur(6px);
    animation: approval-fade-in 0.2s ease;
}

.yape-approvals .approval-dialog {
    position: relative;
    width: 100%;
    max-width: 460px;
    padding: 2rem;
    overflow: hidden;
    border: 1px solid var(--yape-border);
    border-radius: 22px;
    background: var(--surface-base);
    box-shadow: 0 24px 80px var(--surface-alpha-gray-5);
    animation: approval-enter 0.25s ease;
}

.yape-approvals .approval-close {
    position: absolute;
    top: 1rem;
    right: 1rem;
    display: flex;
    width: 34px;
    height: 34px;
    align-items: center;
    justify-content: center;
    border: 0;
    border-radius: 10px;
    background: var(--surface-gray-2);
    color: var(--ink-gray-6);
    font-size: 1.4rem;
    line-height: 1;
    transition: background 0.2s ease;
}

.yape-approvals .approval-close:hover:not(:disabled) {
    background: var(--surface-gray-3);
}

.yape-approvals .approval-icon {
    display: flex;
    width: 58px;
    height: 58px;
    align-items: center;
    justify-content: center;
    margin-bottom: 1.3rem;
    border: 1px solid var(--outline-blue-2);
    border-radius: 18px;
    background: var(--surface-blue-1);
    color: var(--ink-blue-8);
}

.yape-approvals .approval-icon svg {
    width: 29px;
    height: 29px;
}

.yape-approvals .approval-eyebrow {
    color: var(--yape-primary-dark);
    font-size: 0.68rem;
    font-weight: 800;
    letter-spacing: 0.12em;
}

.yape-approvals .approval-dialog h2 {
    margin-top: 0.45rem;
    color: var(--ink-gray-9);
    font-size: 1.55rem;
    font-weight: 800;
    letter-spacing: -0.04em;
}

.yape-approvals .approval-description {
    margin-top: 0.65rem;
    color: var(--ink-gray-5);
    font-size: 0.9rem;
    line-height: 1.6;
}

.yape-approvals .approval-summary {
    margin-top: 1.5rem;
    padding: 1rem;
    border: 1px solid var(--yape-border);
    border-radius: 14px;
    background: var(--surface-blue-1);
}

.yape-approvals .approval-summary-top,
.yape-approvals .approval-summary-bottom {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.8rem;
}

.yape-approvals .approval-summary-top {
    padding-bottom: 0.9rem;
    border-bottom: 1px solid var(--outline-gray-2);
}

.yape-approvals .approval-summary-bottom {
    padding-top: 0.9rem;
}

.yape-approvals .approval-summary-top > div,
.yape-approvals .approval-summary-bottom > div {
    display: flex;
    min-width: 0;
    flex-direction: column;
    gap: 0.3rem;
}

.yape-approvals .summary-label {
    color: var(--ink-gray-5);
    font-size: 0.65rem;
    font-weight: 800;
    letter-spacing: 0.08em;
}

.yape-approvals .approval-summary strong {
    overflow-wrap: anywhere;
    color: var(--ink-gray-9);
    font-size: 0.85rem;
    font-weight: 700;
}

.yape-approvals .approval-status {
    display: inline-flex;
    flex-shrink: 0;
    align-items: center;
    gap: 0.35rem;
    padding: 0.3rem 0.55rem;
    border-radius: 999px;
    background: var(--surface-amber-1);
    color: var(--ink-amber-8);
    font-size: 0.68rem;
    font-weight: 750;
}

.yape-approvals .approval-status span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--ink-amber-7);
}

.yape-approvals .approval-summary .summary-amount {
    align-items: flex-end;
}

.yape-approvals .approval-summary .summary-amount strong {
    color: var(--yape-primary-dark);
    font-size: 1.25rem;
    font-weight: 850;
}

.yape-approvals .approval-warning {
    display: flex;
    align-items: flex-start;
    gap: 0.55rem;
    margin-top: 1rem;
    padding: 0.8rem;
    border: 1px solid var(--outline-blue-2);
    border-radius: 11px;
    background: var(--surface-blue-1);
    color: var(--ink-blue-8);
    font-size: 0.78rem;
    line-height: 1.5;
}

.yape-approvals .approval-warning > span {
    flex-shrink: 0;
    font-size: 1rem;
    font-weight: 800;
}

.yape-approvals .approval-actions {
    display: flex;
    gap: 0.7rem;
    margin-top: 1.5rem;
}

.yape-approvals .approval-cancel,
.yape-approvals .approval-confirm {
    display: inline-flex;
    min-height: 46px;
    flex: 1;
    align-items: center;
    justify-content: center;
    gap: 0.5rem;
    padding: 0.7rem 0.8rem;
    border-radius: 11px;
    font-size: 0.84rem;
    font-weight: 750;
    transition: background 0.2s ease, transform 0.2s ease;
}

.yape-approvals .approval-cancel {
    border: 1px solid #DC3545;
    background: #DC3545;
    color: #FFFFFF;
    transition: background 0.2s ease, transform 0.2s ease;
}

.yape-approvals .approval-cancel:hover:not(:disabled) {
    background: #C62828;
    border-color: #C62828;
    color: #FFFFFF;
    transform: translateY(-1px);
}

.yape-approvals .approval-confirm {
    border: 1px solid var(--yape-primary);
    background: var(--yape-primary);
    color: var(--surface-base);
}

.yape-approvals .approval-confirm:hover:not(:disabled) {
    background: var(--yape-primary-dark);
    transform: translateY(-1px);
}

.yape-approvals .approval-confirm:disabled,
.yape-approvals .approval-cancel:disabled,
.yape-approvals .approval-close:disabled {
    cursor: not-allowed;
    opacity: 0.55;
}

.yape-approvals .approval-spinner {
    width: 15px;
    height: 15px;
    border: 2px solid currentColor;
    border-right-color: transparent;
    border-radius: 50%;
    animation: approval-spin 0.7s linear infinite;
}

@keyframes approval-fade-in {
    from { opacity: 0; }
    to { opacity: 1; }
}

@keyframes approval-enter {
    from { opacity: 0; transform: translateY(12px) scale(0.98); }
    to { opacity: 1; transform: translateY(0) scale(1); }
}

@keyframes approval-spin {
    to { transform: rotate(360deg); }
}

@media (max-width: 480px) {
    .yape-approvals .approval-dialog {
        padding: 1.4rem;
        border-radius: 18px;
    }

    .yape-approvals .approval-dialog h2 {
        font-size: 1.3rem;
    }

    .yape-approvals .approval-actions {
        flex-direction: column-reverse;
    }

    .yape-approvals .approval-cancel,
    .yape-approvals .approval-confirm {
        width: 100%;
        flex: auto;
    }
}

@media (prefers-reduced-motion: reduce) {
    .yape-approvals .approval-overlay,
    .yape-approvals .approval-dialog,
    .yape-approvals .approval-spinner {
        animation: none;
    }
}

/* Modal de rechazo */

.yape-approvals .reject-dialog {
    border: 1px solid var(--yape-border);
    border-radius: 18px;
    background: var(--surface-base);
    box-shadow: 0 20px 60px var(--surface-alpha-gray-5);
}

.yape-approvals .reject-dialog textarea {
    min-height: 110px;
    border: 1px solid var(--outline-gray-2);
    border-radius: 11px;
    background: var(--surface-base);
    color: var(--ink-gray-9);
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.yape-approvals .reject-dialog textarea:focus {
    border-color: var(--yape-primary);
    outline: none;
    box-shadow: 0 0 0 3px var(--surface-alpha-gray-3);
}

.yape-approvals .cancel-button {
    border-color: #DC3545;
    background: #DC3545;
    transition: background 0.2s ease, transform 0.2s ease;
    color: #FFFFFF;
}

.yape-approvals .cancel-button:hover:not(:disabled) {
    background: #C62828;
    border-color: #C62828;
    color: #FFFFFF;
    transform: translateY(-1px);
}

.yape-approvals .confirm-reject-button {
    background: var(--surface-red-7);
    color: var(--surface-base);
    transition: background 0.2s ease;
}

.yape-approvals .confirm-reject-button:hover:not(:disabled) {
    background: var(--surface-red-8);
}

/* Accesibilidad */

.yape-approvals button:focus-visible,
.yape-approvals a:focus-visible {
    outline: 3px solid var(--outline-gray-4);
    outline-offset: 2px;
}

.yape-approvals button:disabled {
    cursor: not-allowed;
}

/* Responsive */

@media (max-width: 640px) {
    .yape-approvals {
        padding-top: 1.25rem;
    }

    .yape-approvals .page-header {
        align-items: stretch;
        flex-direction: column;
        gap: 1rem;
    }

    .yape-approvals .page-header h1 {
        font-size: 1.4rem;
    }

    .yape-approvals .refresh-button {
        width: 100%;
    }

    .yape-approvals .stat-card {
        min-height: 95px;
        padding: 1.1rem;
    }

    .yape-approvals .requests-header {
        align-items: flex-start;
        padding: 1.1rem;
    }

    .yape-approvals .requests-header p {
        max-width: 240px;
    }

    .yape-approvals .payment-card {
        padding: 1.15rem;
    }

    .yape-approvals .payment-top {
        align-items: flex-start;
        flex-direction: column;
        gap: 1rem;
    }

    .yape-approvals .payment-amount {
        width: 100%;
        align-items: flex-start;
        padding: 0.8rem 0 0;
        border-top: 1px dashed var(--outline-gray-2);
    }

    .yape-approvals .payment-amount strong {
        font-size: 1.45rem;
    }

    .yape-approvals .payment-details {
        grid-template-columns: minmax(0, 1fr);
        gap: 0.85rem;
    }

    .yape-approvals .payment-actions {
        flex-direction: column;
    }

    .yape-approvals .approve-button,
    .yape-approvals .reject-button {
        width: 100%;
    }

    .yape-approvals .pagination-footer {
        align-items: stretch;
        flex-direction: column;
        padding: 1rem;
    }

    .yape-approvals .pagination-actions {
        display: flex;
        width: 100%;
    }

    .yape-approvals .pagination-button {
        flex: 1;
        min-width: 0;
    }

    .yape-approvals .requests-count {
        font-size: 0.68rem;
    }
}

/* =========================================
   MEJORAS DE CONTRASTE (fondo neutro, azul solo en acentos)
========================================= */

.yape-approvals .stat-card {
    border: 1px solid #E2E8F0;
    border-left: 4px solid #0878D1;
    background: #FFFFFF;
}

.yape-approvals .requests-panel {
    background: #F1F5F9;
    border-color: #E2E8F0;
}
.yape-approvals .requests-header {
    background: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
}
.yape-approvals .requests-header .section-eyebrow {
    color: #0878D1;
}
.yape-approvals .requests-header h2 {
    color: #0F172A;
}
.yape-approvals .requests-header p {
    color: #64748B;
}
.yape-approvals .requests-count {
    background: #0878D1;
    border-color: #0878D1;
    color: #FFFFFF;
}

.yape-approvals .payment-list {
    gap: 1.25rem;
    padding: 1.25rem;
}
.yape-approvals .payment-card {
    border: 1px solid #E2E8F0;
    border-left: 5px solid #F59E0B;
    border-radius: 16px;
    background: #FFFFFF;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
}
.yape-approvals .payment-card:last-child {
    border-bottom: 1px solid #E2E8F0;
}
.yape-approvals .payment-card:hover {
    background: #FFFFFF;
}

.yape-approvals .payment-amount strong {
    color: #0878D1;
}

.yape-approvals .course-block {
    margin: 1.1rem 0 0.25rem;
    padding: 0.9rem 1rem;
    border-left: 4px solid #0878D1;
    border-radius: 10px;
    background: #F1F5F9;
}

.yape-approvals .payment-details {
    margin-top: 0.75rem;
    padding: 1rem 1.1rem;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    background: #F8FAFC;
}
.yape-approvals .detail-item dt {
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: #64748B;
}
.yape-approvals .detail-item dd {
    color: #0F172A;
}

.yape-approvals .receipt-section {
    padding-top: 0.9rem;
}
.yape-approvals .receipt-button {
    border: 1.5px solid #CBD5E1;
    background: #FFFFFF;
    color: #0878D1;
    box-shadow: none;
}
.yape-approvals .receipt-button:hover {
    border-color: #0878D1;
    background: #F8FAFC;
    color: #0563B2;
    box-shadow: none;
}
.yape-approvals .receipt-icon,
.yape-approvals .receipt-arrow {
    color: #0878D1;
}

.yape-approvals .approve-button {
    border: 1px solid #0878D1;
    background: #0878D1;
    color: #FFFFFF;
}
.yape-approvals .approve-button:hover:not(:disabled) {
    background: #0563B2;
    border-color: #0563B2;
}
.yape-approvals .reject-button {
    border: 1.5px solid #DC3545;
    background: #FFFFFF;
    color: #C62828;
}
.yape-approvals .reject-button:hover:not(:disabled) {
    border-color: #C62828;
    background: #FEF2F2;
    color: #B91C1C;
}

.yape-approvals .pagination-footer {
    background: #FFFFFF;
    border-top: 1px solid #E2E8F0;
}

.yape-approvals .approval-confirm {
    border-color: #0878D1;
    background: #0878D1;
    color: #FFFFFF;
}
.yape-approvals .approval-confirm:hover:not(:disabled) {
    background: #0563B2;
}
.yape-approvals .approval-cancel,
.yape-approvals .cancel-button {
    border: 1px solid #CBD5E1;
    background: #FFFFFF;
    color: #334155;
}
.yape-approvals .approval-cancel:hover:not(:disabled),
.yape-approvals .cancel-button:hover:not(:disabled) {
    border-color: #94A3B8;
    background: #F1F5F9;
    color: #1E293B;
}

/* =========================================
   BOTONES ROJOS (Rechazar y Cancelar)
========================================= */

.yape-approvals .reject-button,
.yape-approvals .approval-cancel,
.yape-approvals .cancel-button {
    border: 1px solid #C62828;
    background: #DC3545;
    color: #FFFFFF;
    font-weight: 700;
    box-shadow: 0 4px 10px rgba(220, 53, 69, 0.25);
    transition: background 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
}

.yape-approvals .reject-button:hover:not(:disabled),
.yape-approvals .approval-cancel:hover:not(:disabled),
.yape-approvals .cancel-button:hover:not(:disabled) {
    border-color: #B71C1C;
    background: #C62828;
    color: #FFFFFF;
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(198, 40, 40, 0.35);
}

.yape-approvals .reject-button:active:not(:disabled),
.yape-approvals .approval-cancel:active:not(:disabled),
.yape-approvals .cancel-button:active:not(:disabled) {
    background: #B71C1C;
    transform: translateY(0);
    box-shadow: 0 2px 6px rgba(198, 40, 40, 0.3);
}

/* Botón principal de la tarjeta: misma sombra suave para equilibrar */
.yape-approvals .approve-button {
    box-shadow: 0 4px 10px rgba(8, 120, 209, 0.25);
}
.yape-approvals .approve-button:hover:not(:disabled) {
    box-shadow: 0 6px 14px rgba(5, 99, 178, 0.35);
}
</style>
