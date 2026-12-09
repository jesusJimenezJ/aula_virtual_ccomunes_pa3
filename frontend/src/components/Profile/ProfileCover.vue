<template>
        <div class="group relative h-[150px] md:h-[180px] w-full overflow-hidden rounded-b-2xl border-b border-outline-gray-2">
                <img
                        v-if="coverImage"
                        :src="safeUrl(coverImage)"
                        alt="Portada del perfil"
                        class="h-full w-full object-cover object-center"
                />
                <div
                        v-else
                        class="h-full w-full bg-gradient-to-r from-[#e6f3ed] via-[#f1f8f4] to-[#dfeee7]"
                ></div>
                <div
                        class="absolute bottom-3 end-4 flex gap-x-2 opacity-90 transition-opacity group-hover:opacity-100"
                        v-if="isSessionUser"
                >
                        <EditCoverImage @select="(imageUrl: string) => emit('select', imageUrl)">
                                <Button v-if="!readOnly" variant="outline" class="bg-white/90 backdrop-blur-sm shadow-sm">
                                        <template #prefix>
                                                <span class="lucide-camera size-4 text-ink-gray-7" />
                                        </template>
                                        Cambiar portada
                                </Button>
                        </EditCoverImage>
                </div>
        </div>
</template>
<script setup lang="ts">
import { Button } from 'frappe-ui'
import EditCoverImage from '@/components/Modals/EditCoverImage.vue'
import { safeUrl } from '@/utils/safeUrl'

defineProps<{
        coverImage?: string | null
        isSessionUser: boolean
        readOnly?: boolean
}>()

const emit = defineEmits<{
        select: [url: string]
}>()
</script>
