# Arquitectura Técnica e Implementación — Ccomunes LMS

## 1. Visión General y Stack Tecnológico
- **Backend:** Python 3.11+ / Frappe Framework v15+ / Frappe LMS / MariaDB / Redis (`ccomunes-pa42-frappe-1`, sitio `ccomunes.localhost`).
- **Frontend:** Vue 3 (`<script setup>`), Vite 5, Tailwind CSS y `frappe-ui`.
- **Alcance e Identidad:** 100% localizado al español con identidad **Ccomunes** e integración activa de **Google Meet** (integración API automatizada con Google Meet; las integraciones API directas de Zoom y Microsoft Teams no están activadas por restricciones de sus cuentas gratuitas al no habilitar credenciales API, Client ID ni claves secretas, aunque ambas plataformas pueden usarse pegando manualmente el enlace de invitación de la videollamada).

## 2. Módulo de Revisión de Evaluaciones y Recalibración

### 2.1 DocType `LMS Grade Review Request`
Creado y asegurado dinámicamente mediante `lms.lms.grade_review.ensure_grade_review_doctype()`:
- `course` (Link `LMS Course`), `student` (Link `User`), `student_name` (Data)
- `evaluation_type` (Select: `Tarea`, `Cuestionario`, `Nota Final / Acta`), `evaluation_reference` (Data)
- `current_grade` (Float), `requested_reason` (Long Text), `student_evidence_files` (JSON), `student_evidence_links` (Small Text)
- `status` (Select: `Pendiente`, `Corregida`, `Ratificada`), `reviewed_by` (Link `User`), `reviewed_at` (Datetime)
- `updated_grade` (Float), `teacher_response` (Long Text), `teacher_evidence_files` (JSON), `teacher_evidence_links` (Small Text)

### 2.2 Endpoints API (`lms/lms/grade_review.py`)
Todos los métodos `@frappe.whitelist()` declaran **type annotations** explícitas (`str`, `float`, `str | None`) requeridas por Frappe v15+:
- `submit_grade_review_request(...)`: Registra solicitudes del estudiante en estado `Pendiente` con archivos (`/api/method/upload_file`) y enlaces.
- `get_grade_review_requests(course: str | None = None)`: Lista solicitudes por rol (docentes/administradores ven todas las de su curso resolviendo ID, `slug` o título; estudiantes ven las propias).
- `resolve_grade_review_request(...)`: Permite **Corregir** o **Ratificar** la nota, guardar respuesta/evidencias del docente y sincronizar la calificación en entregas o `LMS Enrollment`.
- `get_student_courses_for_review()`: Lista los cursos matriculados o publicados del estudiante.

### 2.3 Componentes Frontend Modificados
- `frontend/src/pages/ProfileCertificates.vue`: Vista de perfil del estudiante (`/lms/user/<usuario>/certificates`) con modal de solicitud de revisión, carga de evidencias y seguimiento de dictamen docente.
- `frontend/src/pages/Courses/CourseGradebook.vue`: Bandeja docente en **Libreta de notas** (`#gradebook`) para triage, recalibración de nota y respuesta con evidencias.

## 3. Compilación de Frontend y Caché en Docker
Ejecutar dentro del contenedor `ccomunes-pa42-frappe-1`:

    cd /workspace/frontend && NODE_OPTIONS='--max-old-space-size=2304' npx vite build --base=/assets/lms/frontend/ --minify false --sourcemap false
    cp -f /workspace/lms/public/frontend/index.html /workspace/lms/www/_lms.html
    cd /home/frappe/frappe-bench && bench --site ccomunes.localhost clear-cache && bench --site ccomunes.localhost clear-website-cache
