<template>
	<div class="flex h-dvh w-full overflow-hidden">
		<a
			href="#main-content"
			@click.prevent="skipToContent('main-content')"
			class="sr-only focus:not-sr-only focus:absolute focus:start-4 focus:top-4 focus:z-50 focus:rounded-4 focus:bg-surface-base focus:px-4 focus:py-2 focus:text-ink-gray-9 focus:shadow-md focus:focus-ring"
		>
			{{ __('Skip to main content') }}
		</a>
		<div class="ccomunes-sidebar-shell h-full border-e bg-surface-sidebar">
			<AppSidebar />
		</div>
		<main
			id="main-content"
			tabindex="-1"
			class="flex-1 flex flex-col h-full overflow-auto focus:outline-none"
                        :class="$route.name === 'YapePayment' ? 'bg-[#F8FBFF]' : 'bg-surface-base'"
		>
			<slot />
		</main>
	</div>
</template>
<script setup>
import { onMounted, onBeforeUnmount } from 'vue'
import { skipToContent } from '@/utils/a11y'
import AppSidebar from '@/components/Sidebar/AppSidebar.vue'

// El scroll lo maneja <main>; evita el scroll extra del documento.
onMounted(() => {
        document.documentElement.style.overflow = 'hidden'
        document.body.style.overflow = 'hidden'
})
onBeforeUnmount(() => {
        document.documentElement.style.overflow = ''
        document.body.style.overflow = ''
})
</script>
