# QALAT · Incidentes en producción

Lo que se rompió estando en uso, con su causa, su arreglo y lo que se aprendió.
Se escribe el mismo día del incidente. No se nombra a personas de los países:
se usa el cargo, por ejemplo "la contraparte de México CIJ".

Un incidente entra acá cuando afectó a un usuario, aunque el arreglo haya sido
de una línea. Los defectos encontrados en revisión, que nadie alcanzó a sufrir,
van en `CHANGELOG.md`.

Formato de cada entrada: quién avisó, síntoma, causa, arreglo con su commit,
costo asumido y lección. La lección es la parte que sirve; lo demás es registro.

---

## 2026-12-11 · Error de un instante al tomar el merge: dos sesiones chocaron al recargar `pipeline/` · cerrado el mismo día

**Quién avisó.** Rodrigo, revisando el log de Streamlit después del Reboot.
Ningún país reportó nada.

**Síntoma.** A las 17:28:46 UTC (14:28:46 hora de Chile), cuando la app tomó los
merges de `44e938d`, `5c278a0` y `77787ea` (subidos entre las 17:23:46 y las
17:24:01 UTC), el log mostró `KeyError: 'pipeline.panel.data'` en `app.py`,
línea 33, dentro del bloque de `recarga_pipeline`. Un segundo después decía
"Updated app!" y la app cargaba bien.

**Duración.** Alrededor de un segundo en el log. Quien tenía la app abierta en
ese momento pudo ver un recuadro rojo hasta que su sesión volvió a ejecutarse.
No se pudo confirmar si alguien lo vio.

**Causa.** Una carrera entre dos sesiones de la app.
- Cuando llega un cambio, Streamlit anota, en cada sesión abierta, que debe
  sacar de la memoria los módulos del proyecto, `pipeline.*` incluidos. Lo hace
  al empezar la siguiente ejecución de esa sesión, antes del código de la app,
  así que no pasa por el candado de `recarga_pipeline` (Streamlit 1.66.1,
  `LocalSourcesWatcher.flush_pending_evictions`).
- Una sesión estaba dentro del candado importando `pipeline.panel.data` y otra,
  al empezar, sacó los `pipeline.*`. Python terminó de cargar el módulo, lo
  buscó en la memoria para dejarlo listo y ya no estaba.
- Se reprodujo con dos hilos y da exactamente el mismo error.

Había una segunda carrera del mismo tipo, todavía sin consecuencias. `app.py`
importaba seis módulos de `pipeline` dentro de funciones, fuera del candado, y
algunos archivos de `pipeline/` hacían lo mismo. Si una sesión cargaba uno de
esos módulos justo cuando otra descartaba `pipeline/` por código nuevo, podía
cortarse igual.

**Arreglo.** Rama `fix/carrera-recarga-pipeline`.
- `app.py` importa dentro de `recarga_pipeline.intentos_de_importacion()`. Si la
  importación se corta con `KeyError` o `ImportError`, se anota en el log, se
  limpia `pipeline.*` y se intenta de nuevo, hasta tres veces, con medio
  segundo entre intentos. Un error de código de verdad se sigue viendo después
  del tercer intento.
- Todas las importaciones de `pipeline` de la app van en ese bloque, que tiene
  el candado: las seis de `app.py` que estaban dentro de funciones, las de
  `kpis_centro.py`, `config.py` y `runner.py`, y los módulos que importan los
  Excel al generarse (`encabezado_informe`, `cambio_consumo`).
- Pruebas en `tests/test_recarga_pipeline.py`: el choque de hoy con y sin
  reintento, y tres pruebas que fallan si vuelve a aparecer una importación de
  `pipeline` fuera del bloque.

**Costo.** Lo que queda sin cubrir: un reporte Excel que se genera justo
cuando otra sesión descarta `pipeline/` puede fallar con un mensaje de error.
Se vuelve a pedir y sale. Solo puede pasar en los segundos que siguen a un
merge.

**Lección.** El candado protege contra nuestro propio código, no contra el de
Streamlit. Cuando la limpieza la hace otro, lo que sirve es poder reintentar.
Y una importación dentro de una función es una importación que no pasa por el
candado.

---

## 2026-12-10 · La app TOP cayó unas 5 h 36 min por no reiniciar después del merge `0b4c301` · tercera vez con la misma causa · cerrado el mismo día

**Quién avisó.** La contraparte de México CIJ, por WhatsApp a Rodrigo a las
16:51 hora de Chile: desde la mañana no podían entrar. Estaban en medio de una
capacitación con sus unidades para entregarles las claves.

**Síntoma.** La app TOP no cargaba ni la pantalla de acceso, para todos los
países. Error en el log de Streamlit:
`ImportError: cannot import name 'ingresos_fuera_de_linea_base' from 'pipeline.validacion_top'`.

