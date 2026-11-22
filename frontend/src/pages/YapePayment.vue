<script setup lang="ts">
import { computed, ref } from 'vue'
import { createResource } from 'frappe-ui'
import { useRoute } from 'vue-router'
import Uploader from '@/components/Controls/Uploader.vue'
import { safeUrl } from '@/utils/safeUrl'

const route = useRoute()

const paymentName = computed(() => String(route.params.paymentName || ''))
const operationNumber = ref('')
const receiptUrl = ref('')
const sending = ref(false)
const error = ref('')
const success = ref('')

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
            error.value = 'Este pago ya fue aprobado.'
        }
    },
    onError() {
        error.value = 'No se pudo cargar el pago. Verifica tu sesión.'
    },
})


const amount = computed(() => {
    const data = payment.data
    if (!data) return ''
    const value = data.amount_with_gst || data.amount || 0
    return `${data.currency || 'PEN'} ${Number(value).toFixed(2)}`
})

const status = computed(() => payment.data?.payment_status || 'Cargando')

const statusLabels: Record<string, string> = {
    Pending: 'Pendiente',
    Submitted: 'Enviado',
    Approved: 'Aprobado',
    Rejected: 'Rechazado',
    Cargando: 'Cargando',
}
const statusLabel = computed(() => statusLabels[status.value] || status.value)

const canSubmitReceipt = computed(() => {
    const data = payment.data
    return Boolean(
        data &&
        data.payment_method === 'Yape' &&
        data.payment_status === 'Pending' &&
        !data.payment_received
    )
})


async function submitReceipt() {
    error.value = ''
    success.value = ''

    if (!canSubmitReceipt.value) {
        error.value = 'Este pago no está disponible para enviar un comprobante.'
        return
    }

    if (!operationNumber.value.trim()) {
        error.value = 'Ingresa el número de operación de Yape.'
        return
    }

    if (!receiptUrl.value) {
        error.value = 'Adjunta el comprobante de pago.'
        return
    }

    sending.value = true
    try {
        const result = await createResource({
            url: 'lms.lms.yape.submit_yape_receipt',
            params: {
                payment_name: paymentName.value,
                operation_number: operationNumber.value.trim(),
                receipt_url: receiptUrl.value,
            },
        }).submit()

        success.value = 'Comprobante enviado correctamente.'
        await payment.reload()
    } catch (e: any) {
        error.value = e?.messages?.[0] || e?.message || 'No se pudo enviar el comprobante.'
    } finally {
        sending.value = false
    }
}


</script>

