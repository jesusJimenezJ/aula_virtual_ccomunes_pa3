<template>
        <FormShell title="Editar perfil" @close="close">
                <template #header-action>
                        <Badge v-if="isDirty" theme="amber">
                                Cambios sin guardar
                        </Badge>
                </template>
                <template #default>
                        <div v-if="refusal" class="p-4 text-base text-ink-gray-6">
                                {{ refusal }}
                        </div>
                        <div v-else-if="!profileData" class="p-4 text-base text-ink-gray-6">
                                Cargando perfil...
                        </div>
                        <div v-else data-testid="profile-fields" class="space-y-6 text-base">
                                <!-- Vista previa en vivo tipo red social -->
                                <div class="overflow-hidden rounded-2xl border border-outline-gray-2 bg-surface-base shadow-xs">
                                        <div class="relative h-28 w-full">
                                                <img
                                                        v-if="profile.cover_image"
                                                        :src="safeUrl(profile.cover_image)"
                                                        alt="Vista previa portada"
                                                        class="h-full w-full object-cover"
                                                />
                                                <div
                                                        v-else
                                                        class="h-full w-full bg-gradient-to-r from-[#e6f3ed] via-[#f1f8f4] to-[#dfeee7]"
                                                ></div>
                                                <span class="absolute top-2.5 end-3 rounded-full bg-white/85 px-2.5 py-0.5 text-[11px] font-medium text-ink-gray-7 backdrop-blur-sm">
                                                        Vista previa de tu perfil
                                                </span>
                                        </div>
                                        <div class="px-5 pb-4">
                                                <div class="relative z-10 -mt-10 flex flex-wrap items-end gap-3.5">
                                                        <img
                                                                v-if="profile.image"
                                                                :src="safeUrl(profile.image)"
                                                                alt="Vista previa avatar"
                                                                class="h-20 w-20 rounded-full border-4 border-white object-cover bg-white shadow-sm"
                                                        />
                                                        <div
                                                                v-else
                                                                class="flex h-20 w-20 items-center justify-center rounded-full border-4 border-white bg-[#e6f3ed] text-2xl font-semibold text-[#1b6b4a] shadow-sm"
                                                        >
                                                                {{ previewFullName.charAt(0).toUpperCase() }}
                                                        </div>
                                                        <div class="pb-0.5">
                                                                <div class="text-lg font-semibold text-ink-gray-9">
                                                                        {{ previewFullName }}
                                                                </div>
                                                                <div class="text-xs text-ink-gray-7">
                                                                        {{ profile.headline || 'Tu titular profesional o especialidad' }}
                                                                </div>
                                                                <div class="mt-1 flex flex-wrap items-center gap-3 text-[11px] text-ink-gray-6">
                                                                        <span>@{{ profileData.username }}</span>
                                                                        <span v-if="profile.location">· {{ profile.location }}</span>
                                                                </div>
                                                        </div>
                                                </div>
                                                <ProfileSocialLinks
                                                        :instagram="profile.instagram"
                                                        :linkedin="profile.linkedin"
                                                        :facebook="profile.facebook"
                                                        :tiktok="profile.tiktok"
                                                />
                                        </div>
                                </div>

                                <!-- Identidad visual y datos principales -->
                                <div class="rounded-2xl border border-outline-gray-2 bg-surface-base p-5 space-y-5">
                                        <h3 class="text-sm font-semibold text-ink-gray-9">
                                                Identidad y datos principales
                                        </h3>

                                        <div class="grid grid-cols-1 gap-6 sm:grid-cols-2">
                                                <div class="min-w-0">
                                                        <Uploader
                                                                v-model="profile.image"
                                                                label="Foto de perfil"
                                                                :required="false"
                                                                shape="circle"
                                                        />
                                                </div>
                                                <div class="min-w-0">
                                                        <Uploader
                                                                v-model="profile.cover_image"
                                                                label="Imagen de portada"
                                                                :required="false"
                                                        />
                                                </div>
                                        </div>

                                        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                                                <FormControl
                                                        v-model="profile.first_name"
                                                        label="Nombres"
                                                        :required="true"
                                                />
                                                <FormControl
                                                        v-model="profile.last_name"
                                                        label="Apellidos"
                                                />
                                        </div>

                                        <FormControl
                                                v-model="profile.headline"
                                                label="Titular profesional"
                                                placeholder="Ej. Psicólogo comunitario · Docente"
                                        />

                                        <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
                                                <FormControl
                                                        v-model="profile.location"
                                                        label="Ubicación"
                                                        placeholder="Ej. Trujillo, Perú"
                                                />
                                                <FormControl
                                                        v-model="profile.open_to"
                                                        type="select"
                                                        :options="[
                                                                { label: 'Sin etiqueta', value: '' },
                                                                { label: 'Disponible para trabajar', value: 'Work' },
                                                                { label: 'Contratando talento', value: 'Hiring' },
                                                        ]"
                                                        label="Estado profesional"
                                                />
                                                <Link
                                                        label="Idioma de la plataforma"
                                                        v-model="profile.language"
                                                        doctype="Language"
                                                />
                                        </div>
                                </div>

                                <!-- Redes sociales IG, LN, FB, TK -->
                                <div class="rounded-2xl border border-outline-gray-2 bg-surface-gray-1 p-5 space-y-4">
                                        <div>
                                                <h3 class="text-sm font-semibold text-ink-gray-9">
                                                        Redes sociales
                                                </h3>
                                                <p class="text-xs text-ink-gray-6">
                                                        Escribe tu @usuario o pega el enlace completo de tu perfil.
                                                </p>
                                        </div>
                                        <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                                                <FormControl
                                                        v-model="profile.instagram"
                                                        label="Instagram (IG)"
                                                        placeholder="@tu_usuario o https://instagram.com/..."
                                                />
                                                <FormControl
                                                        v-model="profile.linkedin"
                                                        label="LinkedIn (LN)"
                                                        placeholder="tu-perfil o https://linkedin.com/in/..."
                                                />
                                                <FormControl
                                                        v-model="profile.facebook"
                                                        label="Facebook (FB)"
                                                        placeholder="tu.usuario o https://facebook.com/..."
                                                />
                                                <FormControl
                                                        v-model="profile.tiktok"
                                                        label="TikTok (TK)"
                                                        placeholder="@tu_usuario o https://tiktok.com/@..."
                                                />
                                        </div>
                                </div>

                                <!-- Presentación, Intereses, Perfil Académico y Experiencia -->
                                <div class="rounded-2xl border border-outline-gray-2 bg-surface-base p-5 space-y-5">
                                        <div>
                                                <h3 class="text-sm font-semibold text-ink-gray-9">
                                                        Presentación y trayectoria
                                                </h3>
                                                <p class="text-xs text-ink-gray-6">
                                                        Comparte quién eres, tus temas de interés, formación y experiencia de manera clara y concisa.
                                                </p>
                                        </div>

                                        <div>
                                                <InputLabel :id="bioLabelId" label="Presentación / Sobre mí" class="mb-1.5" />
                                                <div class="bio-editor-wrapper">
                                                        <RichTextEditor
                                                                :ariaLabelledby="bioLabelId"
                                                                :fixedMenu="true"
                                                                @change="(val) => (profile.bio = val)"
                                                                :content="profile.bio"
                                                                minHeight="240px"
                                                        />
                                                </div>
                                        </div>

                                        <div>
                                                <FormControl
                                                        v-model="profile.interests"
                                                        label="Intereses y temas (separados por comas)"
                                                        placeholder="Ej. Salud mental comunitaria, Educación popular, Investigación social, Autocuidado"
                                                />
                                        </div>

                                        <div class="grid grid-cols-1 gap-5 md:grid-cols-2">
                                                <div>
                                                        <label class="mb-1.5 block text-xs font-medium text-ink-gray-7">
                                                                Perfil académico
                                                        </label>
                                                        <textarea
                                                                v-model="profile.education_summary"
                                                                rows="4"
                                                                placeholder="Ej. Licenciatura en Psicología – Universidad Nacional&#10;Diplomado en Salud Comunitaria"
                                                                class="w-full rounded-lg border border-outline-gray-3 bg-white px-3 py-2 text-sm text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-[#1b6b4a] focus:outline-none"
                                                        ></textarea>
                                                </div>
                                                <div>
                                                        <label class="mb-1.5 block text-xs font-medium text-ink-gray-7">
                                                                Experiencia laboral
                                                        </label>
                                                        <textarea
                                                                v-model="profile.experience_summary"
                                                                rows="4"
                                                                placeholder="Ej. Facilitador de talleres comunitarios (2022 - Actualidad)&#10;Coordinador de proyectos sociales"
                                                                class="w-full rounded-lg border border-outline-gray-3 bg-white px-3 py-2 text-sm text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-[#1b6b4a] focus:outline-none"
                                                        ></textarea>
                                                </div>
                                        </div>
                                </div>
                        </div>
                </template>
                <template #actions>
                        <div v-if="!refusal && profileData" class="flex items-center justify-end gap-2">
                                <HeaderButton
                                        label="Cancelar"
                                        variant="ghost"
                                        @click="close"
                                />
                                <HeaderButton
                                        data-testid="profile-save"
                                        label="Guardar cambios"
                                        variant="solid"
                                        :loading="updateProfile.loading"
                                        @click="saveProfile()"
                                />
                        </div>
                </template>
        </FormShell>