**Duración.** Unas 5 h 36 min. Inicio aproximado a las 11:18 hora de Chile
(14:18 UTC), con el merge `0b4c301`: la primera sesión nueva después del merge
ya fallaba. La hora exacta del primer error queda en el log de Streamlit y no
se revisó. Término a las 16:54 hora de Chile (19:54 UTC, según el log), con el
Reboot.

**Causa.** El merge `0b4c301` (TOP versión 2 en los reportes, 10 de diciembre,
11:18 hora de Chile) agregó `pipeline/panel/fuera_linea_base.py`, que importa una
función nueva de `pipeline/validacion_top.py`. Streamlit trajo los archivos con
el "Updated app!", pero `validacion_top` ya estaba cargado en memoria en su
versión vieja, sin esa función. Después del merge no se hizo el Reboot de la
regla 10.

**Arreglo.** Reboot de la app desde share.streamlit.io a las 16:54 hora de
Chile, hecho por Claude desde el Chrome de Rodrigo. A las 16:55 la pantalla de
acceso cargó normal. No hubo que cambiar código.

**Costo.** Ninguno en los datos: los formularios TOP están en GitHub Pages, no
dependen de la app y siguieron funcionando. Durante la caída ningún país pudo
entrar a la plataforma a ver su panel ni descargar reportes. El costo visible
fue para México CIJ, que tenía ese día una capacitación con sus unidades para
entregar claves y no pudo usar la app. Pasaron unas 5,5 horas antes de que
alguien avisara: nada lo detectó antes.

**Es la misma causa por tercera vez.**

| Fecha | Qué quedó viejo en memoria | Cómo se vio | Duración |
|---|---|---|---|
| 2026-10-30 | `pipeline/wide_top.py` | La Base Wide salió sin la hoja nueva, sin error | Un día |
| 2026-11-01 | `pipeline.panel.*` | `KeyError` en la sesión abierta | 5 minutos |
| 2026-12-10 | `pipeline/validacion_top.py` | `ImportError`, app caída para todos | Unas 5 h 36 min |

En las tres, Streamlit trajo los archivos nuevos y volvió a correr `app.py`, pero
siguió usando módulos de `pipeline/` ya cargados en memoria. Lo que cambia es
cuánto se nota: la primera vez no dio error y la tercera tumbó la app.

