<template>
        <NoPermission v-if="!$user.data" />
        <div v-else-if="profile.data">
                <PageHeader :breadcrumbs="breadcrumbs">
                        <template #actions>
                                <HeaderButton
                                        v-if="isSessionUser()"
                                        variant="ghost"
                                        label="Actualizar sesión"
                                        icon="lucide-refresh-ccw"
                                        @click="reloadUser()"
                                />
                        </template>
                </PageHeader>
                <div class="mx-auto max-w-4xl px-4 md:px-5 pt-2">
                        <div class="overflow-hidden rounded-2xl border border-outline-gray-2 bg-surface-base shadow-xs">
                                <ProfileCover
                                        :cover-image="profile.data.cover_image"
                                        :is-session-user="isSessionUser()"
                                        :read-only="readOnlyMode"
                                        @select="(imageUrl) => coverImage.submit({ url: imageUrl })"
                                />
                                <div class="px-5 pb-6 md:px-7">
                                        <div class="relative z-10 flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                                                <div class="flex flex-col sm:flex-row sm:items-start gap-4">
                                                        <div class="-mt-14 shrink-0">
                                                                <ProfileAvatar
                                                                        :image="profile.data.user_image"
                                                                        :full-name="profile.data.full_name"
                                                                        :open-to="profile.data.open_to"
                                                                />
                                                        </div>
                                                        <div class="pt-3">
                                                                <div class="flex flex-wrap items-center gap-2.5">
                                                                        <h1 class="text-3xl-semibold leading-snug text-ink-gray-9">
                                                                                {{ profile.data.full_name }}
                                                                        </h1>
                                                                        <span
                                                                                v-if="profile.data.open_to"
                                                                                class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium"
                                                                                :class="profile.data.open_to === 'Work' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-violet-50 text-violet-700 border border-violet-200'"
                                                                        >
                                                                                {{ profile.data.open_to === 'Work' ? 'Disponible para trabajar' : 'Contratando talento' }}
                                                                        </span>
                                                                </div>
                                                                <div v-if="profile.data.headline" class="mt-1 text-base text-ink-gray-8">
                                                                        {{ profile.data.headline }}
                                                                </div>
                                                                <div class="mt-1.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-ink-gray-6">
                                                                        <span v-if="profile.data.username" class="inline-flex items-center gap-1">
                                                                                <span class="lucide-at-sign size-3.5 text-ink-gray-5" />
                                                                                {{ profile.data.username }}
                                                                        </span>
                                                                        <span v-if="profile.data.location" class="inline-flex items-center gap-1">
                                                                                <span class="lucide-map-pin size-3.5 text-ink-gray-5" />
                                                                                {{ profile.data.location }}
                                                                        </span>
                                                                </div>
                                                        </div>
                                                </div>
                                                <Button
                                                        v-if="isSessionUser() && !readOnlyMode"
                                                        variant="outline"
                                                        class="self-start sm:mt-3"
                                                        @click="editProfile()"
                                                >
                                                        <template #prefix>
                                                                <span class="lucide-edit size-4 text-ink-gray-7" />
                                                        </template>
                                                        Editar perfil
                                                </Button>
                                        </div>

                                        <ProfileSocialLinks
                                                :instagram="profile.data.instagram"
                                                :linkedin="profile.data.linkedin"
                                                :facebook="profile.data.facebook"
                                                :tiktok="profile.data.tiktok"
                                        />
                                </div>
                        </div>

                        <div class="mb-4 mt-6">
                                <TabButtons
                                        :fluid="isMobile"
                                        :options="getTabButtons()"
                                        v-model="activeTab"
                                />
                        </div>
                        <router-view :profile="profile" :key="profile.data.name" />
                </div>
        </div>
        <NotFound v-else-if="(profile.fetched || profile.error) && !profile.data" />
