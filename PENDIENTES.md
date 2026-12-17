# Pendientes

Hallazgos que aparecieron mientras se trabajaba en otra cosa. Se anotan acá para
no perderlos y para no desviar el trabajo en curso. No están priorizados entre
sí; el orden es de aparición.

---

## Del 2026-12-15 · República Dominicana

**Falta el secreto `PASSWORD_REPUBLICA_DOMINICANA` en Streamlit Cloud.** Sin
él, nadie puede entrar al perfil de gobierno de República Dominicana. Se crea
antes de publicar la rama en `main`.

**Sin clave de administrador en `pais_admin`.** Las claves de los tres centros
las crea Rodrigo, no el gobierno, así que la pestaña "Claves de centros" de
República Dominicana no funciona hasta que exista esa fila. Se crea con
`sql/admin_claves_centros.sql` si el país llega a administrar sus claves.

## Del 2026-12-08 · Honduras

**Falta crear la clave de administrador de Honduras en `pais_admin`.** Sin esa
fila nadie puede usar "Claves de centros" para Honduras. Se crea cuando Honduras
vaya a dar acceso a sus centros, con la consulta de `sql/admin_claves_centros.sql`
y solo `'Honduras'` en la lista (o `'Bolivia', 'Honduras'` si se hacen juntas).

**Falta el secreto `PASSWORD_HONDURAS` en Streamlit Cloud.** Sin él, nadie puede
entrar al perfil de gobierno de Honduras. Se crea antes de juntar la rama con
`main`.

## Del 2026-12-08 · selector de centros con nombre