**Lección.** Tres reglas seguidas sobre lo mismo (regla 10, "subir y reiniciar
seguidos", y la de esta entrada) no evitaron que se repitiera, porque todas
dependen de que alguien se acuerde del Reboot. La causa hay que sacarla del
código: que la app detecte que `pipeline/` cambió y lo vuelva a cargar sola, y
que un monitor avise si la app muestra un error. Mientras eso no esté en
producción, rige la regla de `CLAUDE.md`: no se junta con `main` si Rodrigo no
está frente al computador para hacer el Reboot en ese mismo momento.

## 2026-10-30 · La hoja nueva de la Base Wide no llegó a la app pese al "Updated app!" · cerrado el 2026-10-31

**Quién avisó.** Rodrigo, el 31 de octubre: descargó la Base Wide de CIJ y tenía
las 6 hojas de antes, sin "TOP sin ingreso".

**Síntoma.** El cambio (commit `d42b4ed`) se subió el 30 de octubre a las 17:13
UTC y el registro de Streamlit mostró "Pulling code changes" y "Updated app!" a
las 17:13:17. Más de un día después, la descarga seguía saliendo sin la hoja.

**Causa, probable.** El servidor de la app no se reinició: venía corriendo desde
las 15:28 UTC del 30 de octubre. Streamlit actualizó los archivos y volvió a
correr `app.py`, pero no recargó `pipeline/wide_top.py`, que ya estaba importado.
Se confirmó por el arreglo: después de reiniciar, la hoja apareció.

**Arreglo.** Reboot de la app desde share.streamlit.io el 31 de octubre a las
23:01 UTC. Rodrigo descargó de nuevo la Base Wide de CIJ y la hoja apareció.

**Costo.** Ninguno en los datos. La hoja tardó un día en estar disponible, y el
reinicio cortó las sesiones abiertas en ese momento, un sábado de noche.

**Lección.** "Updated app!" no garantiza que corra el código nuevo. Después de
un cambio de código se reinicia la app y se comprueba el cambio en la pantalla o
en un archivo descargado. Quedó como regla 10 en `QALAT_ARRANQUE_CHAT.md`.

**Se repitió el 2026-11-01, con otra cara.** Al subir a `main` el cambio que
tocaba 17 archivos del panel (21:23 UTC), el "Updated app!" intentó recargar los
módulos y dio `KeyError` en `pipeline.panel.*` para la sesión que estaba abierta.
Duró hasta el reinicio de las 21:28 UTC, un domingo de noche. Refuerza la regla:
subir y reiniciar seguidos, sin dejar pasar tiempo entre uno y otro.

## 2026-10-27 · La llave secreta de Supabase quedó a la vista en el chat · cerrado el 2026-10-28

**Quién lo vio.** Claude, en una captura de los Secrets de la app TOP que Rodrigo
compartió en el chat mientras se recreaba la app.

**Riesgo.** La app TOP no usa la llave publicable, como se creía, sino una llave
`sb_secret_`, que tiene acceso total a la base y se salta RLS. Con ella se puede
leer, cambiar o borrar cualquier tabla.

**Lo que se revisó.** En los registros de Supabase del 13 al 28 de octubre hay
una sola llave secreta en uso, y solo la usa `Python-urllib/3.14`, que es la app
TOP. No hay llamadas con la llave `service_role` antigua. Los catorce
formularios usan la llave publicable. La tabla `irt_registros` está vacía, así
que las apps IRT no usan esta base. Los registros guardan un hash de la llave,
no la llave.

**Arreglo.** Rodrigo creó en Supabase, en Settings > API Keys, la llave secreta
`streamlit_top_oct2026` y la pegó en los Secrets de `app-top-3-paises`. Desde
las 20:52 UTC del 28 de octubre todas las llamadas de la app salen con la llave
nueva y responden 200. La llave vieja, `qalat_2026_07_04_rotacion`, se usó por
última vez a las 19:54 UTC y Rodrigo la borró después, sin que apareciera
ninguna respuesta 401. En Supabase queda solo la llave nueva. Claude no vio ni
escribió ninguna llave: verificó con los registros.

**Lo que queda.** Las claves de país también se vieron en esa captura, y el
token de GitHub se pegó en el chat. Están en `PENDIENTES.md`.

**Lección.** Los Secrets no se muestran en una captura. Para saber si dos apps
usan la misma llave basta comparar los últimos cuatro caracteres, o mirar los
registros de Supabase, que identifican la llave sin mostrarla. Cada app lleva su
propia llave secreta con nombre, para que rotar una no tumbe a las otras.

## 2026-10-27 · La dirección oficial de la app TOP no carga después de recrear la app · cerrado el mismo día

**Contexto.** Para arreglar el despliegue automático (incidente del 2026-09-10),
la app TOP se volvió a crear desde `App-TOP-3-Paises`. Se hizo con la app nueva
al lado: dirección provisoria, secretos copiados por Rodrigo, prueba de ingreso
como Perú y prueba de despliegue automático (push 19:52:59 UTC, "Updated app!" a
las 19:53:02). Recién entonces se borró la app vieja y se le asignó a la nueva la
dirección `monitoreo-tratamiento-top3`.

**Síntoma.** Desde ese cambio, alrededor de las 20:03 UTC (17:03 en Chile), la
dirección oficial muestra la página de Streamlit pero la app no carga, y su log
queda vacío. Un Reboot no lo cambió.

**Lo que se descartó.** La app funciona: con otra dirección
(`monitoreo-tratamiento-top3-prueba`) carga la pantalla de ingreso, a las 20:27
UTC. El problema está solo en la dirección oficial. Los datos, el código y los
formularios no se vieron afectados; los centros siguieron pudiendo cargar TOP.

**Causa, sin confirmar.** Desde el celular de Rodrigo, con datos móviles, la
dirección oficial cargó la pantalla de ingreso; minutos después también cargó en
su Chrome de escritorio, sin borrar datos. Con eso no se distingue si era caché
del navegador o si Streamlit terminó de conectar la dirección en ese rato. Si
un país ve la página en blanco, se le pide borrar los datos del sitio en su
navegador.

**Lección.** Antes de concluir que un servicio está caído, probar desde otro
dispositivo y otra red. Se perdió media hora suponiendo un problema de Streamlit
que era del navegador.


## 2026-07-01 (detectado 2026-10-26) · Los formularios dejaron de tener las mismas reglas · cerrado el 2026-10-27

**Quién avisó:** nadie. Apareció al comparar los errores graves por país: México
en cero y los otros tres países entre 4 y 7 %.

**Síntoma:** en Perú, Ecuador y El Salvador se pueden guardar TOP cuyo código no
coincide con la fecha de nacimiento. En los cuatro formularios de México, no.

**Causa:** el 1 de julio de 2026 se agregó la validación cruzada entre código y
fecha de nacimiento. En México quedó como bloqueo al guardar
(`validarCruceCodigoFecha(false)` en la validación del envío, commits 34c78b4 y
c1f5220). En Perú, Ecuador y El Salvador quedó solo como aviso al salir del campo
(commits c564eaf, 8510ee4 y a90d8f5). Monte Fénix y Mahanaim se copiaron del
formulario de México el 14 y el 16 de julio y heredaron el bloqueo. De fondo: hay
siete copias del formulario en dos familias de código distintas, y cada regla se
escribe siete veces.

**Efecto:** 78 TOP con el código distinto de la fecha de nacimiento entre junio y
octubre, todos en los tres países que solo avisan, salvo 2 de IMSS-Bienestar
cargados antes del bloqueo.

**Arreglo:** 27 de octubre de 2026, con autorización de Rodrigo. El mismo bloqueo
quedó en `index.html`, `index_ecuador.html` e `index_elsalvador.html`, y
`tests/test_formularios.py` falla si alguno de los siete formularios deja de
bloquear. Paso de fondo, pendiente: las validaciones en un solo archivo que
carguen los siete formularios.

**Lección:** una regla del formulario se cambia en los siete a la vez, o no se
cambia. Revisado el 26 de octubre: el formato del código, los campos
obligatorios, las fechas (no futura, no anterior a 2020, nacimiento antes de la
entrevista), la edad de 5 a 100 años y "al menos una semana por sustancia" son
iguales en los siete. No se revisó todo lo demás.

---

## 2026-10-25 · La migración de JotForm tomó mal cuatro campos · cerrado el 2026-10-26

**Quién avisó:** nadie. Apareció al revisar los duplicados de SJA: la copia del
piloto tenía salud psicológica 0 y la copia del formulario 15, 9, 20 y 10.

**Síntoma:** en los registros que entraron por la migración de JotForm (Perú el
19 de mayo, El Salvador el 5 de junio; 402 registros, 322 de ingreso), la salud
psicológica casi siempre es 0 y, cuando no lo es, ronda 2.

| Grupo | Registros | Salud psicológica en 0 | Promedio si no es 0 |
|---|---|---|---|
| El Salvador, migración | 319 | 85,9 % | 2,0 |
| El Salvador, formulario | 584 | 1,1 % | 14,2 |
| Perú, migración | 83 | 52,6 % | 2,6 |
| Perú, formulario | 480 | 1,0 % | 10,7 |

Salud física y calidad de vida de esos mismos registros están bien (menos de
1,5 % en 0). Ecuador, migrado el 1 y 2 de junio, no tiene el problema.

**Causa:** la función de migración, ya retirada (`_migrar_excel_jotform`,
commit 631d2f8, `app.py` línea 331), tomaba la primera columna del Excel cuyo
nombre contuviera "psicol". En los Excel de JotForm esa columna es "4) Violencia
Intrafamiliar (Maltrato físico o psicológico) >> Última Semana (0-7)", no "6)
Calificar el estado de salud psicológica". Confirmado el 26 de octubre con los
Excel originales: en los 402 registros el valor de la base era exactamente el de
la semana 4 de violencia intrafamiliar.

