<template>
    <div class="flex flex-col h-full bg-white border-s border-[#e6dfd5]">
        <div class="bg-gradient-to-br from-[#f7f2eb] via-[#fbf9f5] to-[#eef6f0] px-5 py-5 border-b border-[#e6dfd5]">
            <div
                v-if="!hideHeader"
                class="text-base font-bold text-[#116728] leading-snug"
                style="font-family: 'Baloo Bhai 2', sans-serif;"
            >
                {{ courseTitle }}
            </div>

            <!-- Tarjeta motivadora de avance hacia la meta -->
            <div
                class="rounded-xl border border-[#d6e5da] bg-white/90 p-3.5 shadow-sm"
                :class="{ 'mt-3.5': !hideHeader }"
            >
                <div class="flex items-center justify-between gap-2 mb-1">
                    <span class="text-xs font-bold uppercase tracking-wider text-[#116728]">
                        Tu camino en el curso
                    </span>
                    <span
                        class="inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-extrabold transition-colors"
                        :class="
                            displayedProgress >= 100
                                ? 'bg-[#116728] text-white shadow-sm'
                                : 'bg-[#eef6f0] text-[#116728]'
                        "
                    >
                        {{ displayedProgress }}%
                    </span>
                </div>

                <p class="text-xs text-[#4b5563] mb-3 leading-relaxed">
                    <template v-if="displayedProgress === 0">
                        ¡Da tu primer paso! Completa la primera lección para iniciar tu recorrido.
                    </template>
                    <template v-else-if="displayedProgress < 50">
                        ¡Buen comienzo! Sigue avanzando paso a paso hacia la meta.
                    </template>
                    <template v-else-if="displayedProgress < 100">
                        ¡Ya superaste la mitad del camino! La meta está cada vez más cerca.
                    </template>
                    <template v-else>
                        🎉 ¡Felicitaciones! Llegaste a la meta y completaste todo el curso.
                    </template>
                </p>

                <!-- Pista animada con caminante y meta -->
                <div class="relative pt-7 pb-2 px-2 select-none">
                    <!-- Caminante / Estudiante animado -->
                    <div
                        class="absolute top-0 z-10 -translate-x-1/2 transition-all duration-700 ease-out"
                        :style="{ left: `calc(${clampedProgress}% * 0.84 + 8%)` }"
                    >
                        <div
                            class="flex flex-col items-center"
                            :class="displayedProgress >= 100 ? 'ccomunes-goal-celebrate' : 'ccomunes-walker-bob'"
                        >
                            <div
                                class="flex h-7 w-7 items-center justify-center rounded-full shadow-md border-2 border-white transition-colors"
                                :class="
                                    displayedProgress >= 100
                                        ? 'bg-[#CA9969] text-white'
                                        : 'bg-[#116728] text-white'
                                "
                            >
                                <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                                    <circle cx="13" cy="4" r="2" />
                                    <path d="m10 21 2-6 3 2v4" />
                                    <path d="m7 14 3-3 3 2 4-2" />
                                    <path d="m10 11 2-3" />
                                </svg>
                            </div>
                        </div>
                    </div>

                    <!-- Bandera / Meta al final del sendero -->
                    <div
                        class="absolute right-1 top-0.5 z-10 flex flex-col items-center"
                        :class="{ 'ccomunes-flag-wave': displayedProgress >= 100 }"
                    >
                        <div
                            class="flex h-7 w-7 items-center justify-center rounded-full border-2 transition-all duration-500"
                            :class="
                                displayedProgress >= 100
                                    ? 'border-[#116728] bg-[#116728] text-white scale-110 shadow-md'
                                    : 'border-[#CA9969] bg-[#fdf8f3] text-[#CA9969]'
                            "
                            title="Meta del curso"
                        >
                            <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="currentColor">
                                <path d="M5 3v18h2v-7h10l-2-4 2-4H7V3H5z" />
                            </svg>
                        </div>
                    </div>

                    <!-- Sendero / Barra de progreso -->
                    <div class="relative h-3 w-full rounded-full bg-[#e9ece8] overflow-hidden shadow-inner">
                        <div
                            class="h-full rounded-full bg-gradient-to-r from-[#1b8a38] via-[#116728] to-[#CA9969] transition-all duration-700 ease-out relative"
                            :style="{ width: `${displayedProgress}%` }"
                        >
                            <div class="ccomunes-progress-shimmer absolute inset-0" />
                        </div>
                    </div>

                    <!-- Hitos del recorrido -->
                    <div class="mt-1.5 flex justify-between text-[10px] font-semibold text-[#6b7280]">
                        <span>Inicio</span>
                        <span>25%</span>
                        <span>50%</span>
                        <span>75%</span>
                        <span class="font-bold text-[#116728]">Meta</span>
                    </div>
                </div>
            </div>
        </div>

        <ul class="flex-1 overflow-y-auto px-2.5 py-3 list-none space-y-1">
            <li v-for="chapter in outline.data || []" :key="chapter.name">
                <Disclosure
                    v-slot="{ open }"
                    :defaultOpen="chapterDefaultOpen(chapter)"
                >
                    <DisclosureButton
                        class="w-full flex items-center justify-between rounded-lg px-3 py-2.5 hover:bg-[#f7f2eb] text-start transition-colors"
                    >
                        <div
                            class="flex items-center gap-2 text-sm font-bold leading-5 text-[#1f2937] min-w-0"
                        >
                            <ChevronDown
                                class="size-4 stroke-2 shrink-0 text-[#116728] transition-transform"
                                :class="{ '-rotate-90': !open }"
                            />
                            <span class="truncate">{{ chapter.title }}</span>
                        </div>
                        <span
                            v-if="chapter.lessons?.length"
                            class="inline-flex items-center justify-center rounded-full bg-[#eef6f0] px-2 py-0.5 text-xs font-semibold text-[#116728] shrink-0"
                        >
                            {{ chapter.lessons.length }}
                        </span>
                    </DisclosureButton>
                    <DisclosurePanel class="mt-1 space-y-0.5">
                        <ul class="list-none space-y-0.5">
                            <li v-for="lesson in chapter.lessons || []" :key="lesson.name">
                                <component
                                    :is="
                                        lesson.locked
                                            ? 'div'
                                            : inlineSelect
                                            ? 'button'
                                            : 'router-link'
                                    "
                                    :type="!lesson.locked && inlineSelect ? 'button' : undefined"
                                    :to="
                                        lesson.locked || inlineSelect
                                            ? undefined
                                            : {
                                                    name: 'Lesson',
                                                    params: {
                                                        courseName,
                                                        chapterNumber: lesson.number.split('-')[0],
                                                        lessonNumber: lesson.number.split('-')[1],
                                                    },
                                                    query: studentViewQuery,
                                              }
                                    "
                                    class="flex w-full items-center gap-3 rounded-lg ps-8 pe-3 py-2.5 text-start text-sm leading-5 transition-all"
                                    :class="[
                                        lesson.locked
                                            ? 'cursor-not-allowed opacity-60 text-ink-gray-6'
                                            : inlineSelect
                                            ? 'cursor-pointer hover:bg-[#f7f2eb] text-ink-gray-8'
                                            : 'hover:bg-[#f7f2eb] text-ink-gray-8',
                                        isActive(lesson.number)
                                            ? 'bg-[#eef6f0] text-[#116728] font-semibold border-s-4 border-[#116728]'
                                            : '',
                                    ]"
                                    @click="onLessonClick(lesson)"
                                >
                                    <component
                                        :is="iconFor(lesson.icon)"
                                        class="size-4 stroke-1.5 shrink-0"
                                        :class="isActive(lesson.number) ? 'text-[#116728]' : 'text-ink-gray-6'"
                                    />
                                    <span class="truncate flex-1">{{ lesson.title }}</span>
                                    <template v-if="lesson.locked">
                                        <LockKeyhole
                                            class="size-4 stroke-1.5 shrink-0 text-ink-gray-4"
                                            aria-hidden="true"
                                        />
                                        <span class="sr-only">{{ __('Locked') }}</span>
                                    </template>
                                    <template v-else-if="lesson.is_complete">
                                        <CircleCheck
                                            class="size-4 stroke-2 shrink-0 text-[#116728] fill-[#eef6f0]"
                                            aria-hidden="true"
                                        />
                                        <span class="sr-only">{{ __('Completed') }}</span>
                                    </template>
                                    <Circle
                                        v-else
                                        class="size-4 stroke-1.5 shrink-0 text-[#CA9969]"
                                    />
                                </component>
                            </li>
                        </ul>
                    </DisclosurePanel>
                </Disclosure>
            </li>
        </ul>
    </div>
