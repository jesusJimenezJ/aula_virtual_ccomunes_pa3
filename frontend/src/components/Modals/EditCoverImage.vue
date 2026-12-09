<template>
        <FileUploader
                :fileTypes="['image/*']"
                :validateFile="validateFile"
                @success="(file: any) => emit('select', file.file_url)"
        >
                <template #default="{ openFileSelector }">
                        <div @click="openFileSelector">
                                <slot />
                        </div>
                </template>
        </FileUploader>
</template>
<script setup lang="ts">
import { FileUploader, toast } from 'frappe-ui'

const emit = defineEmits<{
        select: [url: string]
}>()

const validateFile = (file: File) => {
        const extension = file.name.split('.').pop()?.toLowerCase()
        if (!extension || !['jpg', 'jpeg', 'png', 'webp'].includes(extension)) {
                toast.error('Solo se permiten imágenes JPG, PNG o WebP')
                return 'Solo se permiten imágenes JPG, PNG o WebP'
        }
}
</script>
