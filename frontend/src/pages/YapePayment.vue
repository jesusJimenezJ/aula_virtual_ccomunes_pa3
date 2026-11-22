<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { createResource } from 'frappe-ui'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()

const paymentName = computed(() => String(route.params.paymentName || ''))
const activeTab = ref<'code' | 'qr'>('code')

const phoneNumber = ref('')
const approvalCode = ref('')
const verifying = ref(false)
const simulatingQr = ref(false)
const error = ref('')
const success = ref('')
const secondsLeft = ref(300)

let pollTimer: ReturnType<typeof setInterval> | null = null
let countdownTimer: ReturnType<typeof setInterval> | null = null

const payment = createResource({
    url: 'lms.lms.yape.get_yape_payment',
    params: {
        payment_name: paymentName.value,
    },
    auto: true,
    onSuccess(data) {
        if (data.payment_method !== 'Yape') {
            error.value = 'Este registro no corresponde a un pago Yape.'
            return
        }
        if (data.payment_status === 'Approved' || data.payment_received) {
            success.value = 'Pago aprobado. Redirigiendo a tu curso...'
            stopTimers()
        }
    },
    onError() {
        error.value = 'No se pudo cargar el pago. Verifica tu sesión.'
    },
})

const qrSession = createResource({
    url: 'lms.lms.yape.get_yape_qr_session',
    params: {
        payment_name: paymentName.value,
    },
    auto: true,
    onSuccess(data) {
        if (data?.expires_in) {
            secondsLeft.value = data.expires_in
        }
    },
})

const amount = computed(() => {
    const data = payment.data
    if (!data) return ''
    const value = data.amount_with_gst || data.amount || 0
    return `${data.currency || 'PEN'} ${Number(value).toFixed(2)}`
})

const status = computed(() => payment.data?.payment_status || 'Cargando')

const isPending = computed(() => {
    const data = payment.data
    return Boolean(
        data &&
        data.payment_method === 'Yape' &&
        data.payment_status === 'Pending' &&
        !data.payment_received
    )
})

const formattedCountdown = computed(() => {
    const mins = Math.floor(secondsLeft.value / 60)
    const secs = secondsLeft.value % 60
    return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
})

const isCodeFormValid = computed(() => {
    return /^9\d{8}$/.test(phoneNumber.value.trim()) && /^\d{6}$/.test(approvalCode.value.trim())
})

function onPhoneInput(event: Event) {
    const input = event.target as HTMLInputElement
    phoneNumber.value = input.value.replace(/\D/g, '').slice(0, 9)
}

function onCodeInput(event: Event) {
    const input = event.target as HTMLInputElement
    approvalCode.value = input.value.replace(/\D/g, '').slice(0, 6)
}

function handleApprovedRedirect(redirectTo?: string) {
    stopTimers()
    setTimeout(() => {
        if (redirectTo) {
            window.location.href = redirectTo
        } else {
            router.push('/courses')
        }
    }, 1500)
}

async function verifyByApprovalCode() {
    error.value = ''
    success.value = ''

    if (!isCodeFormValid.value) {
        error.value = 'Ingresa un celular Yape de 9 dígitos y el código de aprobación de 6 dígitos.'
        return
    }

    verifying.value = true
    try {
        const result = await createResource({
            url: 'lms.lms.yape.verify_yape_approval_code',
            params: {
                payment_name: paymentName.value,
                phone_number: phoneNumber.value.trim(),
                approval_code: approvalCode.value.trim(),
            },
        }).submit()

        success.value = result.message || '¡Pago verificado automáticamente! Matriculando...'
        await payment.reload()
        handleApprovedRedirect(result.redirect_to || payment.data?.redirect_to)
    } catch (e: any) {
        error.value = e?.messages?.[0] || e?.message || 'No se pudo validar el código de aprobación.'
    } finally {
        verifying.value = false
    }
}

async function simulateQrRead() {
    error.value = ''
    success.value = ''
    simulatingQr.value = true
    try {
        const result = await createResource({
            url: 'lms.lms.yape.simulate_yape_qr_scan',
            params: {
                payment_name: paymentName.value,
            },
        }).submit()

        success.value = result.message || 'Lectura de QR verificada automáticamente.'
        await payment.reload()
        handleApprovedRedirect(result.redirect_to || payment.data?.redirect_to)
    } catch (e: any) {
        error.value = e?.messages?.[0] || e?.message || 'No se pudo completar la lectura del QR.'
    } finally {
        simulatingQr.value = false
    }
}

