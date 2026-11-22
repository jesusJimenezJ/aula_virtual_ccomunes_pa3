<template>
	<Button variant="solid" v-if="hasPrev" @click="emit('switch', 'prev')" class="!bg-[#0D8CF0] hover:!bg-[#0D8CF0] active:!bg-[#0D8CF0] !border !border-[#0D8CF0] !text-white hover:!text-white !shadow-none">
		<template #prefix>
			<span class="lucide-chevron-left size-4" />
		</template>
		<span>{{ __('Previous') }}</span>
	</Button>
	<Button v-if="hasNext" @click="emit('switch', 'next')">
		<template #suffix>
			<span class="lucide-chevron-right size-4" />
		</template>
		<span>{{ __('Next') }}</span>
	</Button>
	<Button variant="solid"
		v-else
		:route="{ name: 'CourseDetail', params: { courseName } }"
		class="text-p-base-medium !bg-[#0D8CF0] hover:!bg-[#0D8CF0] active:!bg-[#0D8CF0] !border !border-[#0D8CF0] !text-white hover:!text-white !shadow-none"
	>
		{{ __('Back to Course') }}
	</Button>
</template>
<script setup lang="ts">
import { Button } from 'frappe-ui'

defineProps<{
	hasPrev: boolean
	hasNext: boolean
	courseName: string
}>()

const emit = defineEmits<{
	switch: [direction: 'prev' | 'next']
}>()
</script>
