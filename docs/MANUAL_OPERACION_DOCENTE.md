# Manual de Operación Docente — Aula Virtual CCOMUNES

## 1. Acceso y Navegación Principal
1. Ingresa al portal institucional (`http://ccomunes.localhost:8080/lms`) con tu cuenta de docente/instructor.
2. En el menú lateral o barra inferior móvil dispones de las siguientes secciones:
   - **Inicio / Cursos:** Listado de cursos asignados y vista previa pública.
   - **Cuestionarios (Quizzes):** Gestión directa de evaluaciones y bancos de preguntas.
   - **Libreta de notas / Panel:** Seguimiento de avances, entregas y calificaciones.

## 2. Configuración del Curso, Sílabo y Cronograma PDF
1. Abre tu curso desde **Cursos** y haz clic en **Configuración** o **Editor del curso**.
2. Verifica título, descripción, categoría, precio (`S/.`), imagen de portada y marca **Publicado**.
3. En **Resumen -> Material Académico — Sílabo y cronograma**, utiliza **Agregar PDF** en cada tarjeta para publicar el Sílabo y el Cronograma oficial.

## 3. Programación de Sesiones Sincrónicas, Grabaciones y Materiales
1. En **Editor del curso**, abre cada lección para registrar fecha y hora de la sesión sincrónica.
2. Ingresa el enlace de videollamada antes de la sesión y reemplázalo o complétalo con el enlace de grabación al finalizar.
3. Adjunta lecturas, diapositivas o tareas; la tabla **Calendario y Cronograma del Curso** actualizará automáticamente el estado y el contador de materiales.

## 4. Creación y Gestión de Cuestionarios (Quizzes)
1. Ingresa a **Cuestionarios** desde el menú principal o agrega un quiz dentro de una lección en **Editor del curso**.
2. Define puntaje aprobatorio, límite de intentos, preguntas y respuestas correctas.
3. Consulta los resultados consolidados en **Libreta de notas**.

## 5. Verificación de Matrículas y Pagos por Yape
1. El estudiante registra su pago Yape en la ficha del curso y el webhook valida automáticamente la notificación recibida.
2. En entorno local Windows + Docker, activa el puente de red ejecutando PowerShell como Administrador:
   `.\docker\start-yape-bridge.ps1`
3. Ante cualquier incidencia de red del teléfono receptor, verifica el registro en `/app` y habilita la matrícula en `LMS Enrollment`.

## 6. Seguimiento Académico y Certificación
1. Revisa el progreso individual y notas desde las pestañas **Panel** y **Libreta de notas** del curso.
2. Al completar las lecciones y aprobar las evaluaciones configuradas, se habilita la emisión del certificado correspondiente.

---

## Gestión de Solicitudes de Revisión de Evaluaciones

1. **Estudiante:** Desde su perfil (`/lms/user/<usuario>/certificates`), pulsa **+ Solicitar revisión de nota**, selecciona curso, evaluación, nota actual, sustento y adjunta enlaces o archivos.
2. **Docente:** En el curso, abre **Libreta de notas** (`#gradebook`), revisa las evidencias en el panel **Solicitudes de Revisión de Evaluaciones**, pulsa **Revisar y responder** y elige **Corregida** o **Ratificada** junto con su sustento escrito.