<template>
    <div class="w-full bg-[#F8FBFF] px-4 py-5 md:py-6" style="background-color: #F8FBFF;">
        <div class="mx-auto max-w-2xl overflow-hidden rounded-2xl border border-[#DCE6F1] bg-white p-5 md:p-8">

            <!-- Encabezado -->
            <div class="mb-7 space-y-2">
                <h1 class="text-2xl font-semibold tracking-tight text-[#17324D] md:text-3xl">
                    Pago mediante Yape
                </h1>
                <p class="text-sm leading-6 text-[#64748B] md:text-base">
                    Realiza el pago y adjunta el comprobante para que sea verificado.
                </p>
            </div>

            <!-- Cargando -->
            <div
                v-if="payment.loading"
                class="rounded-xl border border-[#DCE6F1] bg-[#F8FBFF] py-10 text-center text-[#64748B]"
            >
                Cargando información del pago...
            </div>

            <div v-else-if="payment.data" class="space-y-8">

                <!-- Resumen del pago -->
                <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">

                    <div class="rounded-xl border border-[#DCE6F1] bg-[#F8FBFF] p-4">
                        <p class="mb-2 text-xs font-medium uppercase tracking-wide text-[#64748B]">
                            Código de pago
                        </p>
                        <p class="break-all text-sm font-semibold text-[#17324D]">
                            {{ paymentName }}
                        </p>
                    </div>

                    <div class="rounded-xl border border-[#DCE6F1] bg-[#F8FBFF] p-4">
                        <p class="mb-2 text-xs font-medium uppercase tracking-wide text-[#64748B]">
                            Importe
                        </p>
                        <p class="text-xl font-bold text-[#0D8CF0]">
                            {{ amount }}
                        </p>
                    </div>

                    <div class="rounded-xl border border-[#DCE6F1] bg-[#F8FBFF] p-4">
                        <p class="mb-2 text-xs font-medium uppercase tracking-wide text-[#64748B]">
                            Estado
                        </p>
                        <span class="inline-flex rounded-full border border-[#B9D8F7] bg-[#EAF3FF] px-3 py-1 text-sm font-semibold text-[#1769AA]">
                            {{ statusLabel }}
                        </span>
                    </div>

                </div>

                <!-- Código QR -->
                <div class="rounded-xl border border-[#DCE6F1] bg-white p-5 text-center md:p-6">
                    <div class="mb-5 space-y-1">
                        <h2 class="text-lg font-semibold text-[#17324D]">
                            1. Escanea el código QR
                        </h2>
                        <p class="text-sm text-[#64748B]">
                            Utiliza la aplicación Yape para realizar tu pago.
                        </p>
                    </div>

                    <div class="mx-auto flex max-w-xs justify-center rounded-xl bg-[#F8FBFF] p-4">
                        <img
                            :src="safeUrl('/assets/lms/images/PayYapeQR.jpeg')"
                            alt="Código QR para realizar el pago mediante Yape"
                            class="mx-auto max-h-56 w-auto object-contain"
                        />
                    </div>

                    <p class="mt-4 text-sm text-[#64748B]">
                        Verifica el importe antes de confirmar la operación.
                    </p>
                </div>

                <!-- Formulario de comprobante -->
                <div v-if="canSubmitReceipt" class="space-y-5">

                    <div class="space-y-2">
                        <div>
                            <h2 class="text-lg font-semibold text-[#17324D]">
                                2. Envía tu comprobante
                            </h2>
                            <p class="mt-1 text-sm text-[#64748B]">
                                Ingresa el número de operación y adjunta la constancia de pago.
                            </p>
                        </div>

                        <label class="block text-sm font-medium text-[#17324D]">
                            Número de operación
                        </label>

                        <input
                            v-model="operationNumber"
                            type="text"
                            class="w-full rounded-xl border border-[#C5D9F0] bg-[#F8FBFF] px-4 py-3 text-[#17324D] outline-none focus:border-[#0D8CF0] focus:ring-2 focus:ring-[#0D8CF0]/10"
                            placeholder="Ingresa el número de operación"
                        />
                    </div>

                    <div class="space-y-2">
                        <label class="block text-sm font-medium text-[#17324D]">
                            Comprobante de Yape
                        </label>

                        <div class="yape-uploader rounded-xl border border-dashed border-[#8FB5E3] bg-[#F8FBFF] p-4">
                            <Uploader
                                v-model="receiptUrl"
                                :private="true"
                                contain
                                button-class="!bg-[#0D8CF0] !text-white !border-[#0D8CF0] hover:!bg-[#0D8CF0] hover:!text-white !shadow-none"
                                remove-button-class="!bg-[#DC2626] !text-white !border-[#DC2626] hover:!bg-[#DC2626] hover:!text-white !shadow-none"
                                label="Comprobante de Yape"
                                description="Sube una imagen del comprobante de pago."
                            />
                        </div>
                    </div>

                    <button
                        class="w-full rounded-xl border border-[#0D8CF0] bg-[#0D8CF0] px-4 py-3.5 font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50"
                        :disabled="sending || !receiptUrl"
                        @click="submitReceipt"
                    >
                        {{ sending ? 'Enviando...' : 'Enviar comprobante' }}
                    </button>
                </div>

                <!-- Estados del pago -->
                <div
                    v-else-if="status === 'Submitted'"
                    class="rounded-xl border border-[#F4D9A6] bg-[#FFFAEB] p-4 text-center text-sm leading-6 text-[#946200]"
                >
                    Tu comprobante fue enviado y está pendiente de verificación.
                </div>

                <div
                    v-else-if="status === 'Approved'"
                    class="rounded-xl border border-[#B7E4CC] bg-[#F0FAF4] p-4 text-sm leading-6 text-[#18794E]"
                >
                    Tu pago fue aprobado.
                </div>

                <div
                    v-else-if="status === 'Rejected'"
                    class="rounded-xl border border-[#F2C6C6] bg-[#FFF5F5] p-4 text-sm leading-6 text-[#B42318]"
                >
                    Tu pago fue rechazado. Contacta con el administrador.
                    <p v-if="payment.data.payment_admin_notes" class="mt-2">
                        Motivo: {{ payment.data.payment_admin_notes }}
                    </p>
                </div>

            </div>

            <!-- Sin información -->
            <div
                v-if="!payment.loading && !payment.data && !error"
                class="mt-4 rounded-xl border border-[#F4D9A6] bg-[#FFFAEB] p-4 text-sm text-[#946200]"
            >
                No se recibió información del pago. Verifica el registro y vuelve a cargar la página.
            </div>

            <!-- Mensajes -->
            <div
                v-if="error"
                class="mt-5 rounded-xl border border-[#F2C6C6] bg-[#FFF5F5] p-4 text-sm text-[#B42318]"
            >
                {{ error }}
            </div>

            <div
                v-if="success"
                class="mt-5 rounded-xl border border-[#B7E4CC] bg-[#F0FAF4] p-4 text-sm text-[#18794E]"
            >
                {{ success }}
            </div>

        </div>
    </div>
</template>

<style scoped>
.yape-uploader :deep(img) {
    object-fit: contain !important;
    object-position: center;
    width: 100%;
    height: 100%;
    background-color: #ffffff;
}
</style>
