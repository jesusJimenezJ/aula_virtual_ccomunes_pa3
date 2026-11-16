import { test, expect } from "@playwright/test";

test("B4-TEST: navegación autenticada de solo lectura", async ({ page }) => {
	const javascriptErrors: string[] = [];

	page.on("pageerror", (error) => {
		javascriptErrors.push(error.message);
	});

	const routes = [
		"/lms/courses",
		"/lms/batches",
	];

	for (const route of routes) {
		const response = await page.goto(route, {
			waitUntil: "domcontentloaded",
		});

		expect(response, `No hubo respuesta para ${route}`).not.toBeNull();
		expect(response!.status(), `HTTP incorrecto en ${route}`).toBe(200);

		await expect(page).not.toHaveURL(/\/login(?:\?|$)/);
		await expect(page.locator("body")).toBeVisible();

		const content = await page.locator("body").innerText();
		expect(content.trim().length, `Página vacía: ${route}`).toBeGreaterThan(0);
	}

	expect(
		javascriptErrors,
		"Se detectaron errores JavaScript durante la navegación"
	).toEqual([]);
});