**Borrado pendiente de IMSS-Bienestar: 50 TOP de 12 centros.** Son los
registros de los 21 centros retirados del formulario el 2026-12-08 (12 de ellos
tienen TOP; el último es del 2026-11-11). Siguen en la base. **Sigue esperando
el correo oficial de IMSS**: no se borra nada antes, y el borrado va con
respaldo previo (reglas 5 a 7 de CLAUDE.md). DFIMB002826 (CECOSAMA "Valle
Madero") no está en este grupo: IMSS confirmó el 2026-12-08 que sigue
participando, aunque la planilla lo marcaba "No", y queda en el formulario.

**Si falta la columna de país, los TOP de esos 21 centros ya no se reconocen
como México por su código.** La detección de país mira la lista del formulario.
En `top_registros` la columna `pais` siempre viene, así que hoy no afecta.

**Nombres de los demás formularios.** Monte Fénix y Mahanaim. Bolivia quedó
con nombres el 2026-12-10 y Perú el 2026-12-17; en Perú, 12 códigos siguen
sin nombre, entre ellos Majes (EESS16MA) y Moquegua (EESS20MO), que esperan
la confirmación de Rodrigo de sus códigos. Para cada uno: escribir
sus opciones como `<option value="CÓDIGO">CÓDIGO · Nombre</option>`, copiar el
bloque y el CSS del selector desde `index_elsalvador.html` y la línea de
`validarCentroLista()` en `enviarFormulario`, y sumarlo a `CON_NOMBRE` en
`tests/test_selector_centros.py`.

**Códigos raros en IMSS-Bienestar.** `DFIM003000` (falta la B) y `DFIBM002971`
(BM en vez de MB) no siguen el patrón de los demás. Los dos quedaron fuera de la
lista; sus registros están en la base con ese código tal cual.

## Del 2026-11-24 · Bolivia

**El motor del Base Wide se cae con una base de cero filas.** `procesar_wide()`
con un Excel sin registros termina en `AttributeError: Can only use .dt accessor
with datetimelike values`, un error técnico y no un aviso en castellano. Hoy no
se llega desde la app: con cero registros la pestaña Reportes no ofrece generar
nada. Si alguna vez se permite subir un Excel propio vacío, aparecería. Vale para
todos los países, no solo Bolivia.

**Falta crear la clave de administrador de Bolivia en `pais_admin`.** Sin esa
fila nadie puede usar "Claves de centros" para Bolivia. Se crea cuando Bolivia
vaya a dar acceso a sus centros, con la consulta de `sql/admin_claves_centros.sql`
y solo `'Bolivia'` en la lista.

## Del 2026-10-18 · credenciales y login

**Resuelto el 2026-10-19 · las cinco claves de plataforma del Grupo 4 de Perú.**
Desactivadas con autorización de Rodrigo (`activo = false`), no borradas. Esos
centros solo necesitan el formulario TOP, donde ya están. El estado previo quedó
en `backup_credenciales_grupo4_20261019`, que guarda solo código y estado, sin
las claves cifradas. Para reactivar una:
`UPDATE centro_credenciales SET activo = TRUE WHERE centro = 'EESS34AS';`

**22 centros de Perú cargan TOP y no tienen acceso a la plataforma.** Solo
EESS02SB y EESS09H lo tienen. Se le pidió a Miguel el correo institucional y el
responsable de cada uno para crear sus claves. En Ecuador pasa lo mismo con 39
centros y en México con 37.

**Los cinco centros del Grupo 4 de Perú tienen datos provisionales.**
`correo_institucional` quedó con `pendiente-XXXX@qalat.pe`, inventado porque la
columna es NOT NULL y no se tenían los correos reales. Y `responsable_nombre`
tiene el nombre del centro, no el de una persona, que es lo que hay en el resto
de la tabla. Son EESS34AS, EESS35SG, EESS36IH, EESS37BA y EESS38BV. Hay que
pedirle los datos reales a Perú y corregirlos.

**Falta una consulta de control de centros bloqueados.** Hoy ninguno lo está:
los siete que acumularon fallos entraron después. Pero nadie estaba mirando esa
bitácora, y un centro realmente bloqueado no avisaría, dejaría de intentar. La
consulta es la de INCIDENTES.md: por centro, si su último intento fue exitoso.
Conviene correrla con alguna periodicidad o incorporarla al panel.

**Resuelto el 2026-10-27 · quince intentos fallaron por texto pegado desde WhatsApp.** Es la causa más
frecuente y la que sigue sin arreglo. La solución propuesta es extraer el primer
grupo alfanumérico de lo que escriban. Requiere su entrada en `DECISIONES.md`
antes de implementarse, porque implica recortar la entrada del usuario.

**Resuelto el 2026-10-19 · filas de prueba en `centro_bitacora`.** Las doce (ids 114 a 125) se borraron con autorización de Rodrigo. Respaldo en `backup_bitacora_pruebas_20261019`, con RLS activo y permisos revocados.

**Resuelto con el módulo de claves (2026-10-27) · restricción única sobre el código de centro normalizado.** Hoy no hay
colisiones, pero nada impide insertar `csp` existiendo `CSP`. Con la comparación
insensible a mayúsculas, el `LIMIT 1` de la función elegiría una de las dos en
silencio. Un índice único sobre `upper(trim(centro))` lo cierra.

**Verificar en vivo que los cinco centros nuevos entren.** Solo se probó la
función contra la base, no el flujo completo en el navegador. Y los cinco verán
un panel vacío porque no tienen registros todavía.

**El resto de las funciones de la base sigue sin versionar.** `sql/` tiene solo
`validar_login_centro.sql`. Falta inventariar cuáles hay y bajarlas.

**Resuelto el 2026-10-19 · la regla "Claude no alcanza Supabase".** Reemplazada en `DECISIONES.md`: Claude lee por su cuenta y pide permiso para cualquier modificación.

**Próximo desarrollo: abrir la Plataforma a todos los centros.** Plan de
Rodrigo, en este orden: (1) al menos dos centros por país con acceso completo;
(2) encuesta de Rodrigo a esos centros sobre el uso; (3) módulo de gestión para
que cada gobierno asigne y administre las claves de sus centros, con
capacitación; (4) acceso para todos los centros. El objetivo es que cada centro
vea la lista de sus pacientes con TOP aplicado. Rodrigo lo considera urgente:
sin acceso, los centros vuelven a cargar TOP que ya estaban y se mantienen
errores. *2026-10-26*

Estado al 2026-10-27. Paso 1: El Salvador 8 de 8, Ecuador 2, Perú 2; México
IMSS-Bienestar y CIJ 0, porque los centros los elige cada gobierno y Rodrigo
avisa cuando los tenga. Paso 3: el módulo de claves está construido (ver
DECISIONES.md, "Cada gobierno administra las claves de sus centros"). Rodrigo
creó las cinco claves de administrador el 27 de octubre (la consulta está
comentada al final de `sql/admin_claves_centros.sql`); falta entregarlas a cada
gobierno, empezando por El Salvador. El documento que acompaña esa clave es el
"Protocolo de gestión de claves" de la carpeta local `Operativo`: una sola
plantilla para los cinco países, sin lista de centros ni firmas, que el
coordinador llena y devuelve por correo (el correo es el respaldo; decidido por
Rodrigo el 2026-10-31). Trae al final una guía rápida de la pestaña. La clave de administrador va en un mensaje aparte. A los
centros no se les manda ningún documento; todo pasa por su coordinador (decidido
por Rodrigo el 2026-10-28). La versión de Ecuador se revisa con ellos en la
próxima reunión, que Rodrigo espera tener a comienzos de noviembre; la de julio
nunca entró en vigor. El Salvador tiene un protocolo escaneado de julio que
queda reemplazado por la plantilla nueva. Pendiente menor: que el centro cambie la clave en su primer ingreso, y
una función para que el gobierno cambie su propia clave de administrador. En
`centro_credenciales` queda la fila de prueba CENTRO_PRUEBA (país 'Test',
desactivada) del 20 de julio.

## Datos

**Resuelto el 2026-10-27 · bloqueo del código distinto de la fecha de nacimiento
en Perú, Ecuador y El Salvador.** Ver `DECISIONES.md`. Falta avisar a esos tres
países que el formulario ya no deja guardar si no coinciden.

**La fecha dentro del código no se validaba como fecha.** Desde el 27 de octubre
lo impide el bloqueo del cruce con la fecha de nacimiento en los siete
formularios. Quedan los registros antiguos. Al 27 de octubre hay 12 registros
reales con un código cuya fecha no existe (mes 13, 19 o 90; día 00; año 1013 o
2200), por ejemplo los registros 457 (CET021097) y 851 (YMA). Agregar esa validación junto con
el bloqueo del cruce código-fecha de nacimiento. *2026-10-27*

**IMSS-Bienestar, primer TOP "en tratamiento".** El 26 de octubre Cinthia pidió
confirmar la etapa a 6 centros (39 pacientes: Neuman SLP 16, Sinaloa 7, Orizaba
6, Veracruzano 6, Sonora 2, Ixtlahuacan 2). Las respuestas no han llegado. Faltan
los centros ambulatorios, que se enviarán después. Neuman sigue registrando
primeros TOP "en tratamiento" en octubre. *2026-10-27*

Respuestas recibidas: Sinaloa (7 de 7 "Sí, era ingreso"), aplicada el 27 de
octubre. Faltan Neuman SLP, Orizaba, Veracruzano, Sonora e Ixtlahuacan.

**Solicitud de confirmación a los países.** Enviada el 27 de octubre a Perú (98
casos en 19 centros), Ecuador (64 en 24), El Salvador (120 en 7) y México CIJ (1),
con plazo al 11 de noviembre. IMSS-Bienestar recibe una versión aparte con solo 4
casos nuevos (dos ingresos a 35 días, código distinto de la fecha de nacimiento,
ingreso fechado en enero, seguimiento 8 días después de un TOP en tratamiento),
porque los 53 de etapa del primer TOP ya los está consultando Cinthia. Con las
respuestas, aplicar las correcciones con respaldo previo.

Dos revisiones no entraron en los Excel enviados: dos ingresos en el mismo centro
a menos de 60 días (6 en Ecuador, 1 en Perú) y seguimiento sin egreso registrado
(6 en El Salvador, 4 en Perú). Se suman en la segunda vuelta, cuando lleguen las
respuestas. *2026-10-27*

**Prueba del criterio de error grave.** Vive en `tools/errores_graves.sql`. Si
algún día pasa al panel, se mueve a `validacion_top.py` con su prueba.
*2026-10-26*

**Los 78 TOP con código distinto de la fecha de nacimiento y los 16 seguimientos
con otro código.** Hay que corregirlos hacia atrás, preguntando al centro cuál
dato es el correcto. Nada se corrige sin permiso. *2026-10-26*

**Registros duplicados.** El 27 de octubre se borraron las 39 copias viejas ya
reemplazadas por la última carga (respaldo en `backup_limpieza_20261027`). Quedan
9 grupos dudosos, 19 registros, a confirmar con los centros; mientras tanto vale
la última carga. Son, por centro y número de registro: SAI000850 (497 y 1712),
NWH (1327 y 1440), EESS03CA (un paciente que ya no figura con el código de
entonces), CET045943 (371, 502 y 1077), CMM (882 y 1184), EESS29EL (1334 y 2083),
SAI001735 (505 y 1292), CET045943 (503 y 1059) y SJA (677 y 995; en este, la
última carga trae otro año de nacimiento que los demás registros). Aparte:
SAI001735 tiene un paciente con un segundo ingreso que no es duplicado por fecha
(registros 1293 y 1207). *2026-10-27*

**De dónde vienen los duplicados, y la vía para corregir.** Clasificadas el
26 de octubre, las 49 copias de más son: 28 TOP del piloto vueltos a cargar en
la Plataforma (CMM 12, todas el 10 de julio), 10 TOP de la Plataforma vueltos a
cargar con cambios, 8 vueltos a cargar iguales y 3 que ya venían duplicados de
JotForm. 21 cambian algún dato: lo más probable es que el centro estuviera
corrigiendo, porque los formularios de corrección están en pausa. Siguen
apareciendo (12 en septiembre y octubre). Falta decidir qué vía tiene el centro
para corregir: avisar a Rodrigo, que corrige en Supabase, o reactivar los
formularios de corrección. *2026-10-26*

**Correcciones que no aparecen como duplicado.** Resuelto el 27 de octubre: se
borró la copia vieja de dos TOP vueltos a cargar, uno de CJR y otro de EESS02SB. Además hay 10 pacientes con dos ingresos en el mismo centro a menos de 60 días;
algunos pueden ser la misma carga con la fecha cambiada. Confirmar con los
centros. *2026-10-26*

**Resuelto el 2026-10-26 · campos mal migrados desde JotForm.** Salud
psicológica, días de trabajo y educación, robo y textos "nan". Ver
`INCIDENTES.md`. En la misma migración hay 9 registros (7 de El Salvador, 2 de Perú) con fecha de entrevista
posterior al día en que se cargaron, imposible; lo más probable es día y mes
invertidos. *2026-10-25*

**Resuelto el 2026-10-27, en parte · las columnas `_prom` no tenían validación de rango.** Desde el 27 de octubre los formularios bloquean los negativos; no hay máximo y los 73 valores imposibles existentes quedan como están (ver DECISIONES.md). Hay valores de 1260,
800, 700, 620 y un −2 en cantidad promedio por día. Las columnas de días sí
están validadas, estas no. *2026-09-02*

**La etapa `seguimiento1` y `seguimiento2`.** 33 registros peruanos usan esos
valores en vez de `seguimiento`, y el panel filtra por igualdad exacta de texto,
así que quedan fuera. *2026-08-28*

Revisado el 2026-10-26: no todos son seguimientos. Hasta el 27 de agosto el
formulario de Perú ofrecía Admisión, Seguimiento 1, Seguimiento 2 y Egreso, sin
"en tratamiento", así que quien aplicaba el TOP a un paciente que ya estaba en
tratamiento marcaba Seguimiento 1. Los 7 que tienen un ingreso antes pasaron a
`seguimiento` el 27 de octubre, y uno más se resolvió al borrar su copia vieja.
Ojo con los 7 que pasaron a `seguimiento`: según Rodrigo, lo más probable es
que sean TOP aplicados durante el tratamiento (`en_tratamiento`), porque el
formulario antiguo de Perú no tenía esa opción y "Seguimiento 1" se usaba para
eso. Entre el ingreso y ese TOP pasaron de 1,5 a 4,5 meses. Se incluyen en la
consulta a los centros: ¿seguía en tratamiento o ya había egresado? Si no
responden, pasan a `en_tratamiento`. *2026-10-27*

Los otros 25 (23 son el primer TOP del paciente, EESS28CI
concentra 16) se le preguntan al centro; si no responde en el plazo, pasan a
`en_tratamiento`. Propuesta presentada a la mesa el 26 de octubre.

**Los 1.115 valores de sustancias sin completar con cero.** Decisión tomada el
2026-09-02, pendiente de ejecución. Mientras no se ejecute, el denominador de
sustancias incluye registros cuyo cero es inferido. *2026-09-02*

**Sustancia principal fuera de la lista del país.** 94 registros: Tusi 28,
Tabaco 29, Metanfetamina en El Salvador 7, Crack en Perú 4, más variantes de
`Otra`. Los cargó Claude al normalizar las 130 correcciones manuales, usando
categorías del clasificador viejo que el instrumento de esos países no ofrece.
El clasificador actual los resuelve bien y el texto original está en
`otra_sust_nombre`, así que no urge tocar la base. *2026-09-02*

---

## Código

**TOP versión 2: lo que falta después de los formularios.** *2026-11-17.* Los
formularios ya piden la fecha de ingreso (DECISIONES.md, "TOP versión 2"). Queda:
- ~~Base Wide con la fecha de ingreso etiquetada.~~ Hecho el 2026-12-10.
- ~~Días desde el ingreso en la Base Wide.~~ Hecho el 2026-12-10. El TOP2 se
  mide desde la fecha de ingreso del episodio (la del TOP1).
- ~~Nombres nuevos de las etapas en `avance_centros.py`.~~ Hecho el 2026-12-10.
- ~~Regla de 30 días en la plataforma y el análisis.~~ Hecho el 2026-12-10,
  aprobado por Rodrigo ese día. Ver DECISIONES.md.
- ~~Nombres viejos de etapas en `metricas.py`, `ranking.py` y la columna
  "Etapa registrada" de "TOP sin ingreso".~~ Hecho el 2026-12-10.
- Dos fechas de ingreso con error de digitación (2026-12-10): registro 3073 de
  El Salvador (SJA) con año 20226 y registro 3067 de Ecuador (SAI000165) con
  ingreso en 2010. Los dos quedan fuera de la línea base con su motivo.
  Confirmar con los países para que los corrijan.
- ~~Decidir si "Pacientes ingresados" e "Ingresos del mes" cuentan los
  ingresos tardíos.~~ Decidido el 2026-12-10: sí, miden actividad de carga.
  Ver DECISIONES.md.

**Resuelto el 2026-12-11 · falla del formulario: la fecha de ingreso con año de
cinco cifras pasaba la validación.** *2026-12-10.* Los nueve formularios comparan la fecha de ingreso
con la de entrevista como texto (`fechaIngresoEl.value > fechaEntrevista...`).
Entre fechas `AAAA-MM-DD` eso funciona, pero el campo de fecha del navegador
acepta años de más de cuatro cifras, y "20226-12-09" queda antes que
"2026-12-09" letra por letra ("2022…" contra "2026…"). Por eso el registro 3073
de El Salvador se guardó con fecha de ingreso 20226-12-09. El campo tampoco
tiene `min` ni `max`. La corrección dentro de la app tiene el mismo hueco por
otro lado: `validar()` de `pipeline/panel/correccion.py` corta la fecha a diez
caracteres, no la entiende y se salta la comparación. Arreglo propuesto:
comparar fechas como fechas, exigir año de cuatro cifras y poner `max` con la
fecha de hoy. No se arregló en la rama `feat/top-v2-reportes`, por decisión de
Rodrigo: va en una rama propia, otro día. El análisis ya lo cubre: esas fechas quedan como "Fecha de ingreso
inválida". Arreglado en la rama `fix/fechas-formularios` (ver CHANGELOG.md,
2026-12-11). Los registros ya guardados no se tocaron: el 3073 sigue en la
lista de arriba para que El Salvador lo corrija.

