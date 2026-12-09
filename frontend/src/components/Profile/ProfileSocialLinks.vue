<template>
        <div v-if="hasAnyLink" class="flex flex-wrap items-center gap-2 mt-3">
                <a
                        v-if="instagram"
                        :href="safeUrl(normalizeSocialUrl(instagram, 'instagram'))"
                        v-external
                        aria-label="Instagram"
                        class="inline-flex items-center gap-1.5 rounded-full border border-outline-gray-2 bg-surface-gray-1 px-3 py-1 text-xs font-medium text-ink-gray-8 transition hover:border-pink-300 hover:bg-pink-50/60 hover:text-pink-700"
                >
                        <svg class="size-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <rect width="20" height="20" x="2" y="2" rx="5" ry="5" />
                                <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
                                <line x1="17.5" x2="17.51" y1="6.5" y2="6.5" />
                        </svg>
                        <span>Instagram</span>
                </a>
                <a
                        v-if="linkedin"
                        :href="safeUrl(normalizeSocialUrl(linkedin, 'linkedin'))"
                        v-external
                        aria-label="LinkedIn"
                        class="inline-flex items-center gap-1.5 rounded-full border border-outline-gray-2 bg-surface-gray-1 px-3 py-1 text-xs font-medium text-ink-gray-8 transition hover:border-sky-300 hover:bg-sky-50/60 hover:text-sky-700"
                >
                        <svg class="size-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-2-2 2 2 0 0 0-2 2v7h-4v-7a6 6 0 0 1 6-6z" />
                                <rect width="4" height="12" x="2" y="9" />
                                <circle cx="4" cy="4" r="2" />
                        </svg>
                        <span>LinkedIn</span>
                </a>
                <a
                        v-if="facebook"
                        :href="safeUrl(normalizeSocialUrl(facebook, 'facebook'))"
                        v-external
                        aria-label="Facebook"
                        class="inline-flex items-center gap-1.5 rounded-full border border-outline-gray-2 bg-surface-gray-1 px-3 py-1 text-xs font-medium text-ink-gray-8 transition hover:border-blue-300 hover:bg-blue-50/60 hover:text-blue-700"
                >
                        <svg class="size-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z" />
                        </svg>
                        <span>Facebook</span>
                </a>
                <a
                        v-if="tiktok"
                        :href="safeUrl(normalizeSocialUrl(tiktok, 'tiktok'))"
                        v-external
                        aria-label="TikTok"
                        class="inline-flex items-center gap-1.5 rounded-full border border-outline-gray-2 bg-surface-gray-1 px-3 py-1 text-xs font-medium text-ink-gray-8 transition hover:border-gray-400 hover:bg-gray-100 hover:text-gray-900"
                >
                        <svg class="size-3.5 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <path d="M9 12a4 4 0 1 0 4 4V4a5 5 0 0 0 5 5" />
                        </svg>
                        <span>TikTok</span>
                </a>
        </div>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import { safeUrl } from '@/utils/safeUrl'

const props = defineProps<{
        instagram?: string | null
        linkedin?: string | null
        facebook?: string | null
        tiktok?: string | null
}>()

const hasAnyLink = computed(() =>
        Boolean(props.instagram || props.linkedin || props.facebook || props.tiktok)
)

const normalizeSocialUrl = (raw: string, network: 'instagram' | 'linkedin' | 'facebook' | 'tiktok') => {
        const val = raw.trim()
        if (!val) return ''
        if (/^https?:\/\//i.test(val)) return val
        const clean = val.replace(/^@/, '').replace(/^\/+/, '')
        if (network === 'instagram') return `https://instagram.com/${clean}`
        if (network === 'linkedin') return clean.startsWith('in/') || clean.startsWith('company/') ? `https://linkedin.com/${clean}` : `https://linkedin.com/in/${clean}`
        if (network === 'facebook') return `https://facebook.com/${clean}`
        return `https://tiktok.com/@${clean}`
}
</script>
