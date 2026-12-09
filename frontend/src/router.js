import { createRouter, createWebHistory } from 'vue-router'
import { call } from 'frappe-ui'
import { usersStore } from './stores/user'
import { sessionStore } from './stores/session'
import { useSettings } from './stores/settings'
import { getLmsBasePath, getLmsRoute } from './utils/basePath'
import { routes } from './routes'

// Run the fresh-site-admin persona check at most once per app load.
let personaChecked = false

async function shouldCapturePersona() {
	const captured = await call('frappe.client.get_single_value', {
		doctype: 'LMS Settings',
		field: 'persona_captured',
	})
	if (captured) return false
	const courseCount = await call('frappe.client.get_count', {
		doctype: 'LMS Course',
		filters: {
			title: ['not like', '%A guide to Frappe Learning%'],
		},
	})
	return !courseCount
}

let router = createRouter({
	history: createWebHistory(`/${getLmsBasePath()}`),
	routes,
})

export async function guardNavigation(to, from, next) {
	// Query- or hash-only navigations stay on the page already passed the checks
	// below. `from.name` must be set, or the initial navigation (from
	// START_LOCATION) to an unnamed route would skip the checks entirely.
	if (from.name && to.name === from.name && to.path === from.path) {
		return next()
	}

	const { userResource } = usersStore()
	let { isLoggedIn } = sessionStore()
	const { settings } = useSettings()

	try {
		if (isLoggedIn) {
			await userResource.promise
		}
	} catch (error) {
		isLoggedIn = false
	}

	// El módulo de asistencia requiere una sesión y un rol autorizado.
     // El manual docente es exclusivo para instructores, moderadores y administradores/soporte.
     if (to.name === 'TeacherManual') {
         if (!isLoggedIn) {
             const redirectTo = getLmsRoute(to.fullPath)
             const query = new URLSearchParams({ 'redirect-to': redirectTo })
             window.location.href = `/login?${query.toString()}`
             return
         }

         const canViewTeacherManual = Boolean(
             userResource.data?.is_instructor ||
             userResource.data?.is_moderator ||
             userResource.data?.is_system_manager ||
             userResource.data?.is_administrator
         )

         if (!canViewTeacherManual) {
             return next({ name: 'Home' })
         }
     }

     // El mÃ³dulo de asistencia requiere una sesiÃ³n y un rol autorizado.
     if (to.name === 'Attendance') {
         if (!isLoggedIn) {
             const redirectTo = getLmsRoute(to.fullPath)
             const query = new URLSearchParams({ 'redirect-to': redirectTo })
             window.location.href = `/login?${query.toString()}`
             return
         }

         const canManageAttendance = Boolean(
             userResource.data?.is_instructor ||
             userResource.data?.is_moderator ||
             userResource.data?.is_system_manager ||
             userResource.data?.is_administrator
         )

         if (!canManageAttendance) {
             return next({ name: 'Home' })
         }
     }

     // El panel de aprobación Yape es exclusivo para moderadores y administradores.
	if (to.name === 'YapeApprovals') {
	    if (!isLoggedIn) {
	        const redirectTo = getLmsRoute(to.fullPath)
	        const query = new URLSearchParams({ 'redirect-to': redirectTo })
	        window.location.href = `/login?${query.toString()}`
	        return
	    }

	    const canReviewYape = Boolean(
	        userResource.data?.is_moderator ||
	        userResource.data?.is_system_manager ||
	        userResource.data?.is_administrator
	    )

	    if (!canReviewYape) {
	        return next({ name: 'Home' })
	    }
	}

	if (!isLoggedIn) {
		if (to.name == 'Home') router.push({ name: 'Courses' })

		await settings.promise
		if (!settings.data.allow_guest_access) {
			const redirectTo = getLmsRoute(to.fullPath)
			const query = new URLSearchParams({ 'redirect-to': redirectTo })
			window.location.href = `/login?${query.toString()}`
			return
		}
	}

	if (
		isLoggedIn &&
		!personaChecked &&
		to.name !== 'PersonaForm' &&
		userResource.data?.is_system_manager &&
		!userResource.data?.developer_mode
	) {
		personaChecked = true
		try {
			if (await shouldCapturePersona()) {
				return next({ name: 'PersonaForm' })
			}
		} catch (_) {
			// Fail open: a transient API error must not block navigation.
		}
	}

	return next()
}

router.beforeEach(guardNavigation)

export default router