**Resuelto el 2026-11-01 · corrección de registros dentro de la app.** Ver
DECISIONES.md, "Los registros se corrigen dentro de la app, con bitácora". Los
siete formularios de corrección (`correccion_top_*.html`) quedaron como un aviso
que remite a la app. *2026-11-01*

**Resuelto el 2026-11-01 · versiones abiertas y pruebas con otro Python.** Ver
DECISIONES.md, "Las versiones se fijan exactas". Quedan del punto 10 del
diagnóstico: poner caché al panel del centro.

**Postergado el 2026-11-01 · claves de país nuevas con límite de intentos**
(punto 11 del diagnóstico). Rodrigo no lo ve crítico por ahora. Hoy la clave de
país se compara con la de los secretos de Streamlit, sin límite de intentos ni
registro de fallos.

**Reglas en la base para lo que se carga.** El rol público solo puede agregar,
pero la base no revisa rangos, país ni etapa; las validaciones viven solo en el
formulario. Se pueden agregar como restricciones `NOT VALID`, que rigen para lo
nuevo sin tocar lo cargado. Requiere permiso de Rodrigo.

**Semanas en blanco en VIF y en días de trabajo y educación.** Los formularios
las suman como cero, igual que en sustancias, pero la regla no está decidida.
En trabajo y educación, además, convive con la casilla "No aplica". *2026-10-25*

