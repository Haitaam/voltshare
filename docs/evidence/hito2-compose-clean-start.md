# Evidencia de validación limpia de Docker Compose — Hito 2

Esta evidencia recoge salidas reales de comandos ejecutados en la raíz del repositorio. No se modificó código de aplicación ni infraestructura, no se accedió a Azure y no se ejecutó Terraform.

Fecha de la sesión: 2026-12-16.

Nota: de los logs se excluyó únicamente la línea «External URL» de Streamlit porque contiene una IP pública del entorno de laboratorio. El resto de salidas se conserva tal cual.

## Transcripción de comandos (salidas reales)

```text
=== HITO 2 CLEAN-START VALIDATION - TRANSCRIPT ===
FECHA: 2026-12-16 17:49:02

--- 1) docker compose ps -a (antes) ---
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS
exit=0

--- volumenes con nombre ANTES del arranque ---
voltshare_charging-data
voltshare_sites-data

--- docker volume inspect CreatedAt ANTES ---
voltshare_charging-data CreatedAt=2026-11-30T16:55:08Z
voltshare_sites-data CreatedAt=2026-11-30T16:55:08Z

--- 2) docker compose -f compose.yaml up --build --force-recreate -d ---
docker :  Image voltshare-charging Building 
At line:5 char:7
+ $up = docker compose -f compose.yaml up --build --force-recreate -d 2 ...
+       ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: ( Image voltshare-charging Building :String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
 Image voltshare-frontend Building 
 Image voltshare-sites Building 
#1 [internal] load local bake definitions
#1 reading from stdin 1.53kB done
#1 DONE 0.0s

#2 [sites internal] load build definition from Dockerfile
#2 transferring dockerfile: 1.71kB done
#2 DONE 0.0s

#3 [frontend internal] load build definition from Dockerfile
#3 transferring dockerfile: 1.37kB 0.0s done
#3 DONE 0.0s

#4 [charging internal] load build definition from Dockerfile
#4 transferring dockerfile: 1.81kB done
#4 DONE 0.1s

#5 [charging internal] load metadata for docker.io/library/python:3.11-slim
#5 DONE 0.6s

#6 [charging internal] load .dockerignore
#6 transferring context: 2B done
#6 DONE 0.0s

#7 [frontend internal] load .dockerignore
#7 transferring context: 2B done
#7 DONE 0.0s

#8 [sites internal] load .dockerignore
#8 transferring context: 2B done
#8 DONE 0.1s

#9 [charging internal] load build context
#9 transferring context: 743B done
#9 DONE 0.0s

#10 [sites internal] load build context
#10 transferring context: 541B done
#10 DONE 0.0s

#11 [charging builder 1/5] FROM docker.io/library/python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34
#11 resolve docker.io/library/python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34 0.0s done
#11 DONE 0.1s

#12 [frontend internal] load build context
#12 transferring context: 361B 0.0s done
#12 DONE 0.0s

#13 [charging runtime 3/5] COPY --from=builder --chown=app:app /opt/venv /opt/venv
#13 CACHED

#14 [charging runtime 2/5] RUN groupadd --system --gid 10001 app     && useradd --system --uid 10001 --gid app --home-dir /app app     && mkdir -p /data /app     && chown -R app:app /data /app
#14 CACHED

#15 [charging builder 4/5] COPY requirements.txt .
#15 CACHED

#16 [charging runtime 4/5] WORKDIR /app
#16 CACHED

#17 [charging builder 5/5] RUN pip install --no-cache-dir -r requirements.txt
#17 CACHED

#18 [frontend runtime 2/5] RUN groupadd --system --gid 10001 app     && useradd --system --uid 10001 --gid app --home-dir /app app     && mkdir -p /app     && chown -R app:app /app
#18 CACHED

#19 [frontend runtime 4/5] WORKDIR /app
#19 CACHED

#20 [frontend builder 5/5] RUN pip install --no-cache-dir -r requirements.txt
#20 CACHED

#21 [frontend runtime 3/5] COPY --from=builder --chown=app:app /opt/venv /opt/venv
#21 CACHED

#22 [frontend builder 4/5] COPY requirements.txt .
#22 CACHED

#23 [charging runtime 5/5] COPY --chown=app:app src/ ./src/
#23 CACHED

#24 [frontend runtime 5/5] COPY --chown=app:app src/ ./src/
#24 CACHED

#25 [sites runtime 4/5] WORKDIR /app
#25 CACHED

#26 [sites builder 5/5] RUN pip install --no-cache-dir -r requirements.txt
#26 CACHED

#27 [sites builder 4/5] COPY requirements.txt .
#27 CACHED

#28 [sites runtime 2/5] RUN groupadd --system --gid 10001 app     && useradd --system --uid 10001 --gid app --home-dir /app app     && mkdir -p /data /app     && chown -R app:app /data /app
#28 CACHED

#29 [frontend builder 2/5] RUN python -m venv /opt/venv
#29 CACHED

#30 [frontend builder 3/5] WORKDIR /app
#30 CACHED

#31 [sites runtime 3/5] COPY --from=builder --chown=app:app /opt/venv /opt/venv
#31 CACHED

#32 [sites runtime 5/5] COPY --chown=app:app src/ ./src/
#32 CACHED

#33 [frontend] exporting to image
#33 exporting layers done
#33 exporting manifest sha256:aa8caaa37630d8222f3f85a481e2667a1c2fbb9456fcfa3215a34b364360e55c done
#33 exporting config sha256:a21ff93315e210e07fa4564aad48b3de87df7d56e291dc6d6bbb4be0ed980edf 0.0s done
#33 exporting attestation manifest sha256:8c955ccbba2f85b3d0731d7bfed5a4a7c4b648b27989765d8e169f9f71ae2ea3
#33 exporting attestation manifest sha256:8c955ccbba2f85b3d0731d7bfed5a4a7c4b648b27989765d8e169f9f71ae2ea3 0.1s done
#33 exporting manifest list sha256:f63bb1009f5eccb21ede93320330afdf9d20f145527ff22f917fcd1481aa3659
#33 exporting manifest list sha256:f63bb1009f5eccb21ede93320330afdf9d20f145527ff22f917fcd1481aa3659 0.1s done
#33 naming to docker.io/library/voltshare-frontend:latest 0.0s done
#33 unpacking to docker.io/library/voltshare-frontend:latest
#33 unpacking to docker.io/library/voltshare-frontend:latest 0.0s done
#33 DONE 0.3s

#34 [charging] exporting to image
#34 exporting layers done
#34 exporting manifest sha256:516b5282fb715522852a7ce5f4a0c688eef50ba14f1867e1bc0f661d6232a0f2 done
#34 exporting config sha256:820095da023c137f90aad125a0c08464bc155f21ff3908df3fd3cf136970a9b8 done
#34 exporting attestation manifest sha256:af48d41ce50f1fddb50a2a682b808874d1cf268db82f39eb4a6ffd11f821d50e 0.1s done
#34 exporting manifest list sha256:d4220680f0abb6024141671e0f213b7399509bf89dec917c673747901714af3d 0.1s done
#34 naming to docker.io/library/voltshare-charging:latest 0.0s done
#34 unpacking to docker.io/library/voltshare-charging:latest 0.0s done
#34 DONE 0.3s

#35 [sites] exporting to image
#35 exporting layers done
#35 exporting manifest sha256:abe962a3c4c8da3da1cecce0924937680b6e64e83249f36b364b4c984af0ab50 done
#35 exporting config sha256:31c98a381cc76e3dd6a340b1fac62a943d223e86616754f7205564eb5a66ef3a 0.0s done
#35 exporting attestation manifest sha256:c4b3989192e8dc286d01d71df376551d3f81a9122c5277696091e7c354a0e29b 0.1s done
#35 exporting manifest list sha256:4583aa04c11fddf26e8400de9c34889035291aa4ae072fd2c416524add9dc697 0.1s done
#35 naming to docker.io/library/voltshare-sites:latest done
#35 unpacking to docker.io/library/voltshare-sites:latest 0.0s done
#35 DONE 0.3s

#36 [frontend] resolving provenance for metadata file
#36 ...

#37 [charging] resolving provenance for metadata file
#37 DONE 0.1s

#36 [frontend] resolving provenance for metadata file
#36 DONE 0.1s

#38 [sites] resolving provenance for metadata file
#38 DONE 0.0s
 Image voltshare-sites Built 
 Image voltshare-charging Built 
 Image voltshare-frontend Built 
 Network voltshare_voltshare-net Creating 
 Network voltshare_voltshare-net Created 
 Container voltshare-sites-1 Creating 
 Container voltshare-sites-1 Created 
 Container voltshare-charging-1 Creating 
 Container voltshare-charging-1 Created 
 Container voltshare-frontend-1 Creating 
 Container voltshare-frontend-1 Created 
 Container voltshare-sites-1 Starting 
 Container voltshare-sites-1 Started 
 Container voltshare-sites-1 Waiting 
 Container voltshare-sites-1 Healthy 
 Container voltshare-charging-1 Starting 
 Container voltshare-charging-1 Started 
 Container voltshare-charging-1 Waiting 
 Container voltshare-charging-1 Healthy 
 Container voltshare-frontend-1 Starting 
 Container voltshare-frontend-1 Started
exit=0

--- 3) espera a healthcheck: resultado ---
all_running_and_healthy=True (polls=1)

--- docker compose ps (final) ---
NAME                   IMAGE                COMMAND                  SERVICE    CREATED          STATUS                    PORTS
voltshare-charging-1   voltshare-charging   "sh -c 'exec uvicorn�Ǫ"   charging   22 seconds ago   Up 15 seconds (healthy)   0.0.0.0:8002->8002/tcp, [::]:8002->8002/tcp
voltshare-frontend-1   voltshare-frontend   "sh -c 'exec streaml�Ǫ"   frontend   22 seconds ago   Up 10 seconds (healthy)   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
voltshare-sites-1      voltshare-sites      "sh -c 'exec uvicorn�Ǫ"   sites      22 seconds ago   Up 21 seconds (healthy)   0.0.0.0:8001->8001/tcp, [::]:8001->8001/tcp

--- docker inspect: Id, Created, StartedAt, Health ---
voltshare-sites-1 3cdb04d77b93a0dd9eb058f0fb63125e43698690f192d5ebe4f95eeefc010a5d|2026-12-16T16:49:14.019617727Z|2026-12-16T16:49:14.44456364Z|healthy
voltshare-charging-1 5c833741d5d2e71b64d98a943473b5a81279f9aa0d1fbe62d0e4e22379c07f6b|2026-12-16T16:49:14.159260232Z|2026-12-16T16:49:20.343500783Z|healthy
voltshare-frontend-1 c6de8f1e6deda715f82f5333aa0c9f38082fbb200c7ba42ebf556099afb2b550|2026-12-16T16:49:14.296934136Z|2026-12-16T16:49:26.140093999Z|healthy

--- 4) endpoints HTTP ---
http://localhost:8001/health STATUS=200 TYPE=application/json BODY={"service":"sites","status":"ok"}
http://localhost:8002/health STATUS=200 TYPE=application/json BODY={"service":"charging","status":"ok"}
http://localhost:8501/ STATUS=200 TYPE=text/html; charset=utf-8 BODY=<!--
 Copyright (c) Streamlit Inc. (2018-2022) Snowflake Inc. (2022-2026)

 Licensed under the Apache License, Version 2.0 (the "License");
 you may not use this file except in compliance with the Lic

--- 5) volumenes despues del arranque ---
voltshare_charging-data
voltshare_sites-data
voltshare_charging-data CreatedAt=2026-11-30T16:55:08Z
voltshare_sites-data CreatedAt=2026-11-30T16:55:08Z

--- mounts por contenedor ---
voltshare-sites-1 volume voltshare_sites-data -> /data
voltshare-charging-1 volume voltshare_charging-data -> /data
voltshare-frontend-1 sin montajes

--- logs: lineas de arranque (sin IP externa) ---
charging-1  | INFO:     Application startup complete.
charging-1  | INFO:     Uvicorn running on http://0.0.0.0:8002 (Press CTRL+C to quit)
sites-1     | INFO:     Application startup complete.
sites-1     | INFO:     Uvicorn running on http://0.0.0.0:8001 (Press CTRL+C to quit)
frontend-1  |   You can now view your Streamlit app in your browser.
frontend-1  |   Local URL: http://localhost:8501
lineas_sospechosas=0

```