</template>

<script setup>
import { computed, watch, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import { createResource } from 'frappe-ui'
import { Disclosure, DisclosureButton, DisclosurePanel } from '@headlessui/vue'
import {
    ChevronDown,
    Circle,
    CircleCheck,
    FileText,
    HelpCircle,
    LockKeyhole,
    MonitorPlay,
    NotebookPen,
    SquareCode,
} from 'lucide-vue-next'

const props = defineProps({
    courseName: { type: String, required: true },
    courseTitle: { type: String, default: '' },
    progress: { type: Number, default: 0 },
    selectedLessonNumber: { type: String, default: '' },
    completedLesson: { type: String, default: null },
    inlineSelect: { type: Boolean, default: false },
    withProgress: { type: Boolean, default: true },
    hideHeader: { type: Boolean, default: false },
})

const emit = defineEmits(['select-lesson'])

const route = useRoute()
const studentViewQuery = computed(() =>
    route.query.studentView === '1' ? { studentView: 1 } : undefined
)

const outline = createResource({
    url: 'lms.lms.utils.get_course_outline',
    cache: [
        'course_outline_student',
        props.courseName,
        props.withProgress ? 'progress' : 'no-progress',
    ],
    makeParams() {
        return {
            course: props.courseName,
            progress: props.withProgress,
        }
    },
    auto: Boolean(props.courseName),
})

watch(
    () => props.courseName,
    () => {
        if (props.courseName) outline.reload()
    }
)

watchEffect(() => {
    const lessonName = props.completedLesson
    if (!lessonName || !outline.data) return
    for (const chapter of outline.data) {
        const found = chapter.lessons?.find((l) => l.name === lessonName)
        if (found) {
            found.is_complete = true
            return
        }
    }
})

const displayedProgress = computed(() => Math.min(100, Math.max(0, Math.ceil(props.progress || 0))))
const clampedProgress = computed(() => Math.min(96, Math.max(0, displayedProgress.value)))

function iconFor(icon) {
    switch (icon) {
        case 'icon-youtube':
            return MonitorPlay
        case 'icon-quiz':
            return HelpCircle
        case 'icon-assignment':
            return NotebookPen
        case 'icon-code':
            return SquareCode
        case 'icon-lock':
            return LockKeyhole
        default:
            return FileText
    }
}

function isActive(number) {
    return props.selectedLessonNumber === number
}

function onLessonClick(lesson) {
    if (lesson.locked) return
    emit('select-lesson', {
        chapterNumber: lesson.number.split('-')[0],
        lessonNumber: lesson.number.split('-')[1],
    })
}

function chapterDefaultOpen(chapter) {
    if (!props.selectedLessonNumber) return chapter.idx === 1
    return (
        chapter.lessons?.some((l) => l.number === props.selectedLessonNumber) ||
        false
    )
}
</script>

<style scoped>
@keyframes ccomunesBob {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-3px); }
}
@keyframes ccomunesCelebrate {
    0%, 100% { transform: translateY(0) scale(1); }
    35% { transform: translateY(-6px) scale(1.15); }
    70% { transform: translateY(-2px) scale(1.06); }
}
@keyframes ccomunesFlagWave {
    0%, 100% { transform: rotate(0deg); }
    25% { transform: rotate(-10deg); }
    75% { transform: rotate(10deg); }
}
@keyframes ccomunesShimmer {
    0% { transform: translateX(-100%); }
    100% { transform: translateX(100%); }
}
.ccomunes-walker-bob {
    animation: ccomunesBob 1.8s ease-in-out infinite;
}
.ccomunes-goal-celebrate {
    animation: ccomunesCelebrate 1.2s ease-in-out infinite;
}
.ccomunes-flag-wave {
    animation: ccomunesFlagWave 1.4s ease-in-out infinite;
}
.ccomunes-progress-shimmer {
    background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.35), transparent);
    animation: ccomunesShimmer 2.4s infinite;
}
</style>