**Opcional: rellenar con 0 las semanas en blanco al enviar.** En sustancias el
cálculo ya las toma como cero; rellenarlas dejaría el dato explícito en la base
sin bloquear a nadie. No se decidió hacerlo. *2026-10-25*


**Resuelto el 2026-10-27, salvo `ranking.py`.** Ocho módulos del panel filtraban la etapa a mano. `config.py`,
`kpis_centro.py`, `metricas.py`, `semaforo_seguimiento.py` y `tiempo_top.py`
comparan `etapa == 'ingreso'` por su cuenta. No se homologaron con el resto
porque su lógica no es de caracterización: cuentan aplicaciones, miden tiempos
entre TOP y arman el semáforo de seguimiento. Cada uno necesita decidirse por
separado si su unidad es el episodio o el registro. *2026-09-02*

**Ejecutado el 2026-10-27.** `metricas.py` y
`kpis_centro.py` pasan a episodios, para que la tarjeta describa la misma
población que los gráficos de abajo. `semaforo_seguimiento.py`, `tiempo_top.py` y
`config.py::continuidad_por_centro` dejan de identificar el TOP2 por la etiqueta
`etapa` y pasan a llamar a `seguimiento_core`. Los dos indicadores de seguimiento
se conservan y se distinguen por su denominador, según la entrada de
`DECISIONES.md` del 2026-09-10.