</template>
<script setup>
import { Badge, createResource, FormControl, toast } from 'frappe-ui'
import { computed, inject, reactive, ref, useId, watch } from 'vue'
import { InputLabel } from 'frappe-ui/experimental'
import { useRouter } from 'vue-router'
import { sanitizeOnWrite } from '@/utils/sanitizeOnWrite'
import { safeUrl } from '@/utils/safeUrl'
import FormShell from '@/components/FormShell.vue'
import HeaderButton from '@/components/HeaderButton.vue'
import Link from '@/components/Controls/Link.vue'
import Uploader from '@/components/Controls/Uploader.vue'
import RichTextEditor from '@/components/RichTextEditor.vue'
import ProfileSocialLinks from '@/components/Profile/ProfileSocialLinks.vue'
import { useFormRoute } from '@/composables/useFormRoute'
import { submitResource } from '@/utils/resource'

const props = defineProps({
        username: {
                type: String,
                required: true,
        },
        profile: {
                type: Object,
                default: null,
        },
})

const user = inject('$user')
const router = useRouter()
const bioLabelId = useId()
const readOnlyMode = window.read_only_mode
const isDirty = ref(false)

const parent = {
        name: 'ProfileAbout',
        params: { username: props.username },
}
const { close, saveAndReplace } = useFormRoute(parent)

