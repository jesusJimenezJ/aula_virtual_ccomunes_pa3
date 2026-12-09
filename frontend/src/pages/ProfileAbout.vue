<template>
        <div class="mt-5 mb-10 space-y-5">
                <div class="rounded-2xl border border-outline-gray-2 bg-surface-base p-5 md:p-6">
                        <div class="flex items-center gap-2 mb-3">
                                <span class="lucide-user-round size-4 text-[#1b6b4a]" />
                                <h2 class="text-base font-semibold text-ink-gray-9">
                                        Presentación
                                </h2>
                        </div>
                        <div
                                v-if="profile.data.bio"
                                v-safe-html:bio="decodeEntities(profile.data.bio)"
                                class="ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal text-ink-gray-8"
                        ></div>
                        <div v-else class="text-ink-gray-6 text-sm italic">
                                Aún no has añadido una presentación personal.
                        </div>
                </div>

                <div
                        v-if="interestTags.length"
                        class="rounded-2xl border border-outline-gray-2 bg-surface-base p-5 md:p-6"
                >
                        <div class="flex items-center gap-2 mb-3">
                                <span class="lucide-sparkles size-4 text-[#1b6b4a]" />
                                <h2 class="text-base font-semibold text-ink-gray-9">
                                        Intereses y áreas de enfoque
                                </h2>
                        </div>
                        <div class="flex flex-wrap gap-2">
                                <span
                                        v-for="(tag, idx) in interestTags"
                                        :key="idx"
                                        class="inline-flex items-center rounded-full border border-[#cde3d8] bg-[#f1f8f4] px-3 py-1 text-xs font-medium text-[#1b6b4a]"
                                >
                                        {{ tag }}
                                </span>
                        </div>
                </div>

                <div
                        v-if="profile.data.education_summary || profile.data.experience_summary"
                        class="grid grid-cols-1 gap-5 md:grid-cols-2"
                >
                        <div
                                v-if="profile.data.education_summary"
                                class="rounded-2xl border border-outline-gray-2 bg-surface-base p-5 md:p-6"
                        >
                                <div class="flex items-center gap-2 mb-3">
                                        <span class="lucide-graduation-cap size-4 text-[#1b6b4a]" />
                                        <h2 class="text-base font-semibold text-ink-gray-9">
                                                Perfil académico
                                        </h2>
                                </div>
                                <p class="text-sm leading-relaxed text-ink-gray-8 whitespace-pre-line">
                                        {{ profile.data.education_summary }}
                                </p>
                        </div>

                        <div
                                v-if="profile.data.experience_summary"
                                class="rounded-2xl border border-outline-gray-2 bg-surface-base p-5 md:p-6"
                        >
                                <div class="flex items-center gap-2 mb-3">
                                        <span class="lucide-briefcase size-4 text-[#1b6b4a]" />
                                        <h2 class="text-base font-semibold text-ink-gray-9">
                                                Experiencia laboral
                                        </h2>
                                </div>
                                <p class="text-sm leading-relaxed text-ink-gray-8 whitespace-pre-line">
                                        {{ profile.data.experience_summary }}
                                </p>
                        </div>
                </div>

                <div
                        v-if="badges.data?.length"
                        class="rounded-2xl border border-outline-gray-2 bg-surface-base p-5 md:p-6"
                >
                        <div class="flex items-center gap-2 mb-4">
                                <span class="lucide-award size-4 text-[#1b6b4a]" />
                                <h2 class="text-base font-semibold text-ink-gray-9">
                                        Logros e insignias
                                </h2>
                        </div>
                        <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
                                <div v-for="badge in badges.data" :key="badge.badge">
                                        <HoverCard :leave-delay="10">
                                                <template #trigger>
                                                        <div class="relative inline-block">
                                                                <img
                                                                        :src="safeUrl(badge.badge_image)"
                                                                        :alt="badge.badge"
                                                                        class="h-[80px]"
                                                                />
                                                                <div
                                                                        v-if="badge.count > 1"
                                                                        class="flex items-end bg-surface-gray-2 p-2 text-xs-semibold rounded-full absolute end-0 bottom-0"
                                                                >
                                                                        <span>
                                                                                <span class="lucide-x size-3" />
                                                                        </span>
                                                                        {{ badge.count }}
                                                                </div>
                                                        </div>
                                                </template>
                                                <template #default>
                                                        <div class="w-[250px] text-base">
                                                                <div class="bg-surface-gray-2 rounded-t-5 py-5">
                                                                        <img
                                                                                :src="safeUrl(badge.badge_image)"
                                                                                :alt="badge.badge"
                                                                                class="h-[200px] mx-auto"
                                                                        />
                                                                </div>
                                                                <div class="p-5">
                                                                        <div class="text-3xl-semibold mb-2">
                                                                                {{ badge.badge }}
                                                                        </div>
                                                                        <div class="leading-5 mb-4">
                                                                                {{ badge.badge_description }}
                                                                        </div>
                                                                        <div class="flex flex-col">
                                                                                <span class="text-xs-medium text-ink-gray-7 mb-1">
                                                                                        Emitido el:
                                                                                </span>
                                                                                {{ dayjs(badge.issued_on).format('DD MMM YYYY') }}
                                                                        </div>
                                                                        <div
                                                                                v-if="user.data?.name == profile.data?.name"
                                                                                class="flex flex-col mt-4"
                                                                        >
                                                                                <span class="text-xs-medium text-ink-gray-7 mb-1">
                                                                                        Compartir en:
                                                                                </span>
                                                                                <div class="flex items-center gap-x-2">
                                                                                        <Button
                                                                                                variant="outline"
                                                                                                size="sm"
                                                                                                @click="shareOnSocial(badge, 'LinkedIn')"
                                                                                        >
                                                                                                <template #prefix>
                                                                                                        <LinkedinIcon class="h-3 w-3 text-ink-gray-7" />
                                                                                                </template>
                                                                                                <span class="text-xs">LinkedIn</span>
                                                                                        </Button>
                                                                                        <Button
                                                                                                variant="outline"
                                                                                                size="sm"
                                                                                                @click="shareOnSocial(badge, 'Twitter')"
                                                                                        >
                                                                                                <template #prefix>
                                                                                                        <Twitter class="h-3 w-3 text-ink-gray-7" />
                                                                                                </template>
                                                                                                <span class="text-xs">X / Twitter</span>
                                                                                        </Button>
                                                                                </div>
                                                                        </div>
                                                                </div>
                                                        </div>
                                                </template>
                                        </HoverCard>
                                </div>
                        </div>
                </div>
        </div>
