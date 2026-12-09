<template>
    <div class="ccomunes-lesson-editor rounded-2xl border border-[#dfd5c7] bg-white shadow-sm overflow-hidden">
        <!-- Barra institucional de herramientas para el docente -->
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-[#e6dfd5] bg-gradient-to-r from-[#f7f2eb] via-[#fbf9f5] to-[#eef6f0] px-4 py-3">
            <div class="flex items-center gap-2">
                <span class="inline-flex items-center gap-1.5 rounded-lg bg-[#116728] px-3 py-1.5 text-xs font-bold text-white shadow-sm">
                    <svg class="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                        <path d="M12 5v14M5 12h14" stroke-linecap="round" />
                    </svg>
                    Añadir a la lección:
                </span>
            </div>
            <div class="flex flex-wrap items-center gap-1.5">
                <button
                    type="button"
                    class="ccomunes-block-btn"
                    @click="insertQuickBlock('markdown')"
                >
                    <span>¶</span> Párrafo
                </button>
                <button
                    type="button"
                    class="ccomunes-block-btn"
                    @click="insertQuickBlock('header')"
                >
                    <span>H</span> Título
                </button>
                <button
                    type="button"
                    class="ccomunes-block-btn"
                    @click="insertQuickBlock('list')"
                >
                    <span>•</span> Lista
                </button>
                <button
                    type="button"
                    class="ccomunes-block-btn"
                    @click="insertQuickBlock('upload')"
                >
                    <span>📎</span> Archivo / Video / PDF
                </button>
                <button
                    type="button"
                    class="ccomunes-block-btn"
                    @click="insertQuickBlock('table')"
                >
                    <span>⊞</span> Tabla
                </button>
                <button
                    type="button"
                    class="ccomunes-block-btn"
                    @click="insertQuickBlock('quiz')"
                >
                    <span>?</span> Cuestionario
                </button>
                <button
                    type="button"
                    class="ccomunes-block-btn"
                    @click="insertQuickBlock('assignment')"
                >
                    <span>✎</span> Tarea
                </button>
            </div>
        </div>

        <!-- Área de redacción de la lección -->
        <div
            ref="holderRef"
            class="bn-editor ProseMirror prose prose-table:table-fixed prose-td:p-2 prose-th:p-2 prose-td:border prose-th:border prose-td:border-outline-gray-2 prose-th:border-outline-gray-2 prose-td:relative prose-th:relative prose-th:bg-surface-gray-2 prose-sm max-w-none !whitespace-normal px-6 py-5 min-h-[260px]"
        ></div>
    </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import EditorJS from '@editorjs/editorjs'
import DragDrop from 'editorjs-drag-drop'
import { enablePlyr, getEditorTools, getEditorTunes } from '@/utils'

const props = defineProps({
	uploadContext: {
		type: Object,
		default: () => ({}),
	},
})

const emit = defineEmits(['change'])

const holderRef = ref(null)
let editor = null

// Clicking the empty area below the last block (the redactor's bottom padding)
// drops the caret into a fresh block (or focuses the last one if it's already
// empty) so you can keep writing without hunting for the "+" handle. Detect
// "below the last block" geometrically (click Y past the last block's bottom)
// so it works regardless of which element receives the click.
function insertQuickBlock(type) {
    if (!editor) return
    const count = editor.blocks.getBlocksCount()
    const last = count > 0 ? editor.blocks.getBlockByIndex(count - 1) : null
    const targetIndex = last && last.isEmpty ? count - 1 : count
    if (last && last.isEmpty) {
        editor.blocks.delete(targetIndex)
    }
    editor.blocks.insert(type, {}, {}, targetIndex, true)
    editor.caret.setToBlock(targetIndex, 'start')
}

function handleBelowLastBlockClick(e) {
	if (!editor) return
	const blocks = holderRef.value?.querySelectorAll('.ce-block')
	if (!blocks?.length) return
	const lastBottom = blocks[blocks.length - 1].getBoundingClientRect().bottom
	if (e.clientY <= lastBottom) return
	const count = editor.blocks.getBlocksCount()
	const last = editor.blocks.getBlockByIndex(count - 1)
	if (last?.isEmpty) {
		editor.caret.setToBlock(count - 1, 'end')
	} else {
		// Insert a default block at the end and move the caret into it.
		editor.blocks.insert('markdown', {}, {}, count, true)
	}
}

// Keep one empty block at the very end so there's always something below the
// last bit of content to hover (surfacing the +/⋮⋮ toolbar) and click into.
// It's synthetic: stripped from save() output, and its own insertion is
// suppressed so it never marks the lesson dirty or triggers an autosave.
let suppressChange = false

function isEmptyTextBlock(block) {
	if (block?.type !== 'markdown' && block?.type !== 'paragraph') return false
	const text = block?.data?.text
	return (
		text == null ||
		String(text)
			.replace(/<br\s*\/?>/gi, '')
			.trim() === ''
	)
}


const undoStack = ref([])
const redoStack = ref([])
let isRestoringHistory = false

async function pushHistorySnapshot() {
    if (!editor || isRestoringHistory) return
    try {
        const saved = await editor.save()
        const snap = JSON.stringify(saved.blocks || [])
        if (undoStack.value.length === 0 || undoStack.value[undoStack.value.length - 1] !== snap) {
            undoStack.value.push(snap)
            if (undoStack.value.length > 40) undoStack.value.shift()
            redoStack.value = []
        }
    } catch (e) {}
}

async function handleUndo() {
    if (!editor || undoStack.value.length <= 1) return
    isRestoringHistory = true
    try {
        const current = undoStack.value.pop()
        redoStack.value.push(current)
        const prev = JSON.parse(undoStack.value[undoStack.value.length - 1])
        await editor.render({ blocks: prev })
        emit('change')
        setTimeout(attachBlockDeleteButtons, 80)
    } finally {
        isRestoringHistory = false
    }
}

async function handleRedo() {
    if (!editor || redoStack.value.length === 0) return
    isRestoringHistory = true
    try {
        const nextSnap = redoStack.value.pop()
        undoStack.value.push(nextSnap)
        await editor.render({ blocks: JSON.parse(nextSnap) })
        emit('change')
        setTimeout(attachBlockDeleteButtons, 80)
    } finally {
        isRestoringHistory = false
    }
}

function insertNewParagraphAtEnd() {
    if (!editor) return
    const count = editor.blocks.getBlocksCount()
    editor.blocks.insert('paragraph', { text: '' }, {}, count, true)
    setTimeout(() => {
        editor.caret.setToBlock(count, 'start')
        attachBlockDeleteButtons(); pushHistorySnapshot()
    }, 50)
}


function enhanceEditorBlocksVisuals() {
    if (!holderRef.value || !editor) return
    const blockEls = holderRef.value.querySelectorAll('.ce-block')
    blockEls.forEach((el, index) => {
        const blockApi = editor.blocks.getBlockByIndex(index)
        if (!blockApi) return

        // A) Si un bloque image contiene un .ppt, .pptx, .doc, .docx o .pdf, reemplazar <img> roto por tarjeta de archivo
        const brokenImgs = el.querySelectorAll('img')
        brokenImgs.forEach((img) => {
            const src = (img.getAttribute('src') || '').trim()
            if (/\.(pptx?|docx?|xlsx?|pdf)(\?.*)?$/i.test(src)) {
                const fileName = decodeURIComponent(src.split('/').pop().split('?')[0])
                const wrapper = document.createElement('div')
                wrapper.className = 'flex items-center justify-between gap-3 rounded-lg border border-amber-200 bg-amber-50/70 p-3 my-2'
                wrapper.innerHTML = `
                    <div class="flex items-center gap-3 min-w-0">
                        <span class="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-amber-600 text-xs font-bold text-white uppercase">${fileName.split('.').pop()}</span>
                        <div class="min-w-0">
                            <p class="truncate text-sm font-semibold text-gray-900">${fileName}</p>
                            <p class="text-xs text-gray-500">Presentación / Documento adjunto de la sesión</p>
                        </div>
                    </div>
                    <a href="${src}" target="_blank" download class="shrink-0 rounded-md bg-gray-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-gray-800">Descargar / Abrir</a>
                `
                img.replaceWith(wrapper)
            }
        })

        // B) Si es un bloque de tarea (assignment) y está vacío visualmente en el editor, dibujar su tarjeta
        if (blockApi.name === 'assignment') {
            const contentHost = el.querySelector('.ce-block__content')
            if (contentHost && !contentHost.querySelector('.ccomunes-editor-task-card') && !contentHost.textContent.trim()) {
                blockApi.save().then((savedBlock) => {
                    const taskId = savedBlock?.data?.assignment || 'Tarea asignada'
                    const card = document.createElement('div')
                    card.className = 'ccomunes-editor-task-card rounded-lg border border-blue-200 bg-blue-50/60 p-4 my-2'
                    card.innerHTML = `
                        <div class="flex items-center justify-between">
                            <div class="flex items-center gap-2">
                                <span class="inline-flex items-center rounded bg-blue-600 px-2 py-0.5 text-xs font-semibold text-white">📝 Tarea de la lección</span>
                                <span class="text-sm font-semibold text-gray-900">${taskId}</span>
                            </div>
                            <span class="text-xs text-blue-700 font-medium">Visible para el estudiante</span>
                        </div>
                    `
                    contentHost.appendChild(card)
                }).catch(() => {})
            }
        }
    })
}

function attachBlockDeleteButtons() {
	enhanceEditorBlocksVisuals()
	pushHistorySnapshot()
    if (!holderRef.value || !editor) return
    const blockEls = holderRef.value.querySelectorAll('.ce-block')
    blockEls.forEach((el, index) => {
        const blockApi = editor.blocks.getBlockByIndex(index)
        if (!blockApi) return
        const clone = el.cloneNode(true)
        clone.querySelectorAll('.ccomunes-delete-block-btn, .ce-toolbar, .ce-settings').forEach((n) => n.remove())
        const textContent = (clone.textContent || '').replace(/[\u200B-\u200D\uFEFF]/g, '').trim()
        const hasMediaOrWidget = Boolean(
            clone.querySelector('img, video, audio, iframe, table, .video-player, [data-assignment], .ccomunes-assessment-preview')
        )
        const isEmptyVisual = blockApi.isEmpty || (!textContent && !hasMediaOrWidget)
        let btn = el.querySelector('.ccomunes-delete-block-btn')
        if (isEmptyVisual) {
            if (btn) btn.remove()
            return
        }
        el.classList.add('relative', 'group/block')
        if (!btn) {
            btn = document.createElement('button')
            btn.type = 'button'
            btn.className = 'ccomunes-delete-block-btn'
            btn.title = 'Eliminar este bloque'
            btn.innerHTML = '<span>🗑</span> Eliminar'
            el.appendChild(btn)
        }
        btn.onclick = (e) => {
            e.preventDefault()
            e.stopPropagation()
            const currentBlocks = Array.from(holderRef.value?.querySelectorAll('.ce-block') || [])
            const currentIdx = currentBlocks.indexOf(el)
            if (currentIdx !== -1 && editor) {
                editor.blocks.delete(currentIdx)
                emit('change')
                setTimeout(attachBlockDeleteButtons, 50)
            }
        }
    })
}

function ensureTrailingBlock() {
	if (!editor) return
	const count = editor.blocks.getBlocksCount()
	if (!count) return
	const last = editor.blocks.getBlockByIndex(count - 1)
	if (last && !last.isEmpty) {
		suppressChange = true
		// Append at the end without stealing the caret from where the user is.
		editor.blocks.insert('markdown', {}, {}, count, false)
	}
}

onMounted(() => {
	editor = new EditorJS({
		holder: holderRef.value,
		tools: getEditorTools(false, props.uploadContext),
		tunes: getEditorTunes(),
		defaultBlock: 'markdown',
		i18n: {
            direction: document.documentElement.dir === 'rtl' ? 'rtl' : 'ltr',
            messages: {
                ui: {
                    blockTunes: {
                        toggler: {
                            'Click to tune': 'Haz clic para configurar el bloque',
                            'or drag to move': 'o arrastra para reordenar',
                        },
                    },
                    inlineToolbar: {
                        converter: {
                            'Convert to': 'Convertir bloque a',
                        },
                    },
                    toolbar: {
                        toolbox: {
                            Add: 'Agregar contenido a la lección',
                            Filter: 'Buscar tipo de contenido...',
                            'Nothing found': 'No se encontró ese bloque',
                        },
                    },
                    popover: {
                        Filter: 'Buscar herramienta...',
                        'Nothing found': 'Sin resultados',
                    },
                },
                toolNames: {
                    Text: 'Párrafo de lectura',
                    Heading: 'Título de sección',
                    List: 'Lista (viñetas o numerada)',
                    Upload: 'Subir archivo, video o PDF',
                    Table: 'Tabla comparativa',
                    Quiz: 'Cuestionario evaluado',
                    Assignment: 'Tarea o actividad práctica',
                    Program: 'Ejercicio práctico',
                    CodeBox: 'Bloque de código / texto preformateado',
                    Bold: 'Negrita',
                    Italic: 'Cursiva',
                    Link: 'Enlace web',
                },
                blockTunes: {
                    delete: {
                        Delete: 'Eliminar bloque',
                        'Click to delete': 'Confirmar eliminación',
                    },
                    moveUp: {
                        'Move up': 'Subir bloque',
                    },
                    moveDown: {
                        'Move down': 'Bajar bloque',
                    },
                },
            },
        },
		onReady: () => {
			// onReady can fire after the component unmounted (fast nav / deleting
			// the open lesson); by then onBeforeUnmount has nulled `editor`. Bail
			// so we don't call `new DragDrop(null)`, whose constructor reads
			// editor.configuration and throws.
			if (!editor) return
			// Native EditorJS block menu (the ⋮⋮ settings button → Convert to
			// H1/H2/…, Move up/down, Delete) plus editorjs-drag-drop, which makes
			// that settings button a drag handle so blocks reorder by dragging.
			new DragDrop(editor)
                        setTimeout(attachBlockDeleteButtons, 100)
			holderRef.value?.addEventListener('click', handleBelowLastBlockClick)
		},
		onChange: async () => {
			enablePlyr()
			// Don't propagate (or autosave) our own synthetic trailing block.
			if (suppressChange) suppressChange = false
			else emit('change')
			ensureTrailingBlock()
                        setTimeout(attachBlockDeleteButtons, 50)
		},
	})
})

onBeforeUnmount(() => {
	holderRef.value?.removeEventListener('click', handleBelowLastBlockClick)
	const instance = editor
	editor = null
	instance?.isReady.then(() => instance.destroy()).catch(() => {})
})

defineExpose({
	// All editor-instance access below is null-guarded: a debounced parent
	// autosave can call these after onBeforeUnmount has nulled `editor`.
	isReady: () => editor?.isReady ?? Promise.resolve(),
	render: async (data) => {
		if (!editor) return
		await editor.render(data)
		ensureTrailingBlock()
                        setTimeout(attachBlockDeleteButtons, 50)
	},
	save: async () => {
		if (!editor) return null
		const data = await editor.save()
		// Drop the synthetic trailing empty block so it's never persisted.
		if (
			data.blocks.length &&
			isEmptyTextBlock(data.blocks[data.blocks.length - 1])
		) {
			data.blocks = data.blocks.slice(0, -1)
		}
		return data
	},
	// Put a blinking caret in the editor, ready to type. Prefers EditorJS's own
	// placement, but falls back to the first editable element when the boundary
	// block isn't focusable (e.g. a lesson that opens on a video embed).
	focus: (atEnd = false) => {
		if (!editor) return
		editor.caret?.focus(atEnd)
		if (holderRef.value?.contains(document.activeElement)) return
		holderRef.value
			?.querySelector('.codex-editor__redactor [contenteditable="true"]')
			?.focus()
	},
})
</script>

<!-- Editor chrome styles live in src/styles/blockEditor.css (global on
     purpose: EditorJS renders outside Vue's scope-attribute reach). -->