## Apagado y persistencia (salidas reales)

```text
--- 8) docker compose down (sin -v) ---
docker :  Container voltshare-frontend-1 Stopping 
At line:6 char:9
+ $down = docker compose -f compose.yaml down 2>&1 | Out-String
+         ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    + CategoryInfo          : NotSpecified: ( Container volt...end-1 Stopping :String) [], RemoteException
    + FullyQualifiedErrorId : NativeCommandError
 
 Container voltshare-frontend-1 Stopped 
 Container voltshare-frontend-1 Removing 
 Container voltshare-frontend-1 Removed 
 Container voltshare-charging-1 Stopping 
 Container voltshare-charging-1 Stopped 
 Container voltshare-charging-1 Removing 
 Container voltshare-charging-1 Removed 
 Container voltshare-sites-1 Stopping 
 Container voltshare-sites-1 Stopped 
 Container voltshare-sites-1 Removing 
 Container voltshare-sites-1 Removed 
 Network voltshare_voltshare-net Removing 
 Network voltshare_voltshare-net Removed
exit=0

--- 9) volumenes tras docker compose down ---
voltshare_charging-data
voltshare_sites-data
voltshare_charging-data CreatedAt=2026-11-30T16:55:08Z
voltshare_sites-data CreatedAt=2026-11-30T16:55:08Z

--- ps -a tras down ---
NAME      IMAGE     COMMAND   SERVICE   CREATED   STATUS    PORTS
```