</template>
<script setup>
import { computed, inject } from 'vue'
import { createResource, HoverCard, Button } from 'frappe-ui'
import { LinkedinIcon, Twitter } from 'lucide-vue-next'
import { sessionStore } from '@/stores/session'
import { decodeEntities } from '@/utils'
import { getLmsRoute } from '@/utils/basePath'
import { safeUrl } from '@/utils/safeUrl'
import { openExternal } from '@/utils/openExternal'

const dayjs = inject('$dayjs')
const user = inject('$user')
const { branding } = sessionStore()

const props = defineProps({
        profile: {
                type: Object,
                required: true,
        },
})

const interestTags = computed(() => {
        const raw = props.profile?.data?.interests || ""
        return raw
                .split(",")
                .map((item) => item.trim())
                .filter(Boolean)
})

const badges = createResource({
        url: 'lms.lms.api.get_badges',
        params: {
                member: props.profile.data.name,
        },
        auto: true,
        transform(data) {
                let finalBadges = []
                let groupedBadges = Object.groupBy(data, ({ badge }) => badge)
                for (let badge in groupedBadges) {
                        let badgeData = groupedBadges[badge][0]
                        badgeData.count = groupedBadges[badge].length
                        finalBadges.push(badgeData)
                }
                return finalBadges
        },
})

const shareOnSocial = (badge, medium) => {
        let shareUrl
        const url = encodeURIComponent(
                `${window.location.origin}${getLmsRoute(
                        `user/${props.profile.data?.username}`
                )}`
        )
        const summary = `Me alegra compartir que obtuve la insignia ${badge.badge} el ${dayjs(
                badge.issued_on
        ).format('DD MMM YYYY')} en ${branding.data?.app_name}`

        if (medium == 'LinkedIn')
                shareUrl = `https://www.linkedin.com/shareArticle?mini=true&url=${url}&text=${summary}`
        else if (medium == 'Twitter')
                shareUrl = `https://twitter.com/intent/tweet?text=${summary}&url=${url}`

        openExternal(shareUrl)
}
</script>
