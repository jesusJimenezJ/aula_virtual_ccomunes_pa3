<template>
        <div class="relative shrink-0">
                <img
                        v-if="image"
                        :src="safeUrl(image)"
                        :alt="fullName"
                        class="object-cover h-[112px] w-[112px] rounded-full border-4 border-[color:var(--surface-base)] bg-white shadow-sm"
                />
                <div
                        v-else
                        class="flex items-center justify-center h-[112px] w-[112px] rounded-full border-4 border-[color:var(--surface-base)] bg-[#e6f3ed] text-4xl-semibold text-[#1b6b4a] shadow-sm"
                >
                        {{ (fullName || 'U').charAt(0).toUpperCase() }}
                </div>
                <Tooltip
                        v-if="openTo"
                        :text="openTo === 'Work' ? 'Disponible para trabajar' : 'Contratando talento'"
                        side="right"
                >
                        <div class="absolute bottom-1 end-1 p-0.5 bg-surface-base rounded-full shadow-sm">
                                <div
                                        class="rounded-full p-1"
                                        :class="
                                                openTo === 'Work'
                                                        ? 'bg-surface-green-7 text-white'
                                                        : 'bg-surface-violet-7 text-white'
                                        "
                                >
                                        <span
                                                class="size-4 block"
                                                :class="
                                                        openTo === 'Work' ? 'lucide-badge-check' : 'lucide-briefcase'
                                                "
                                                aria-hidden="true"
                                        />
                                </div>
                                <span class="sr-only">
                                        {{ openTo === 'Work' ? 'Disponible para trabajar' : 'Contratando talento' }}
                                </span>
                        </div>
                </Tooltip>
        </div>
</template>
<script setup lang="ts">
import { Tooltip } from 'frappe-ui'
import { safeUrl } from '@/utils/safeUrl'

defineProps<{
        image?: string | null
        fullName: string
        openTo?: string | null
}>()
</script>