**Efecto:** la línea base de salud psicológica sale más baja de lo real. En
ingresos de El Salvador el promedio es 9,6 con los migrados y 13,4 sin ellos;
en Perú, 9,1 y 10,0. Lo más delicado es el seguimiento: un paciente migrado con
0 al ingreso y 14 en el seguimiento aparece con una mejoría que no existió.

**Arreglo:** 26 de octubre de 2026, con autorización de Rodrigo. Se recuperó el
valor correcto de los Excel originales (`TOP_Perú2026-04-22_19_43_54.xlsx`, 83
filas, y `TOP_ElSalvador_LIMPIA.xlsx`, 319 filas). Los ids de cada lote siguen
el orden de las filas del Excel (Perú 374 a 456, El Salvador 545 a 863), y se
comprobó con una huella md5 de id, código y valor anterior antes de tocar nada;
10 registros con la fecha corregida después de la migración quedaron
identificados igual. Respaldo en `backup_salud_psicologica_migracion_20261026`
(402 filas, RLS activo, sin permisos para anon ni authenticated). El UPDATE
devolvió 402 filas, la huella posterior coincide con la esperada y cambiaron 400
valores (2 ya coincidían). La consulta está en
`sql/correcciones/2026-10-26_salud_psicologica_migracion.sql`.

Resultado: los registros migrados pasan a tener 0,3 % de ceros en El Salvador y
0 % en Perú, con promedios de 14,1 y 11,7, en línea con los cargados por
formulario (14,0 y 10,6). El promedio al ingreso sube de 9,6 a 13,5 en El
Salvador y de 9,1 a 10,2 en Perú.

