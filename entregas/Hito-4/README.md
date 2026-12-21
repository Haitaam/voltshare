# Entrega Hito 4 — Despliegue Continuo, Reconciler y Seguridad

Dossier oficial del Hito 4 de VoltShare. El enlace de entrega apunta a esta carpeta:

```text
https://github.com/Haitaam/voltshare/tree/main/entregas/Hito-4
```

Estado real: **CD verificado end-to-end en GitHub Actions y Azure**. Los tres contenedores están desplegados y healthy en la VM del Hito 3. La entrega académica se mantiene como PR abierto para revisión de la profesora.

## Estructura

```text
Hito-4/
├── README.md
├── docs/
│   ├── arquitectura-cicd.md
│   ├── reconciler.md
│   ├── seguridad-oidc-rbac.md
│   ├── runner-privado.md
│   ├── despliegue-ghcr.md
│   ├── healthchecks-rollback.md
│   ├── persistencia.md
│   └── rgpd.md
├── evidence/
│   ├── github-actions.md
│   ├── azure-vm.md
│   ├── validaciones.md
│   └── requisitos.md
└── config/
    ├── cd.yml
    ├── compose.deploy.yaml
    ├── deploy-hito4.sh
    ├── validate_hito4.py
    └── test_hito4_cd.py
```

## Resumen de requisitos

| Requisito oficial | Estado | Evidencia principal |
|---|---|---|
| `cd.yml` tras CI en `main` | COMPLETO | [Evidencias GitHub Actions](evidence/github-actions.md) |
| Despliegue desde GHCR | COMPLETO | [Despliegue GHCR](docs/despliegue-ghcr.md) |
| Rolling/actualización inmutable | COMPLETO | [Healthchecks y rollback](docs/healthchecks-rollback.md) |
| Auditoría `terraform plan -detailed-exitcode` | COMPLETO | [Reconciler](docs/reconciler.md) |
| Secrets y mínimo privilegio | COMPLETO | [OIDC y RBAC](docs/seguridad-oidc-rbac.md) |
| RGPD y región UE | COMPLETO como residencia documentada | [RGPD](docs/rgpd.md) |

## Ejecuciones reales

- Run CD que completó auditoría y deploy por primera vez: [`50413093737`](https://github.com/Haitaam/voltshare/actions/runs/50413093737).
- Run CD final tras publicar evidencias: [`50663935548`](https://github.com/Haitaam/voltshare/actions/runs/50663935548).

Ambos terminaron con los jobs `Auditoría Reconciler` y `Deploy desde GHCR` en `success`.

## Limitaciones documentadas

- El runner self-hosted se registró en la **VM existente** del Hito 3, no en una VM dedicada. Es la alternativa económica; comparte host con Docker y los volúmenes SQLite.
- No se abrieron IP públicas ni reglas de red nuevas.
- Hito 3 sigue pendiente de su evidencia de `terraform destroy`; este dossier no la incluye.
- No se muestran secretos, tokens ni valores sensibles.

No se han inventado capturas ni resultados: las evidencias son logs y salidas reales saneadas.