**`auto_archivo_wide()` busca rutas de otro entorno.** `/mnt/user-data/uploads`
y `/home/claude`, y se ejecuta al importar el módulo, no al llamarlo. Importar
`caract_excel` falla si no hay base presente. *2026-09-02*

**El denominador de transgresión difiere entre módulos.** `caract_excel.py`
calcula sobre válidos; `word_caract.py` y el panel sobre el total. Además
`_es_s()` trata el vacío como `False`, o sea lo cuenta como no transgresor. Hoy
son dos o tres casos, pero el criterio está desalineado. *2026-09-02*

**El panel y los reportes cuentan pacientes distintos: 127 de diferencia.**
Medido el 2026-09-02 sobre los 1.475 registros. El panel cuenta 1.199 y los
reportes 1.326.

> **Actualizado el 2026-12-10: esta entrada ya no describe el código.**
> `procesar_wide()` no toma el registro más antiguo como TOP1: arma episodios
> con `construir_episodios()` de `pipeline/validacion_top.py`, y el TOP1 de cada
> episodio es su TOP de ingreso. Los TOP sin un ingreso antes van a la hoja "TOP
> sin ingreso" (DECISIONES.md, 2026-10-30). El panel usa la misma función a
> través de `lineas_base()`, así que los dos cuentan la misma población. La
> "decisión pendiente" de abajo se cerró a favor del criterio del panel:
> DECISIONES.md, "La línea base es el TOP con etapa de ingreso, y solo ese"
> (2026-09-02). El resto se conserva como historia.