**Los otros campos, revisados el 26 de octubre.** Se volvió a ejecutar sobre los
Excel la función de migración tal como estaba ese día (commit 27db6a6 para Perú,
01c86c4 para El Salvador) y se comparó campo por campo con lo que dicen las
columnas correctas. Aparecieron tres errores más; el resto (sustancias, VIF,
salud física, calidad de vida, vivienda, hurto, venta, peleas, otra acción,
sustancia principal) coincide.

- Días de educación: la función buscaba "colegio" o "educación", palabras que
  también están en el enunciado de las columnas de trabajo, y copió los días de
  trabajo en educación en los 402. El 2 de septiembre se anularon ambos en 302
  registros creyendo que era un defecto de JotForm, lo que borró los días
  trabajados de todos los que trabajaban.
- Robo: la función tomó la primera columna que contenía "robo", que era la de
  hurto ("hurtos, robos…"). Robo era idéntico a hurto en los 402.
- El texto "nan" quedó escrito en 215 nombres de otra sustancia y 336
  descripciones de otra acción.

**Arreglo de los tres, 26 de octubre, con autorización de Rodrigo.** Respaldo en
`backup_migracion_trabajo_robo_20261026` (402 filas, RLS activo, sin permisos).
UPDATE de trabajo, educación y robo: 402 filas, huella posterior igual a la
esperada; cambiaron 310 registros en trabajo o educación y 13 en robo (12 de
Perú, 1 de El Salvador). Los bloques con valores imposibles quedaron en blanco:
29 de trabajo y 1 de educación, todos de El Salvador. Los "nan" pasaron a NULL
(215 y 336). El porcentaje que trabajaba al ingreso queda en 77,1 % en El
Salvador (era 69,0 %) y 72,8 % en Perú (era 68,2 %). SQL en
`sql/correcciones/2026-10-26_migracion_trabajo_educacion_robo.sql`. La regla del
2 de septiembre sobre días duplicados quedó reemplazada en `DECISIONES.md`.

**Lección:** una migración se verifica comparando la distribución de cada
variable contra los datos que entran por el formulario, no solo contando filas.
Y buscar columnas por palabras sueltas es frágil cuando los enunciados repiten
palabras: tres de los cuatro errores salieron de ahí. Antes de corregir un dato
"raro", hay que mirar la fuente original: la anulación de septiembre partió de
un supuesto que el Excel de JotForm desmentía.

---

## 2026-10-08 y anteriores · Centros que no logran entrar al sistema

**Quién avisó:** nadie. Apareció al revisar `centro_bitacora` desde el chat de
correos, buscando otra cosa.

**Síntoma:** 31 intentos de login fallidos entre el 27 de agosto y el 8 de
octubre, de seis centros de El Salvador y uno de Perú.

**Causa:** son tres causas distintas, y conviene no confundirlas porque cada una
se arregla de otra forma.

| Qué pasó | Intentos | Textos |
|---|---|---|
| Escribieron el código bien y falló la clave | 12 | CJR, CMM, CSP, EESS09H, SCE, SJA |
| Escribieron el código en minúscula | 4 | `csp`, `Csp`, `sja` |
| Pegaron texto desde WhatsApp o escribieron a ciegas | 15 | `SJA🇸🇻  El Sa`, `CSPCCCSPSPSPCCSP` |

El caso del 16 de septiembre es el más claro: SJA hizo catorce intentos pegando
`SJA🇸🇻  El Sa`, que es una línea de WhatsApp con la bandera arrastrada.

**Ningún centro quedó bloqueado.** Los siete que fallaron entraron después:

| Centro | Fallos | Éxitos | Último fallo | Último ingreso |
|---|---|---|---|---|
| CSP | 5 | 10 | 8 oct | 15 oct |
| CMM | 4 | 3 | 8 sep | 8 oct |
| SJA | 2 | 11 | 8 oct | 8 oct |
| SCE | 2 | 4 | 8 sep | 8 oct |
| CJR | 2 | 6 | 31 ago | 8 oct |
| EESS09H | 1 | 3 | 27 ago | 9 sep |

Eso reordena la gravedad. Los doce fallos por clave son tropiezos normales de
login: se equivocaron una o dos veces y acertaron. El único episodio con costo
real es el del 16 de septiembre, cuando SJA perdió catorce intentos seguidos
pegando texto de WhatsApp antes de dar con el formato correcto.

**Arreglo:** parcial. La comparación del código dejó de distinguir mayúsculas
(migración `login_centro_insensible_a_mayusculas`), lo que resuelve 4 de los 31.