const refusal = computed(() => {
        if (readOnlyMode) return 'Este sitio está en modo de solo lectura.'
        if (user.data?.username !== props.username)
                return 'Solo puedes editar tu propio perfil.'
        return ''
})

const profileData = computed(() => props.profile?.data ?? null)

const profile = reactive({
        first_name: '',
        last_name: '',
        headline: '',
        location: '',
        language: '',
        bio: '',
        interests: '',
        education_summary: '',
        experience_summary: '',
        image: '',
        cover_image: '',
        open_to: '',
        instagram: '',
        linkedin: '',
        facebook: '',
        tiktok: '',
})

const previewFullName = computed(() => {
        const full = `${profile.first_name || ''} ${profile.last_name || ''}`.trim()
        return full || profileData.value?.full_name || props.username
})

const serverField = (key) => (key === 'image' ? 'user_image' : key)

const hasLanguageChanged = computed(
        () => profile.language !== (profileData.value?.language ?? '')
)

const updateProfile = createResource({
        url: 'frappe.client.set_value',
        makeParams() {
                const { image, ...rest } = profile
                return {
                        doctype: 'User',
                        name: user.data?.name,
                        fieldname: {
                                user_image: image || null,
                                ...rest,
                        },
                }
        },
})

const validateMandatoryFields = () => {
        const missingFields = []
        if (!profile.first_name) missingFields.push('Nombres')
        if (missingFields.length) {
                toast.error(
                        `Por favor completa los campos obligatorios: ${missingFields.join(', ')}`
                )
        }
        return missingFields.length
}

const saveProfile = () => {
        if (refusal.value || !profileData.value) return
        if (validateMandatoryFields()) return

        const languageChanged = hasLanguageChanged.value

        profile.bio = sanitizeOnWrite(profile.bio)
        submitResource(
                updateProfile,
                {},
                {
                        onSuccess() {
                                props.profile?.reload()
                                toast.success('Perfil actualizado correctamente')
                                if (languageChanged) {
                                        window.location.href = router.resolve(parent).href
                                        return
                                }
                                saveAndReplace(parent)
                        },
                        onError(err) {
                                toast.error(err.messages?.[0] || err)
                        },
                }
        )
}

watch(
        profile,
        () => {
                const data = profileData.value
                if (!data) return
                isDirty.value = Object.keys(profile).some(
                        (key) => profile[key] !== (data[serverField(key)] ?? '')
                )
        },
        { deep: true }
)

watch(
        profileData,
        (data) => {
                if (!data) return
                for (const key of Object.keys(profile)) {
                        profile[key] = data[serverField(key)] ?? ''
                }
                isDirty.value = false
        },
        { immediate: true }
)
</script>

<style scoped>
.bio-editor-wrapper :deep(.ProseMirror) {
        min-height: 220px;
        padding-top: 0.75rem;
        padding-bottom: 0.75rem;
}
</style>