La causa: el panel filtra `etapa == 'ingreso'` comparando texto exacto, mientras
`procesar_wide()` toma el registro más antiguo de cada paciente como su TOP1,
sin mirar cómo el centro etiquetó la etapa. Hay **182 pacientes sin ningún
registro con `etapa=ingreso`**: 111 solo tienen `en_tratamiento`, 43
`seguimiento`, 21 `seguimiento1` o `seguimiento2`. El Wide los cuenta, el panel
no.

Los porcentajes se mueven poco donde hay volumen, menos de dos puntos en Perú,
Ecuador y El Salvador. En México, con 56 pacientes en el panel y 84 en el Wide,
la metanfetamina cambia 4,2 puntos y la cocaína 4,8.

**Decisión pendiente.** Alinear el panel al criterio del Wide, tomando la
primera medición de cada paciente como línea base, o alinear el Wide al del
panel y perder esos 182. El primer TOP de un paciente es su línea base aunque el
centro haya escrito mal la etapa, así que la primera opción conserva datos
válidos; a cambio, el rótulo del gráfico deja de poder decir "al ingreso" y pasa
a "primera medición".

Reproducible con `python tools/comparar_panel_wide.py <respaldo.xlsx>`.
*2026-09-02*


---

## Trabajo autorizado el 2026-09-10