**Actualización 2026-10-27: arreglado.** El login busca el código de un centro
entre las palabras de lo escrito y prueba la clave sin los espacios del borde
(migración `login_centro_texto_pegado`, DECISIONES.md "El login tolera el texto
pegado"). Simulado en producción con CENTRO_PRUEBA: "CENTRO_PRUEBA🇸🇻  Test"
entra. Lo que sigue es el diagnóstico tal como quedó el 19 de octubre.

**Lo que no está arreglado, y es lo más frecuente:**

Los 15 intentos con texto pegado siguen fallando. `trim()` quita espacios, no
emojis ni palabras de más. La forma de resolverlos sería extraer el primer grupo
alfanumérico de lo que escriban: `SJA🇸🇻  El Sa` se convertiría en `SJA`. Los
códigos de centro son todos alfanuméricos, así que no hay riesgo de recortar uno
legítimo. Eso resolvería 14 de esos 15.

Los 12 fallos por clave no necesitan arreglo: los seis centros acertaron en el
intento siguiente. Lo que sí conviene es mirar esta tabla cada cierto tiempo. Un
centro que acumule fallos sin un éxito posterior sí estaría bloqueado, y hoy no
hay ninguno, pero nadie se enteraría si lo hubiera.

**Sobre el diagnóstico de "campo de texto invisible":** el CSS del login pinta el
texto en blanco sobre el panel azul oscuro, y se arregló el 28 de agosto. Los
fallos del 16 de septiembre ocurrieron cuando la app no se autodesplegaba, así
que pudieron darse con la versión vieja. Pero `CSPCCCSPSPSPCCSP` es del 8 de
octubre, con el despliegue ya arreglado, y ese mismo día el mismo usuario
escribió `Csp` y `CSP` correctamente. El dato no alcanza para confirmar ni para
descartar que el campo siga siendo ilegible en algún dispositivo. Hay que mirarlo
en vivo, en el móvil de alguien de El Salvador.

**Lecciones.**

Contar fallos sin mirar si hubo un éxito después lleva a conclusiones falsas. La
primera lectura de estos datos, hecha el 2026-10-19, concluyó que seis centros
llevaban semanas sin poder entrar. La consulta siguiente mostró que los seis
habían entrado, algunos el mismo día. El número de fallos no dice nada por sí
solo: lo que importa es si el último intento de cada centro fue exitoso.

Aun así, nadie estaba mirando esa bitácora. Si un centro quedara realmente
bloqueado, no abriría un ticket: dejaría de intentar, y la única señal estaría
ahí.

Guardar lo que la persona escribió, y no solo que falló, es lo que permitió
separar las tres causas. Sin esa columna, el diagnóstico habría sido "fallan los
logins" y el arreglo habría apuntado al lugar equivocado.

---

## 2026-09-10 · La app sirvió código viejo: los pushes no se despliegan solos

**Nadie avisó.** Salió al verificar en vivo el cambio del mismo día.

**Síntoma.** Se hicieron seis commits a `main` entre el 9 y el 10 de septiembre y
ninguno llegó a la app. El código en producción seguía siendo el del 9 a las
22:45. Durante todo el 10 de septiembre, la pestaña de migración y su botón de
borrado por país siguieron vivos para cualquiera con la clave UNODC, varias horas
después de que se eliminaran del repositorio.

**Evidencia.** El log de Manage app registra una sola línea de
`Pulling code changes from Github`, la del arranque del contenedor el 2026-09-09
a las 22:45. Ninguna más, con el contenedor vivo y registrando actividad hasta
las 16:21 del día siguiente.

**Lo que no es la causa.** El webhook de GitHub existe, apunta a
`https://share.streamlit.io/hook`, escucha `push` y declara "Last delivery was
successful". GitHub entrega. El problema está del lado de Streamlit, que recibe
el aviso y no actúa.

**Causa, todavía sin confirmar.** La hipótesis en pie es el renombre del
repositorio: la app está registrada en Streamlit Cloud como
`portilla3/qalat-top-ecuador` y el payload del webhook viaja con
`Portilla3/App-TOP-3-Paises`. Falta ver el historial de entregas del webhook, que
exige reautenticación por correo en GitHub.

**Arreglo aplicado.** Reboot manual desde Streamlit Cloud. El log muestra clon
nuevo a las 17:05:34 del 10 de septiembre. Es un parche: despliega una vez y deja
la causa intacta.

**Actualización 2026-10-27: causa confirmada.** El pie del log de Manage app dice
`portilla3/qalat-top-ecuador/main/app.py`, y GitHub responde que
`Portilla3/qalat-top-ecuador` redirige a `Portilla3/App-TOP-3-Paises`: la app
quedó registrada con el nombre viejo del repositorio. El clon funciona porque
GitHub redirige, pero el aviso de cada push viaja con el nombre nuevo y
Streamlit no lo asocia a la app. Prueba del mismo día: después del reboot de las
18:01 UTC hubo cuatro pushes (18:08, 18:18, 19:27 y 19:32 UTC) y el log no
registra ningún "Pulling code changes". El arreglo de fondo es volver a crear la
app desde `App-TOP-3-Paises` con la misma dirección y los mismos secretos; no se
puede cambiar el repositorio de una app ya creada. Renombrar el repositorio de
vuelta no sirve: rompería la dirección de los formularios en GitHub Pages.

**Cerrado el 2026-10-27.** La app se volvió a crear desde `App-TOP-3-Paises`
(aparece en Streamlit como `app-top-3-paises`) con la misma dirección y los
mismos secretos. Prueba: un push a las 19:52:59 UTC se desplegó solo, con
"Pulling code changes" a las 19:53:00 y "Updated app!" a las 19:53:02.

**Por qué solo pasa en esta app.** De las cuatro, tres duermen por inactividad y
una app dormida clona de cero al despertar, así que siempre sirve código fresco.
Esta es la única en uso continuo y por eso la única donde el defecto se
manifiesta. No es que las otras estén sanas: es que el problema no puede
aparecer mientras nadie las use a diario.

**Verificación posterior al reboot.** Cuatro pestañas y ninguna de migración.
Panel de gestión con datos. Respaldos genera el Excel y crea el snapshot.
CET021098 arma sus tres reportes de ingreso. SAI001021 responde con la nota
informativa "No hay registros de ingreso (TOP1)" y no con un error rojo.

**Lecciones.**

- Commit no es despliegue. Entre `main` y lo que ve un país hay un paso que puede
  fallar en silencio, y falló durante un día completo sin que nada lo indicara.
- El incidente del 9 de septiembre anotó que "la app sigue sirviendo el commit
  viejo" como consecuencia de un despliegue roto. Era más general que eso: puede
  pasar con el despliegue sano.
- Después de tocar código en producción, mirar la hora del último
  `Pulling code changes` en el log. Es el único lugar donde se ve qué está
  corriendo de verdad.

---

## 2026-09-10 · Un registro de paciente completo se mostraba en pantalla

**Nadie avisó.** Salió al revisar la pestaña de migración antes de eliminarla.
Por eso esta entrada existe: sin ella no queda constancia de que se detectó.

**Qué pasaba.** En la pestaña "Migración JotForm", al subir un Excel y pulsar
"Preparar registros para migración", la app imprimía en pantalla, bajo el rótulo
"Primer registro construido (debug)", el diccionario completo del primer registro
del archivo. Es decir: país, centro, código del paciente, fecha de nacimiento,
fecha de entrevista, sexo, etapa, y todas sus respuestas de consumo de sustancias
y del resto del TOP. Un registro clínico entero de una persona, con su fecha de
nacimiento, que junto al centro y la fecha es un cuasi identificador.

**Desde cuándo y quién lo veía.** Desde el commit `0c15228`, del 6 de abril de
2026. Cinco meses. La pestaña estaba detrás de `es_unodc`, así que solo la veía
quien tuviera la clave UNODC.

**Lo que hay que decir para no exagerarlo.** Solo se imprimía después de que
alguien subiera ese mismo Excel, así que el dato mostrado era un dato que la
persona ya tenía en la mano. No hubo acceso de nadie a información que no
tuviera. El riesgo real no era el acceso sino la superficie: quedaba en pantalla,
en una sesión que se comparte en reuniones y de la que se sacan capturas, sin que
hiciera falta para nada. Una línea de depuración que nunca debió salir del
desarrollo.

**Arreglo.** Desapareció con la pestaña completa, commit `c647b41`, 10 de
septiembre de 2026. No se parchó: se eliminó el módulo entero por la decisión
"La app no borra registros de producción" de `DECISIONES.md`.

**Lecciones.**

- Un `st.json` de depuración es una decisión de diseño mientras se desarrolla y
  una exposición de datos en cuanto se despliega. La app no tiene ninguna
  pantalla que necesite mostrar un registro individual completo, y no debería
  tenerla.
- Cinco meses sin que nadie lo notara mide lo que se mira una pestaña marcada
  como obsoleta. Un módulo que se deja "por si acaso" no se revisa.
- Esto no lo encontró una prueba ni un usuario. Lo encontró leer el código que se
  iba a borrar. Ese es el argumento para borrar en vez de ocultar.

---

## 2026-09-09 · Reportes caídos en Ecuador

**Avisó** la contraparte del Ministerio de Salud de Ecuador, el 3 y de nuevo el
9 de septiembre.

**Síntoma.** La descarga de reportes fallaba en algunos centros, con tres
mensajes distintos: `TypeError: '>' not supported between instances of
'NoneType' and 'float'` en CET021097 y CET021098, `operation 'rsub' not
supported for dtype 'str' with dtype 'int64'` en SAI001021, y
`KeyError: '_episodio'` en SAI001021 con filtro de periodo.

**Causa.** Cuatro defectos, no uno.

1. `pipeline/word_caract.py`, sección 2.4: una sustancia sin ningún consumidor
   en el centro llega con `prom=None` y `max()` la comparaba contra un float. La
   sección 2.2 del mismo archivo ya filtraba esos casos. Se arregló una copia y
   no la gemela.
2. `pipeline/wide_top.py`, hoja "Por Centro": con un centro sin ningún TOP de
   ingreso la base wide sale vacía, la agregación devuelve `Con_TOP2` como
   columna de texto y la resta `Pacientes - Con_TOP2` aborta. Defecto dormido
   desde hacía meses: con pandas 2 devolvía vacío en silencio, con pandas 3 más
   pyarrow lanza excepción. Entró por el `requirements.txt` acotado solo por
   major el 8 de septiembre.
3. `KeyError: '_episodio'`: misma condición que el punto 2, pero en el commit
   `c134f29` que la app seguía sirviendo. Ya estaba corregido en `main` por
   `33308e7` del 2 de septiembre.
4. Encontrado durante la revisión, nadie lo había reportado:
   `pipeline/pptx_caract.py` usaba una variable `labs` inexistente, regresión de
   `cdb9e56`. El PowerPoint de ingreso fallaba para cualquier centro con datos
   de edad, en todos los países.

**Arreglo.** Diez commits. PR #1, merge `ec60a52`, siete archivos con las
correcciones y con guardas de N=0 en los seis módulos de reporte. Después
`0234eda`, `b983cb0` y `6c460f8`: la falta de datos de un centro se muestra como
nota informativa y no como error rojo, con el clasificador `es_falta_de_datos()`
en `pipeline/runner.py`, en un solo lugar.

**No era un defecto.** SAI001021 tiene 2 registros TOP, ambos con etapa
`en_tratamiento`, y ninguno de ingreso. Sin TOP de ingreso no hay caracterización
posible. Es el único centro de Ecuador en esa condición.

**Verificación.** 222 generaciones de reporte sobre datos reales de tres países
y 34 centros, sin ninguna excepción técnica. Las 102 pruebas de
`tests/test_decisiones.py` siguen pasando. Informe completo en
`claude/INFORME_INCIDENTE_2026-09-09.md`.

**Lecciones.**

- La lógica duplicada en los seis módulos de reporte es la causa de fondo. Dos
  de los cuatro defectos son una corrección aplicada a un archivo y no a su par.
- Ninguna de las 102 pruebas genera un reporte. Verifican criterios de cálculo,
  no que el Word o el PPT se armen. Por eso nadie lo detectó antes que Ecuador.
- Para reproducir el defecto 2 hace falta pyarrow instalado. Sin pyarrow, pandas
  cae a otro backend y el error no aparece.
- Los números de línea de un traceback sirven para identificar qué commit está
  desplegado. Así se descubrió que la app servía código del 2 de septiembre.

---

## 2026-09-08 · Las cuatro apps caídas

**Avisó** la contraparte de El Salvador. La caída venía desde el fin de semana.

**Síntoma.** "Oh no. Error running app", y en el log "Error installing
requirements". El contenedor nunca levantaba.

**Causa.** Un `packages.txt` sin uso real en los cuatro repositorios, herencia
de cuando las presentaciones se generaban con JavaScript. Hoy se generan con
`python-pptx`. Su sola presencia obliga a Streamlit Cloud a correr `apt-get`, y
la imagen base arrastra una fuente de Debian 11 bullseye con la firma vencida.
El despliegue moría antes de instalar una sola línea de Python. El mensaje de
pantalla decía "requirements" y despistaba.

**Arreglo.** Eliminar `packages.txt` de los cuatro repositorios, commit
`0e456a6`. Después se acotaron los `requirements.txt` por major, commit
`167a730`, con los pisos leídos del log de ese día.

**Costo asumido explícitamente.** Acotar por major deja entrar un major nuevo
sin aprobación. Ese costo se cobró al día siguiente: pandas 3 entró solo y
activó el defecto 2 del incidente del 9 de septiembre.

**Lecciones.**

- Si un despliegue de Streamlit falla, leer el log completo en Manage app antes
  de tocar `requirements.txt`. El mensaje de pantalla no identifica la etapa que
  falló.
- Mientras el despliegue está roto, la app sigue sirviendo el commit viejo. Los
  países reportan errores sobre una versión que ya no es la de `main`. Estuvo
  así seis días.
- Verificar que una app arranca no es verificar que funciona.