async function pollPaymentStatus() {
    if (!isPending.value) return
    try {
        const res = await createResource({
            url: 'lms.lms.yape.check_yape_payment_status',
            params: { payment_name: paymentName.value },
        }).fetch()

        if (res?.payment_status === 'Approved' || res?.payment_received) {
            success.value = '¡Pago QR detectado y verificado automáticamente!'
            await payment.reload()
            handleApprovedRedirect(res.redirect_to)
        }
    } catch {
        // Ignorar errores transitorios de red durante el polling
    }
}

function startTimers() {
    pollTimer = setInterval(pollPaymentStatus, 3000)
    countdownTimer = setInterval(() => {
        if (secondsLeft.value > 0) {
            secondsLeft.value -= 1
        }
    }, 1000)
}

function stopTimers() {
    if (pollTimer) {
        clearInterval(pollTimer)
        pollTimer = null
    }
    if (countdownTimer) {
        clearInterval(countdownTimer)
        countdownTimer = null
    }
}

onMounted(() => {
    startTimers()
})

onBeforeUnmount(() => {
    stopTimers()
})
</script>

<template>
    <div class="mx-auto max-w-2xl px-4 py-10">
        <div class="overflow-hidden rounded-7 border bg-surface-base shadow-sm">
            <div class="bg-[#742284] px-6 py-5 text-white">
                <div class="flex items-center justify-between">
                    <div>
                        <span class="rounded bg-white/20 px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide">
                            Verificación Automática
                        </span>
                        <h1 class="mt-2 text-2xl font-bold">Pagar con Yape</h1>
                        <p class="mt-1 text-sm text-white/85">
                            Valida tu pago al instante con código de aprobación o escaneando el QR.
                        </p>
                    </div>
                    <div class="text-right">
                        <p class="text-xs uppercase text-white/75">Total a pagar</p>
                        <p class="text-2xl font-extrabold">{{ amount || 'PEN 0.00' }}</p>
                    </div>
                </div>
            </div>

            <div class="p-6">
                <div v-if="payment.loading" class="py-10 text-center text-ink-gray-6">
                    Cargando orden de pago...
                </div>

                <div v-else-if="payment.data" class="space-y-6">
                    <div class="flex flex-wrap items-center justify-between gap-2 rounded-6 bg-surface-gray-2 px-4 py-3 text-sm">
                        <div>
                            <span class="text-ink-gray-6">Orden: </span>
                            <span class="font-semibold">{{ paymentName }}</span>
                        </div>
                        <div>
                            <span class="text-ink-gray-6">Estado: </span>
                            <span
                                class="rounded px-2 py-0.5 text-xs font-semibold"
                                :class="
                                    status === 'Approved'
                                        ? 'bg-surface-green-1 text-ink-green-7'
                                        : 'bg-surface-amber-1 text-ink-amber-5'
                                "
                            >
                                {{ status === 'Approved' ? 'Verificado' : 'Pendiente de pago' }}
                            </span>
                        </div>
                    </div>

                    <div v-if="isPending" class="space-y-6">
                        <div class="grid grid-cols-2 gap-2 rounded-6 bg-surface-gray-2 p-1">
                            <button
                                type="button"
                                class="rounded-5 py-2.5 text-sm font-semibold transition"
                                :class="
                                    activeTab === 'code'
                                        ? 'bg-white text-[#742284] shadow-sm'
                                        : 'text-ink-gray-6 hover:text-ink-gray-9'
                                "
                                @click="activeTab = 'code'"
                            >
                                1. Celular + Código Yape
                            </button>
                            <button
                                type="button"
                                class="rounded-5 py-2.5 text-sm font-semibold transition"
                                :class="
                                    activeTab === 'qr'
                                        ? 'bg-white text-[#742284] shadow-sm'
                                        : 'text-ink-gray-6 hover:text-ink-gray-9'
                                "
                                @click="activeTab = 'qr'"
                            >
                                2. Escanear Código QR
                            </button>
                        </div>

                        <div v-if="activeTab === 'code'" class="space-y-4">
                            <div class="rounded-6 border border-purple-200 bg-purple-50/60 p-3.5 text-xs text-purple-950">
                                <strong>¿Cómo obtener tu código?</strong> Abre tu app <strong>Yape</strong> &rarr; Menú (&equiv;) &rarr; <strong>Código de aprobación</strong> y copia los 6 dígitos.
                            </div>

                            <div>
                                <label class="mb-1.5 block text-sm font-medium">
                                    Número de celular afiliado a Yape
                                </label>
                                <input
                                    :value="phoneNumber"
                                    type="tel"
                                    inputmode="numeric"
                                    maxlength="9"
                                    class="w-full rounded-6 border px-3.5 py-2.5 text-base tracking-wide focus:border-[#742284] focus:outline-none"
                                    placeholder="999 888 777"
                                    @input="onPhoneInput"
                                />
                            </div>

                            <div>
                                <label class="mb-1.5 block text-sm font-medium">
                                    Código de aprobación (6 dígitos)
                                </label>
                                <input
                                    :value="approvalCode"
                                    type="text"
                                    inputmode="numeric"
                                    maxlength="6"
                                    class="w-full rounded-6 border px-3.5 py-2.5 text-center font-mono text-2xl font-bold tracking-[0.45em] focus:border-[#742284] focus:outline-none"
                                    placeholder="000000"
                                    @input="onCodeInput"
                                />
                            </div>

                            <button
                                type="button"
                                class="w-full rounded-6 bg-[#742284] px-4 py-3 text-base font-semibold text-white transition hover:bg-[#5e1b6b] disabled:cursor-not-allowed disabled:opacity-50"
                                :disabled="verifying || !isCodeFormValid"
                                @click="verifyByApprovalCode"
                            >
                                {{ verifying ? 'Validando con Yape...' : `Validar y pagar ${amount}` }}
                            </button>
                        </div>

                        <div v-else class="space-y-4 text-center">
                            <div class="inline-flex items-center gap-2 rounded-full bg-amber-50 px-3 py-1 text-xs font-medium text-amber-800">
                                <span>Tiempo restante para escanear:</span>
                                <span class="font-mono font-bold">{{ formattedCountdown }}</span>
                            </div>

                            <div class="mx-auto flex w-fit flex-col items-center rounded-7 border-2 border-[#742284]/20 bg-white p-4 shadow-sm">
                                <img
                                    v-if="qrSession.data?.qr_image_url"
                                    :src="qrSession.data.qr_image_url"
                                    alt="Código QR dinámico Yape"
                                    class="h-60 w-60 object-contain"
                                />
                                <p class="mt-2 text-xs font-medium text-ink-gray-6">
                                    Escanea desde tu app Yape &bull; Monto exacto: <strong>{{ amount }}</strong>
                                </p>
                            </div>

                            <p class="text-xs text-ink-gray-6">
                                Esperando confirmación automática de lectura del QR...
                            </p>

                            <div v-if="qrSession.data?.is_sandbox" class="border-t pt-4">
                                <button
                                    type="button"
                                    class="w-full rounded-6 border border-[#742284] bg-purple-50 px-4 py-2.5 text-sm font-semibold text-[#742284] hover:bg-purple-100 disabled:opacity-50"
                                    :disabled="simulatingQr"
                                    @click="simulateQrRead"
                                >
                                    {{ simulatingQr ? 'Confirmando lectura QR...' : 'Simular lectura y pago QR (Modo Sandbox)' }}
                                </button>
                            </div>
                        </div>
                    </div>

                    <div v-else-if="status === 'Approved'" class="rounded-6 bg-surface-green-1 p-5 text-center text-ink-green-7">
                        <p class="text-lg font-bold">¡Pago verificado automáticamente!</p>
                        <p v-if="payment.data.yape_operation_number" class="mt-1 text-sm">
                            N° de operación: <strong>{{ payment.data.yape_operation_number }}</strong>
                        </p>
                        <p class="mt-2 text-xs">Tu matrícula ya está activa. Redirigiendo...</p>
                    </div>

                    <div v-else-if="status === 'Rejected'" class="rounded-6 bg-surface-red-1 p-4 text-ink-red-7">
                        Tu pago fue rechazado.
                        <p v-if="payment.data.payment_admin_notes" class="mt-1 text-sm">
                            Motivo: {{ payment.data.payment_admin_notes }}
                        </p>
                    </div>
                </div>

                <div v-if="error" class="mt-4 rounded-6 bg-surface-red-1 p-3 text-sm text-ink-red-7">
                    {{ error }}
                </div>
                <div v-if="success" class="mt-4 rounded-6 bg-surface-green-1 p-3 text-sm text-ink-green-7">
                    {{ success }}
                </div>
            </div>
        </div>
    </div>
</template>