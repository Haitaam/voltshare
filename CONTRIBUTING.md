# Guía de contribución

VoltShare está en Hito 1: por ahora solo hay documentación, contratos y un backlog de User Stories. Todavía no hay código de aplicación. Estas reglas preparan el trabajo posterior en equipo.

## Estrategia de ramas

- `main` es la rama principal y debe mantenerse estable.
- Cada tarea se hace en una rama creada desde `main`, con un prefijo que indique el tipo de trabajo:
  - `feature/US-01-sitios-potencia` — funcionalidad de una User Story.
  - `docs/nist-analysis` — documentación.
  - `fix/descripcion-corta` — correcciones.
- Se trabaja en esa rama, se abre una Pull Request hacia `main` y se pide revisión antes de fusionar.
- La PR debe completar `.github/PULL_REQUEST_TEMPLATE.md` y referenciar el issue correspondiente con `Closes #N`.
- Después de fusionar, se elimina la rama.

## Convenciones de commits

Formato: `tipo: descripción corta`, en minúsculas y sin punto final.

| Tipo | Uso | Ejemplo |
| --- | --- | --- |
| `feat` | Funcionalidad nueva | `feat: add charger registration endpoint` |
| `fix` | Corrección de un error | `fix: reject non-positive site power` |
| `docs` | Documentación | `docs: specify REST API contracts` |
| `test` | Pruebas | `test: cover power limit violation` |
| `refactor` | Cambio interno sin cambiar comportamiento | `refactor: split scheduling helper` |
| `chore` | Herramientas o mantenimiento | `chore: add pytest configuration` |

Un commit por cambio lógico. Se evitan mensajes genéricos como `update` o `changes`. Los commits ya existentes en este repositorio siguen este formato.

## Issues y seguimiento

- Las User Stories se abren con `.github/ISSUE_TEMPLATE/user_story.md` y la etiqueta `user-story`.
- Cada historia incluye criterios de aceptación y un checklist técnico.
- Los issues se organizan por milestones (Hito 1, Hito 2 y Hito 3) y se recogen en el [tablero de GitHub Projects](https://github.com/users/Haitaam/projects/3), con vistas filtradas por hito.
- No se crean historias nuevas sin una necesidad clara: el backlog actual son las historias #1 a #8.