</template>
<script setup>
import {
        Button,
        call,
        createResource,
        TabButtons,
        toast,
        usePageMeta,
} from 'frappe-ui'
import { computed, inject, watch, ref, onMounted, watchEffect } from 'vue'
import PageHeader from '@/components/Layouts/pages/PageHeader.vue'
import HeaderButton from '@/components/HeaderButton.vue'
import { sessionStore } from '@/stores/session'
import { useRoute, useRouter } from 'vue-router'
import { convertToTitleCase } from '@/utils'
import { useScreenSize } from '@/utils/composables'
import NoPermission from '@/components/NoPermission.vue'
import NotFound from '@/pages/NotFound.vue'
import ProfileAvatar from '@/components/Profile/ProfileAvatar.vue'
import ProfileCover from '@/components/Profile/ProfileCover.vue'
import ProfileSocialLinks from '@/components/Profile/ProfileSocialLinks.vue'
import { openFormRoute } from '@/composables/useFormRoute'

const { user, brand } = sessionStore()
const $user = inject('$user')
const route = useRoute()
const router = useRouter()
const activeTab = ref('')
const readOnlyMode = window.read_only_mode
const { isMobile } = useScreenSize()

const props = defineProps({
        username: {
                type: String,
                required: true,
        },
})

onMounted(() => {
        if ($user.data) profile.reload()
        setActiveTab()
})

const profile = createResource({
        url: 'lms.lms.api.get_profile_details',
        makeParams() {
                return {
                        username: props.username,
                }
        },
})

const coverImage = createResource({
        url: 'frappe.client.set_value',
        makeParams(values) {
                return {
                        doctype: 'User',
                        name: profile.data?.name,
                        fieldname: 'cover_image',
                        value: values.url,
                }
        },
        onSuccess() {
                profile.reload()
                toast.success('Portada actualizada')
        },
})

const setActiveTab = () => {
        let fragments = route.path.split('/')
        let sections = ['certificates', 'roles', 'slots', 'schedule']
        sections.forEach((section) => {
                if (fragments.includes(section)) {
                        activeTab.value = convertToTitleCase(section)
                }
        })
        if (!activeTab.value) activeTab.value = 'About'
}

watchEffect(() => {
        if (!activeTab.value || route.name === 'ProfileEditForm') return
        let target = {
                About: { name: 'ProfileAbout' },
                Roles: { name: 'ProfileRoles' },
	Certificates: { name: 'ProfileCertificates' },
                Slots: { name: 'ProfileEvaluator' },
                Schedule: { name: 'ProfileEvaluationSchedule' },
        }[activeTab.value]
        if (!target || route.name === target.name) return
        router.push(target)
})

watch(
        () => props.username,
        () => {
                profile.reload()
        }
)

const editProfile = () => {
        openFormRoute(router, {
                name: 'ProfileEditForm',
                params: { username: props.username },
        })
}

const isSessionUser = () => {
        return $user.data?.name === profile.data?.name
}

const currentUserHasHigherAccess = () => {
        return $user.data?.is_evaluator || $user.data?.is_moderator
}

const isEvaluatorOrModerator = () => {
        return (
                profile.data?.roles?.includes('Batch Evaluator') ||
                profile.data?.roles?.includes('Moderator')
        )
}

const getTabButtons = () => {
        let buttons = [{ label: 'Acerca de', value: 'About' }, { label: 'Certificados y Logros', value: 'Certificates' }]
        if ($user.data?.is_moderator) {
                buttons.push({ label: 'Roles', value: 'Roles' })
        }

        if (currentUserHasHigherAccess() && isEvaluatorOrModerator()) {
                buttons.push({ label: 'Horarios', value: 'Slots' })
                buttons.push({ label: 'Agenda', value: 'Schedule' })
        }

        return buttons
}

const reloadUser = () => {
        call('lms.lms.api.get_user_info').then((data) => {
                user.data = data
                profile.reload()
                toast.success('Sesión actualizada')
        })
}

const breadcrumbs = computed(() => {
        return [
                {
                        label: 'Perfil',
                        route: {
                                name: 'Profile',
                                params: { username: props.username },
                        },
                },
                {
                        label: profile.data?.full_name || props.username,
                },
        ]
})

usePageMeta(() => {
        return {
                title: profile.data?.full_name || 'Perfil',
                subtitle: profile.data?.headline,
                icon: brand.data?.favicon,
        }
})
</script>