**Hecho el 2026-10-27:** homologar el TOP2, renombrar el indicador operativo,
pasar las tarjetas a episodios y el literal `'Otras'` de `sustancia.py`. Ver
CHANGELOG. La prueba de humo de los reportes quedó el mismo día. Queda el
monitoreo externo.

**Lo que dejó a la vista.** El semáforo y el % de aplicación cuentan a todos los
pacientes con un primer TOP, como la cobertura; la tarjeta "Pacientes
ingresados" cuenta episodios con TOP de ingreso, como el perfil al ingreso. Donde
hay muchos primeros TOP "en tratamiento" las cifras se separan: en México el
semáforo tiene 150 pacientes y la tarjeta 98. El semáforo lo explica en su nota
("de ellos 53 sin TOP de ingreso"). Si se prefiere que el seguimiento cuente solo
a quienes tienen TOP de ingreso, es una decisión nueva para `DECISIONES.md`.

`ranking.py` sigue contando registros con `etapa == 'ingreso'` (ranking de
ingresos por centro), y el "Total" del Excel de avance suma solo las cuatro
etapas, así que no incluye los `seguimiento1/2` de Perú. *2026-10-27*

**Homologar el TOP2 en los tres módulos que lo reimplementan.**
`semaforo_seguimiento.py`, `tiempo_top.py` y `config.py::continuidad_por_centro`
pasan a `seguimiento_core`. Lo que distingue a los dos indicadores es el
denominador, no la definición de TOP2.

**Renombrar el indicador operativo.** Pasa a llamarse "% de aplicación del TOP de
seguimiento", sobre todos los ingresos del centro. El nombre "% de seguimiento"
queda reservado para la cobertura sobre los elegibles a 90 días, y en rigor
tampoco se usa ahí: esa se rotula "% de cobertura de seguimiento". Hay que
recorrer panel, Excel de avance y tarjetas de centro; el rótulo viejo aparece en
más de un lugar.

**`metricas.py` y `kpis_centro.py` pasan a episodios.** Hoy la tarjeta "Pacientes
ingresados" cuenta personas únicas y los gráficos de la misma pantalla cuentan
episodios. También hay que corregir el subtítulo "X ingresos + Y seguimientos",
que ignora `en_tratamiento` y `egreso` y por eso no suma el total que muestra la
misma tarjeta.

**`sustancia.py:183` compara contra el literal `'Otras'`.** El clasificador
devuelve `'Otra sustancia'`, así que ese filtro siempre sale vacío y el hover del
gráfico nunca muestra el desglose. El archivo ya importa la constante
`OTRA_SUSTANCIA` y la usa tres líneas más abajo. Se arregla cuando se toque otra
cosa del panel, y de paso se buscan otros literales sueltos.

**Resuelto el 2026-10-27 · prueba de humo de los reportes.** Ver `tests/README.md`. Ninguna de las 102 pruebas generaba un reporte:
verifican criterios de cálculo, no que el Word o el PPT se armen. Es la razón por
la que los cuatro defectos del 9 de septiembre los encontró Ecuador y no la suite.

**Resuelto el 2026-10-27 · los pushes no se desplegaban solos en la app TOP.** La
app se volvió a crear desde `App-TOP-3-Paises`; ver INCIDENTES.md.

**Resuelto el 2026-10-28 · rotar la llave secreta de Supabase.** La app TOP usa
ahora la llave `streamlit_top_oct2026` y la vieja se borró; ver INCIDENTES.md.

**Claves de país y token de GitHub, a la vista desde el 27 de octubre.** Las
claves de país se vieron en la misma captura que la llave secreta, y varias son
fáciles de adivinar; cambiarlas obliga a avisar a cada gobierno. El token de
GitHub que usa Claude para subir cambios se pegó en el chat: hay que revocarlo
en https://github.com/settings/tokens y, si se vuelve a necesitar, crear uno con
acceso solo a este repositorio y con fecha de vencimiento. Evaluar además si la
app puede funcionar con la llave publicable en vez de la secreta. *2026-10-28*

**Monitoreo externo de las cuatro apps.** Sin él, la caída se entera cuando la
reporta un país. La del 8 de septiembre estuvo seis días arriba.

*2026-09-10*
