# CHANGELOG

Registro de cambios de código del sistema QALAT. Cada entrada va en el mismo
commit que el cambio que describe. Las decisiones y su fundamento viven en
`DECISIONES.md`; acá va solo qué cambió en el código.

---

## 2026-12-17

- `index.html` (Perú) muestra "CÓDIGO · Nombre" con los nombres cortos de la
  planilla de responsables que mandó Perú, con tildes y "CSMC Chiclayo"
  corregido, y deja buscar por código o nombre. 26 centros con nombre; los
  otros 12 códigos se ven solo con el código. A la base sigue llegando solo el
  código. Bloque del selector, su CSS y la validación al enviar copiados sin
  cambios de `index_bolivia.html`. Perú en `CON_NOMBRE` de
  `tests/test_selector_centros.py`, con prueba de sus 38 opciones.

## 2026-12-15

- República Dominicana, país nuevo. Formulario `index_republicadominicana.html`,
  copia de `index_honduras.html`, porque el TOP República Dominicana versión 2
  (noviembre 2026) es el mismo de Honduras: alcohol, marihuana, crack, cocaína,
  metanfetamina (cristal) y otra sustancia, con la misma transgresión y salud.
  Cambian el título, la bandera, la portada, `pais:'República Dominicana'` y la
  lista de centros: FUNCA, CHUEC y DJTCHI, con su nombre corto en el selector
  y el nombre completo en un comentario. `app.py`: República Dominicana en el
  login con su clave `PASSWORD_REPUBLICA_DOMINICANA`, en Claves de centros y en
  Corrección. `validacion_top.py`: sus categorías y etiquetas, las de Honduras;
  crack con metanfetamina ya no identifica a Honduras y deja el país como
  desconocido. `correccion.py` y `gestion_claves.py` leen su lista del
  formulario nuevo. Pruebas en `tests/test_republica_dominicana.py`, incluida
  una que compara el formulario con el de Honduras; el país sumado a las de
  formularios, reportes y selector, y ajustada la de Honduras.

## 2026-12-13

- `QALAT_REGLAS_DE_CALCULO.md` al día con `DECISIONES.md` (última revisión
  2026-12-13): cuatro reglas nuevas de seguimiento ("Mejora"/"Empeora" en vez
  de flechas, cobertura con sus dos números y aviso con menos de 30 pacientes,
  período desde el primer TOP, alcance del índice de cambio fiable), las
  tarjetas de actividad que cuentan todos los ingresos, Bolivia y Honduras en la
  tabla de sustancias y en los filtros por país, y la detección de país por
  códigos de centro. La sección de mantenimiento dice que manda
  `DECISIONES.md`. Prueba nueva `tests/test_reglas_de_calculo.py`: falla si
  `DECISIONES.md` tiene, en Instrumento, Análisis o Datos, una fecha posterior a
  la "Última revisión" de las reglas.
- `CLAUDE.md`: toda decisión de cálculo nueva en `DECISIONES.md` se refleja en
  `QALAT_REGLAS_DE_CALCULO.md` en el mismo cambio, y antes de cerrar una rama se
  revisa que los dos digan lo mismo.

## 2026-12-12

- Monitor de la app (`monitor/revisar_app.py`, `monitor_app.yml`): corre
  también después de cada push a `main` (`--tras-publicar`). Mira a los 5
  minutos y cada 5 hasta ver la versión nueva; falla si a los 35 sigue la vieja
  (falta el Reboot) o si hay un error en pantalla que se repite. El plazo para
  desplegar se cuenta desde que el commit llegó a `main` (primera ejecución de
  Actions en `main` para ese commit, o `pushed_at` del push), no desde la fecha
  del commit. Cola de ejecución separada para los push y el horario. Seis
  pruebas nuevas en `tests/test_monitor.py`. DECISIONES.md: el índice de
  cambio fiable no aplica a la columna "Cambio" del Excel.
- Word de seguimiento, sección 4.1: "Mayor mejora en …" nombra la dimensión de
  salud que más subió entre TOP 1 y TOP 2. Antes elegía la de promedio más alto
  en TOP 2 y podía escribir "Mayor mejora en Salud Física (empeoró de 15.0 a
  14.0)". Si ninguna subió, dice "Ninguna dimensión mejoró entre el ingreso y
  el seguimiento.". Una dimensión sin datos en TOP 1 o TOP 2 no compite.
  Función nueva `frase_mayor_mejora` en `pipeline/word_seg.py`. Pruebas en
  `tests/test_mayor_mejora_word.py`, una con un Word generado donde la
  dimensión más alta en TOP 2 es la que bajó.
- Informes de seguimiento: el cambio entre TOP 1 y TOP 2 se dice en palabras y
  no con flechas. En el Excel, la columna "Cambio" dice "Mejora", "Empeora" o
  "Sin cambio" (antes "↑", "↓" o "–"; "–" queda solo cuando falta uno de los
  dos valores), en verde y rojo como antes, y cada nota de sección dice qué es
  una mejora ahí ("Mejora = menos días de consumo.", "Mejora = puntaje más
  alto.", etc.). La columna se ensanchó para que quepa "Sin cambio". En el
  Word, `flecha()` pasó a `sentido_cambio()` y escribe "mejoró de 40.0 a 50.0",
  "empeoró de …" o "sin cambio". Pruebas en `tests/test_seguimiento_textos.py`,
  que generan el Excel y el Word y revisan que no quede ninguna flecha.
- CLAUDE.md, regla 10: el merge a `main` va en dos pasos. Con "junta", Claude
  junta, corre la suite y sube el resultado a la rama sin tocar `main` ("listo,
  solo falta publicar"); con "publica, estoy frente al computador", sube ese
  commit a `main` y pide el Reboot. Los chats en la nube solo hacen el primer
  paso: publicar en `main` queda para Claude Code en el computador de Rodrigo.
  Apartado de Git y `QALAT_ARRANQUE_CHAT.md` ajustados.

## 2026-12-11

- Informes de seguimiento (Excel, Word y PowerPoint): la cobertura se escribe
  con sus dos números ("Seguimiento: 26,9% (7 de 26 pacientes con 90 días o
  más desde su primer TOP).") y, si hay pacientes con TOP 2 antes de los 90
  días, se aclara que la comparación los incluye. Con menos de 30 pacientes con
  TOP 2 aparece "Con pocos pacientes, las diferencias pequeñas pueden deberse
  al azar.". Funciones nuevas `textos_cobertura` y `aviso_pocos_pacientes` en
  `pipeline/panel/seguimiento_core.py`. En el Word se corrigió la frase de
  presentación, que mostraba a todos los pacientes con TOP 2 junto al
  porcentaje de los elegibles, y el indicador "Con seguimiento (26,9%)" pasó a
  "Comparados (con TOP 2)". En la portada del PowerPoint, el texto de cobertura
  quedó dentro del panel oscuro. Pruebas en `tests/test_seguimiento_textos.py`.
- La recarga de `pipeline/` reintenta si otra sesión le saca los módulos a
  mitad de camino (INCIDENTES.md, 2026-12-11: `KeyError: 'pipeline.panel.data'`
  al tomar el merge). Función nueva `recarga_pipeline.intentos_de_importacion`:
  hasta tres intentos, el segundo y el tercero con `pipeline` limpio
  (`pipeline_al_dia(forzar=True)`), y aviso en el log. `app.py` importa ahí
  todo lo de `pipeline`: se subieron al bloque las seis importaciones que
  estaban dentro de funciones (`sb_paginado`, `kpis_centro`, `semaforo_centro`,
  `reportes_centro`, `correccion`, `gestion_claves`) y se agregaron
  `encabezado_informe` y `cambio_consumo`, que usan los Excel. Se subieron al
  inicio del archivo las importaciones que estaban dentro de funciones en
  `panel/kpis_centro.py`, `panel/config.py` y `runner.py`. Siete pruebas nuevas
  en `tests/test_recarga_pipeline.py`.
- Fechas como fechas, no como texto (PENDIENTES.md, 2026-12-10: el registro
  3073 de El Salvador se guardó con año 20226). En los nueve formularios TOP,
  editados en su lugar y sin cambiar de nombre: función nueva `fechaDelCampo`,
  que acepta solo AAAA-MM-DD con año de cuatro cifras y una fecha que exista.
  La fecha de ingreso se rechaza si no se entiende, si es futura, si es
  anterior a 2000 o si es posterior a la entrevista, comparando fechas. La
  entrevista y el nacimiento también exigen año de cuatro cifras. El calendario
  de la fecha de ingreso y de la entrevista tiene `max` con la fecha de hoy
  (y la de ingreso `min` 2000-01-01), puesto al cargar y al entrar al campo.
  En la corrección dentro de la app (`pipeline/panel/correccion.py`), las
  fechas guardadas ya no se cortan a diez caracteres (`_fecha_guardada`): una
  fecha de ingreso ilegible se rechaza con su valor en el mensaje en vez de
  saltarse la comparación, y la fecha de ingreso tampoco puede ser futura ni
  anterior a 2000. "Valor actual" muestra la fecha guardada completa. Pruebas
  nuevas en `tests/test_formularios.py` y `tests/test_correccion.py`. Revisado
  en el navegador con el formulario de El Salvador. Los datos ya guardados no
  se tocaron.
- Período e instituciones en los seis informes, sobre el arreglo de nombre y
  período del mismo día. El período se escribe como texto corrido: "febrero a
  diciembre de 2026", "marzo de 2026", "noviembre de 2025 a febrero de 2026",
  en vez de "Febrero–Diciembre 2026". La frase del Word de caracterización
  dice "durante el período de febrero a diciembre de 2026"; las portadas del
  Word y del PPT lo llevan con mayúscula inicial (`periodo_titulo()`). Las
  tres instituciones de México se nombran por la institución: "CIJ (México)",
  "Monte Fénix (México)" y "Mahanaim (México)", en vez del nombre del perfil
  ("México Monte Fénix"). La tabla está en `NOMBRE_EN_INFORME`, en
  `pipeline/encabezado_informe.py`. Pruebas en
  `tests/test_encabezado_informe.py`.

- Nombre y período en los seis informes (Word, PPT y Excel de caracterización
  y de seguimiento). A nivel país decían "en Servicio de Tratamiento, durante el
  período RESUMEN · Febrero–Diciembre 2026": el país se buscaba en el texto de
  la hoja "Resumen" y en el nombre del archivo, que no lo traen, y el período se
  tomaba del título de esa hoja; si no se encontraba, se ponía "2025". Módulo
  nuevo `pipeline/encabezado_informe.py`: el nombre sale de la columna `pais`
  de la Base Wide ("Perú", "México CIJ"...; "los países participantes" si hay
  más de uno) y el período, de las fechas de entrevista de TOP1 y TOP2, solo
  con meses y años; vacío si no hay fechas. En un centro: "Ecuador · Centro
  C01", sin raya. Los dos Excel suman nombre y período a la segunda fila del
  encabezado. Las frases y los pies no dejan "()" ni "período ," si el período
  queda vacío. `runner.py` pasa también el filtro de centro a los dos Excel,
  que antes no lo recibían. 65 pruebas en `tests/test_encabezado_informe.py`,
  con los seis informes en todos los países e instituciones.

- `CLAUDE.md` (reglas 10, 11 y sección de Git) y `QALAT_ARRANQUE_CHAT.md`:
  Claude Code puede juntar con `main` solo si Rodrigo lo pide en ese mismo
  mensaje diciendo que está frente al computador. Después del merge pide el
  Reboot y, con la confirmación, corre `monitor/revisar_app.py` contra la app y
  confirma que cargó con la versión de `main`. Los chats en la nube nunca
  juntan.

- "Filtros para reportes analíticos" (`app.py`): el período por defecto va
  desde el mes del primer TOP del país o del centro elegido hasta el mes
  actual, y los años empiezan en el del primer TOP; antes partía en Ene de
  hace cuatro años (Ene 2022). Función nueva `primer_mes_top()` en
  `pipeline/wide_top.py`, con la misma fecha de entrevista que usa el filtro de
  período; `procesar_wide()` pasa a buscar la fecha y el centro con
  `_col_fecha_entrevista()` y `_col_centro()`, sin cambiar el criterio. Las
  claves de los cuatro selectores llevan el centro, para que el período se
  recalcule al cambiar de centro. 6 pruebas en `tests/test_periodo_reportes.py`.

- La huella de `pipeline/` (la "Versión" del pie) cuenta igual los fines de
  línea de Windows y los de Linux. En un clon de Windows con `core.autocrlf`
  daba `c3264b2ef5` mientras el servidor mostraba `06e5da4bd3`, con el mismo
  código. El valor del servidor no cambia. Pruebas nuevas: misma huella con
  CRLF y con LF, y el monitor usa la misma función que `app.py`.

- La app vuelve a cargar `pipeline/` sola cuando su código cambia, sin depender
  del Reboot (INCIDENTES.md, 2026-12-10). Archivo nuevo `recarga_pipeline.py`:
  huella del contenido de `pipeline/*.py`; si cambió, descarta los módulos
  `pipeline.*` antes de importarlos, con un candado para que dos sesiones no
  importen a medias. La primera vez en el proceso también descarta lo que ya
  estuviera cargado, para cubrir el merge de este mismo cambio. `app.py` lo
  lee desde el archivo en cada ejecución, importa `pipeline/` dentro del
  candado, vacía `st.cache_data` al recargar, anota la recarga en el log y
  muestra "Versión xxxxxxxxxx" en la pantalla de acceso. 9 pruebas en
  `tests/test_recarga_pipeline.py`, entre ellas el caso del 10 de diciembre.
  Probado además con la app real en local: sin el arreglo, cambiar los archivos
  al merge `0b4c301` con la app corriendo da el mismo `ImportError`; con el
  arreglo carga y el log dice "22 modulos descartados".

- Monitor de la app: `.github/workflows/monitor_app.yml` corre
  `monitor/revisar_app.py` en los minutos 7 y 37 de cada hora. Abre la
  pantalla de acceso con Chromium sin pantalla (Playwright 1.66.0), sin iniciar
  sesión ni usar secretos, y falla si ve un error de Streamlit o si la versión
  del pie no es la de `main` 30 minutos después del último cambio. Reintenta
  una vez a los 2 minutos antes de fallar. Pruebas en `tests/test_monitor.py`.

- `CLAUDE.md`: Claude nunca junta con `main`, ni Code ni los chats en la nube
  (reglas 10 y 11, sección de Git).

## 2026-12-10

- Tarjetas de actividad: "Pacientes ingresados" (`metricas.py`,
  `kpis_centro.py`) e "Ingresos del mes" (`kpis_centro.py`) cuentan todos los
  ingresos registrados, incluidos los tardíos, con
  `lineas_base(..., regla_30_dias=False)`. Los gráficos siguen con línea base. El
  aviso de `pipeline/panel/fuera_linea_base.py` explica la diferencia. 5 pruebas
  nuevas en `tests/test_top_v2.py`.

- TOP versión 2 en los reportes, parte 2: regla de 30 días. Funciones nuevas en
  `pipeline/validacion_top.py`: `motivo_fuera_linea_base()` (más de 30 días o
  fecha de ingreso inválida; sin fecha de ingreso no se aplica),
  `ingresos_fuera_de_linea_base()` y `etiqueta_etapa()`. `lineas_base()` deja
  fuera esos ingresos, así que el panel los excluye del perfil al ingreso. `procesar_wide()` saca el episodio entero de la
  Base Wide y lo lista en una octava hoja, "Ingresos fuera de línea base", con
  su motivo y los otros TOP del episodio; `stats` suma `N_fuera_linea_base`.
  Aviso desplegable nuevo (`pipeline/panel/fuera_linea_base.py`) en el panel
  del país y del centro. `columna_fecha_ingreso()` pasa de `wide_top.py` a
  `validacion_top.py`. Nombres de las etapas de la versión 2 también en la
  tarjeta de `metricas.py`, el subtítulo de `ranking.py` y la columna "Etapa
  registrada" de "TOP sin ingreso". `tests/test_reportes.py` ajustado a la hoja
  nueva y al texto nuevo de la etapa; 11 pruebas nuevas en `tests/test_top_v2.py`.

- TOP versión 2 en los reportes, parte 1 (no cambia ningún indicador).
  `RENAME_MAP` de `app.py` etiqueta `fecha_ingreso` como "Fecha de ingreso",
  así que la Base Wide muestra "Fecha de ingreso_TOP1" y "_TOP2". Columna nueva
  "Días desde el ingreso_TOP1" y "_TOP2" al lado de cada fecha de ingreso
  (`agregar_dias_desde_ingreso()` en `pipeline/wide_top.py`): fecha de
  entrevista menos la fecha de ingreso del episodio, que es la del TOP1 porque
  solo el TOP de ingreso la pide. Vacía si esa fecha falta o no se entiende;
  no se rellena. `pipeline/panel/avance_centros.py` muestra las etapas con los
  nombres de la versión 2: "Ingreso (inicio del tratamiento)", "Revisión
  durante el tratamiento", "Egreso (alta o término)" y "Después del egreso".
  Pruebas en `tests/test_top_v2.py`.

- Bolivia con el selector de centros con nombre: `index_bolivia.html` muestra
  "CÓDIGO · Nombre" con los nombres cortos que confirmó Bolivia (correo de Renzo
  Vargas, 9-dic-2026) y deja buscar por código o nombre. A la base sigue
  llegando solo el código. CSS, bloque de JavaScript y validación al enviar
  copiados sin cambios de `index_honduras.html`. Mismos diez centros. Bolivia
  se suma a `CON_NOMBRE` en `tests/test_selector_centros.py`, con una prueba de
  los diez nombres. Revisado en el navegador: la búsqueda sin tildes encuentra
  el centro, al elegir queda solo el código y el texto libre bloquea el envío.

## 2026-12-08

- Honduras, país nuevo. Formulario `index_honduras.html`, copia de
  `index_elsalvador.html` (la que ya tiene crack y el selector con nombre):
  título y portada de Honduras, guarda `pais:'Honduras'`, los siete centros
  aprobados el 28-nov-2026 con su nombre (CAIDT01, CAIDS02, CICR03, HSR04,
  CREA05, FENIX06, CERE07; ninguno existe en otro país). Sustancias y unidades
  según el PDF "TOP Honduras (noviembre 2026)": alcohol, marihuana
  (cigarrillos/día), crack, cocaína (gramos/día) y metanfetamina (cristal) en
  gramos/día, que reemplaza a los sedantes; tranquilizantes y pastillas van en
  "Otra sustancia problema". Etiquetas de transgresión ("Venta de droga",
  "Riña") y de la sección 3 tomadas del PDF. `app.py`: Honduras en
  `PAISES_CONFIG`, `PAISES_ACTIVOS`, `PAISES_CON_CLAVES` y `PAISES_CORRECCION`,
  con su clave `PASSWORD_HONDURAS`. `validacion_top.py`: categorías y etiqueta
  "Metanfetamina (cristal)" de Honduras; la detección por sustancias ahora
  reconoce Honduras por crack más metanfetamina, y el crack solo o la
  metanfetamina sola ya no dicen el país (ver DECISIONES.md, "El crack solo y la
  metanfetamina sola tampoco dicen el país"). `correccion.py` y
  `gestion_claves.py` leen su lista de `index_honduras.html`. Pruebas en
  `tests/test_honduras.py`, y Honduras sumado a las de formularios, reportes y
  selector.
- Selector de centros con nombre en `index_ecuador.html`, `index_mexicocij.html`,
  `index_mexico.html` e `index_elsalvador.html`. La lista muestra
  "CÓDIGO · Nombre" y se busca escribiendo parte del código o del nombre, sin
  importar tildes ni mayúsculas. Cada `<option>` lleva ahora el código en
  `value`; un bloque de JavaScript y CSS, igual en los cuatro, esconde el select
  y pone encima el buscador. A la base sigue llegando solo el código en
  `centro`; el texto libre deja el centro vacío y el envío se bloquea con "Elija
  el centro de la lista". Sin librerías externas; los links no cambian. Ver
  DECISIONES.md, "El selector de centros guarda solo el código".
- Nombres: Ecuador, 46, planilla de la contraparte del MSP del 17-nov-2026, con
  SAI001788 corregido a "HOSPITAL ALBERTO CORREA CORNEJO" según su correo del
  mismo día. México CIJ, 21, planilla de la contraparte de México CIJ del
  10-nov-2026. México IMSS-Bienestar, planilla de la contraparte de
  IMSS-Bienestar del 4-dic-2026. El Salvador, nombres aprobados por la
  contraparte de El Salvador el 8-dic-2026. Se quitaron
  espacios sobrantes al final de dos nombres y las comillas dobles se escriben
  `&quot;` en el HTML. Ningún nombre pasa de 40 caracteres. Los códigos de cada
  planilla coinciden con los del formulario.
- México IMSS-Bienestar: la lista queda con los 11 centros marcados "Sí" más
  DFIMB002826 (CECOSAMA "VALLE MADERO"), 12 en total, y se retiran los otros 21
  marcados "No". Valle Madero estaba marcado "No" en la planilla, pero IMSS
  confirmó el 2026-12-08 que sigue participando: queda con su nombre. No se
  borró ningún registro: 12 de los 21 retirados tienen
  TOP en la base (50 al 8-dic-2026) y siguen ahí; ninguno tiene clave de
  plataforma.
- El Salvador: tres centros nuevos, ALA (Asociación REMAR), FRI (Escapa por tu
  Vida) y NER (Hogar CREA El Salvador). Se verificó que esos códigos no están
  en ningún otro formulario ni en `top_registros`, `irt_registros`,
  `centro_credenciales` ni `centro_bitacora`.
- Pruebas nuevas en `tests/test_selector_centros.py`: lo que se envía es el
  código, no se puede enviar un centro fuera de la lista, cada código tiene a lo
  sumo un nombre, el selector es igual en los cuatro formularios y la app sigue
  leyendo solo códigos. Las pruebas leen el HTML; el comportamiento se revisó a
  mano en un navegador con el archivo local y el envío interceptado: búsqueda,
  elección con Enter, texto libre rechazado y `"centro":"ALA"` en el envío, sin
  el nombre.

## 2026-12-07

- Respaldo semanal automático de la base, fuera del repositorio (el script y su
  configuración viven en `%USERPROFILE%\.qalat_respaldo` del PC de Rodrigo, no
  en GitHub). Ahora se conecta a Postgres con el usuario `respaldo_lectura`
  (sesión en solo lectura, `default_transaction_read_only=on`) en vez de la
  clave secreta de la API, por el pooler de Supabase `aws-1-us-east-1` (en
  `aws-0` el usuario no existe), porque la conexión directa es solo IPv6 y no
  responde desde ese PC. Baja en una sola transacción todas las tablas de
  `public` que ese usuario puede leer, en consultas de 1000 filas, y compara el
  conteo de cada una antes de guardar. El pooler cortaba la conexión a mitad de
  `top_registros_backup` (18 MB) cuando se pedía de una vez; si igual hay un
  corte, reintenta hasta 3 veces. Deja un `.xlsx` y un `.json.gz` con fecha en
  `C:\Users\porti\Respaldos QALAT`, carpeta local fuera del repositorio y fuera
  de OneDrive (no se sincroniza con ninguna nube), conserva 12 y anota cada
  ejecución en `respaldo_log.txt`. Quedan fuera, por falta de permiso a
  propósito: `centro_credenciales`, `pais_admin` y
  `backup_credenciales_grupo4_20261019`. Tarea de Windows "Respaldo QALAT
  semanal", lunes 10:00, solo con la sesión de Windows iniciada. Entre el 23 de
  noviembre y el 7 de diciembre corrió tres veces y falló las tres por falta de
  clave: no hubo respaldos en ese período. Primer respaldo completo el 7 de
  diciembre a las 22:03, lanzado por la propia tarea: 30 tablas, 16.155 filas,
  `top_registros` con 2615, igual al conteo de la base en ese momento.

## 2026-11-24

- Bolivia, país nuevo. Formulario `index_bolivia.html`, copia de `index.html`
  (Perú, TOP versión 2): título "TOP Bolivia", guarda `pais:'Bolivia'`, los diez
  centros TJ1PP126, CH1PP126, LP1PP126 a LP4PP126, SC1PP126, SC2PP126, CBA1PP126
  y CBA2PP126, y los rótulos Hurto (sin violencia), Robo (con violencia), Riña y
  Días asistidos al Colegio, Instituto, Universidad o Centro de capacitación.
  Mismas sustancias y campos que Perú. `app.py`: Bolivia en `PAISES_CONFIG`,
  `PAISES_ACTIVOS`, `SECRET_KEY_MAP` (`PASSWORD_BOLIVIA`), `PAISES_CON_CLAVES` y
  `PAISES_CORRECCION`. `pipeline/panel/correccion.py` y
  `pipeline/panel/gestion_claves.py`: Bolivia en `FORMULARIO_POR_PAIS`.
  `pipeline/validacion_top.py`: Bolivia en `CATEGORIAS_POR_PAIS`.
- `detectar_pais` sin columna de país mira los códigos de centro contra la lista
  de cada formulario (`FORMULARIO_POR_PAIS` y `centros_por_pais` nuevos en
  `pipeline/validacion_top.py`). La pasta base sola ya no devuelve Perú sino
  None, porque también es de Bolivia. Ver DECISIONES.md, "La pasta base sola no
  dice el país".
- Pestaña Reportes: con cero registros avisa "Aún no hay registros para <país>
  en la base" en vez de mostrar solo "0 registros cargados".
- Pruebas nuevas en `tests/test_bolivia.py`: el formulario, la detección de país
  y el perfil Bolivia con cero registros (login, panel, Reportes, Corrección y
  Claves de centros sin errores). Bolivia se suma a `tests/test_formularios.py`
  y a `tests/test_reportes.py`.

## 2026-11-17

- Formularios TOP versión 2, en los siete (`index.html`, `index_ecuador.html`,
  `index_elsalvador.html`, `index_mexico.html`, `index_mexicocij.html`,
  `index_montefenix.html`, `index_mahanaim.html`): las etapas muestran los
  nombres nuevos con los mismos valores guardados; campo nuevo "Fecha de ingreso
  al tratamiento", visible y obligatorio solo en Ingreso, no posterior a la
  entrevista, enviado a `top_registros.fecha_ingreso` (null en las demás etapas);
  el aviso de etapa explica que Ingreso es el primer TOP del tratamiento, también
  en reingresos y derivaciones. `pipeline/panel/correccion.py` agrega
  `fecha_ingreso` a `FECHAS`. SQL de la columna en `sql/fecha_ingreso.sql`, a
  ejecutar antes de publicar. La base sintética de las pruebas trae
  `fecha_ingreso`; la Base Wide la arrastra sola como `fecha_ingreso_TOP1` y
  `_TOP2`. Pruebas nuevas en `tests/test_formularios.py` y
  `tests/test_correccion.py`. Ver DECISIONES.md, "TOP versión 2".
- Corrección de registros: `fecha_ingreso` pasa a `IDENTIFICACION` en
  `pipeline/panel/correccion.py`, así se muestra con los datos de identificación
  y no con el consumo. `construir_cambios` rechaza una fecha de ingreso posterior
  a la fecha de entrevista, al corregir cualquiera de las dos, igual que el
  formulario y sin límite de días. Pruebas nuevas en `tests/test_correccion.py`.

## 2026-11-14

- Reportes: `pipeline/runner.py` fija UTF-8 en los dos extremos del proceso
  aparte que arma el Word, el Excel de seguimiento y el PowerPoint
  (`PYTHONIOENCODING` para el hijo y `encoding='utf-8', errors='replace'` en
  `subprocess.run`, constante `_ENCODING_SUBPROCESO`). En Windows la salida se
  leía como cp1252, "Todavía" llegaba como "TodavÃ­a" y el aviso de falta de
  datos se mostraba como error técnico: fallaban 2 pruebas en una máquina
  Windows. En Linux (GitHub y Streamlit Cloud) no fallaba porque los dos
  extremos coincidían por defecto. Prueba nueva en `tests/test_reportes.py` que
  impone UTF-16 al proceso del reporte, así detecta el defecto en cualquier
  sistema. Pasan 302 y se saltan 9.

## 2026-11-01

- Despliegue: `requirements.txt` pasa de rangos a versiones exactas, las 49 que
  instaló Streamlit Cloud el 2026-11-01 (Python 3.14.10), con `pyarrow==24.0.0`
  en vez de la 26 que se cae. Las 39 llamadas con `use_container_width=True`
  pasan a `width='stretch'` (16 archivos del panel y `app.py`), sin cambio
  visible. Nuevo `.github/workflows/pruebas.yml`: corre todas las pruebas con
  Python 3.14 y esas versiones en cada cambio. Se creó desde la web de GitHub,
  porque el token no tiene permiso `workflow`. Pruebas nuevas en
  `tests/test_despliegue.py`. Primera corrida en GitHub: 300 pasan y 9 se saltan
  (las de Postgres local). Avisó que pandas 4 retira `inplace`; el único uso
  (`wide_top.py`, renombrar la columna de sustancia) pasa a asignación.
- Corrección de registros dentro de la app, con autorización de Rodrigo.
  Migración `correccion_registros_con_bitacora` (`sql/correccion_registros.sql`):
  tablas `top_correcciones` y `top_registros_auditoria` (RLS, sin permisos para el
  rol público), disparador `trg_auditar_top_registros` (AFTER UPDATE OR DELETE) y
  función `corregir_registro()`, ejecutable solo por `service_role`. Probada en un
  Postgres local y en la base real dentro de una transacción revertida: corrige,
  rechaza otro país, anota el cambio y la auditoría registra `service_role`.
- App: la pestaña "Corrección de registros" usa el módulo nuevo
  `pipeline/panel/correccion.py` en vez del aviso de mantenimiento. Campos y
  listas salen del formulario TOP del país. Después de guardar se limpian las
  cachés del panel y de Reportes.
- Pruebas nuevas en `tests/test_correccion.py` (63, incluidas las de la función en
  Postgres, que se saltan si `pgserver` no está instalado). Pasan las 295.
- Seguridad, con autorización de Rodrigo: migración `permisos_publicos_minimos`
  (`sql/permisos_publicos.sql`). El rol público queda solo con INSERT en
  `top_registros` e `inscripciones_laboratorio`; sin permisos en el resto de las
  tablas (salvo `irt_registros`, pendiente) y sin EXECUTE en `validar_login_centro`,
  `admin_*` ni `rls_auto_enable`, que pasan a `service_role`. Lo nuevo en `public`
  nace cerrado (ALTER DEFAULT PRIVILEGES). Respaldo en
  `backup_permisos_publicos_20261101` (139 filas). `sql/admin_claves_centros.sql`
  ya no abre esas funciones al rol público. Comprobado con transacciones revertidas.
- Se sacaron del repositorio los 14 códigos de pacientes que había en
  `PENDIENTES.md` y `CHANGELOG.md`; quedan los números de registro. Siguen en el
  historial de git, porque el repositorio es público.
- Los siete formularios de corrección (`correccion_top_*.html`) pasan a ser un aviso
  que remite a la pestaña de la app; ya no llevan la llave pública ni el código que
  modificaba la base. Siete pruebas nuevas en `tests/test_formularios.py`; pasan
  las 302.

## 2026-10-31

- Seguridad, con autorización de Rodrigo: el rol público de Supabase queda solo
  con permiso de agregar en `top_registros`. Migración
  `cerrar_lectura_publica_top` (`sql/permisos_top_registros.sql`): se quitan las
  políticas `select_publico_v2` y `permitir_update_correccion`, y los permisos de
  tabla de `anon` y `authenticated` salvo INSERT. Respaldo de lo que había en
  `backup_permisos_top_20261031` (18 filas, RLS, sin permisos). Comprobado en la
  base con transacciones revertidas: `anon` ya no lee ni modifica, y sí agrega.
- App: la pestaña "Corrección de registros" ya no enlaza los formularios de
  corrección, que dejaron de funcionar; muestra un aviso de mantenimiento con lo
  que hay que mandar por correo. Ver DECISIONES.md, "La base de pacientes no se
  lee ni se modifica con la llave pública".
- Pruebas nuevas en `tests/test_formularios.py`: los siete formularios de captura
  solo agregan con `return=minimal`, la app no enlaza los formularios de
  corrección y el SQL de permisos deja al rol público solo agregar. Pasan las 232.

## 2026-10-30

- Base Wide: hoja nueva "TOP sin ingreso", la séptima, con los TOP que quedan
  fuera por no tener un TOP de ingreso antes en ese centro: centro, código,
  fecha, etapa registrada y número de registro. `procesar_wide()` devuelve además
  `sin_ingreso` y `stats['N_sin_ingreso']`. Ninguna cifra cambia. Probado con los
  45 TOP reales de CIJ: la hoja muestra solo el registro 2442 y la Base Wide
  sigue con 40 episodios. Tres pruebas nuevas en `tests/test_reportes.py`; pasan
  las 223. Ver DECISIONES.md, "Los TOP sin ingreso se listan aparte".

## 2026-10-27

- Despliegue: la app TOP se volvió a crear en Streamlit Cloud desde
  `Portilla3/App-TOP-3-Paises` (antes estaba registrada como `qalat-top-ecuador`,
  el nombre viejo del repositorio, y por eso los pushes no se desplegaban solos).
  Secretos copiados por Rodrigo desde la app anterior. Este commit sirve también
  de prueba de que el despliegue automático funciona.

- Datos, con autorización de Rodrigo: los 7 TOP de SLIMB000615 (Hospital
  Psiquiátrico de Sinaloa, IMSS-Bienestar) pasan de "en_tratamiento" a "ingreso",
  según la respuesta del centro a la consulta de la contraparte de
  IMSS-Bienestar ("¿Era ingreso?": Sí en los 7). Ids 1361, 1362, 1646, 1647, 1648, 2258 y 2259; cada paciente tenía un
  solo TOP. Respaldo en `backup_sinaloa_etapa_20261027` (RLS, sin permisos),
  conteo 7 = actualizadas 7.

- Login de centro: tolera el texto pegado. Si lo escrito no es un código, busca
  entre sus palabras el de un centro con clave activa ("SJA🇸🇻 El Sa" → SJA), y si
  la clave falla tal cual la prueba sin los espacios del borde. Migración
  `login_centro_texto_pegado`; ver DECISIONES.md, "El login tolera el texto
  pegado". Ninguna clave ni código de centro cambió.
- Claves nuevas del módulo: solo mayúsculas y números, sin 0/O ni 1/I (migración
  `claves_generadas_mayusculas`). Las claves ya entregadas no cambian.
- Verificado en producción: los dos cuerpos de función son idénticos al
  repositorio y los permisos se mantienen. Simulación con la fila de ensayo
  CENTRO_PRUEBA (país 'Test'): respaldo en `backup_centro_prueba_20261027` (RLS,
  sin permisos), clave temporal, cinco casos (texto pegado, minúscula con espacio,
  salto de línea: entran; clave en minúscula o incompleta: fallan) y restauración
  exacta, con la misma huella md5 que el respaldo. Las filas 134 a 138 de
  `centro_bitacora` son de esa prueba.

- Formularios (los siete): el promedio de consumo por día no acepta negativos
  (`min="0"` y bloqueo al enviar, con el campo marcado en rojo). Sin máximo. Probado
  en un navegador simulado (jsdom) con Perú, México y Ecuador. Prueba nueva en
  `tests/test_formularios.py`.

- Claves de centros: el selector para crear o restablecer muestra solo los códigos
  de la lista de centros del formulario TOP del país; se quitó "(otro código)" y el
  campo de texto libre. Revisado contra la base: todos los centros con TOP y todas
  las claves existentes están en su formulario.

- Claves de centros: Monte Fénix y Mahanaim no ven la pestaña ni aparecen en el
  selector de UNODC (`SIN_GESTION_DE_CLAVES` en `app.py`). Cada una es un solo
  centro y su perfil de institución ya es el del centro. Verificado con la app
  completa para Perú, México, Monte Fénix, Mahanaim y UNODC.

- Claves de centros: nueva pestaña "🔑 Claves de centros" en el perfil de país
  (`pipeline/panel/gestion_claves.py`). Con la clave de administrador del país,
  el gobierno ve sus centros, si tienen clave y cuándo entraron por última vez,
  y crea, restablece o desactiva claves. UNODC elige el país. Al cerrar sesión se
  borra la clave de administrador. En Supabase, `sql/admin_claves_centros.sql`:
  tabla `pais_admin` (RLS, sin permisos, política restrictiva), tres funciones
  públicas y dos internas, e índice único sobre el código de centro normalizado.
  Probado en un Postgres local con crypt simulado: flujo completo, bloqueo a los
  5 intentos, desbloqueo a los 15 minutos y permisos de anon. 18 pruebas nuevas
  en `tests/test_gestion_claves.py`.
  Aplicado en Supabase con autorización de Rodrigo (migración
  `admin_claves_centros`). Verificado en producción: los cinco cuerpos de función
  son idénticos al archivo, anon no lee `pais_admin` ni llama las internas, y el
  camino completo con bcrypt real responde. La clave de administrador temporal
  del país 'Test' usada para esa prueba se borró. `pais_admin` queda vacía.

- Prueba de humo de los reportes: `tests/test_reportes.py`, con la base
  sintética de `tests/datos_sinteticos.py`. Arma la wide y los seis reportes en
  Perú, Ecuador, El Salvador y México, el camino del centro, el filtro de periodo
  y los tres casos del incidente del 2026-09-09 (sustancia sin consumidores,
  centro sin ingreso, base sin seguimiento). 43 pruebas, un minuto y medio. Se
  comprobó que fallan si se reintroduce un error en el PowerPoint de ingreso o el
  `max()` sobre `None` del defecto 1.

- Panel: las tarjetas cuentan con el mismo criterio que los gráficos, y el segundo
  TOP se identifica en un solo lugar. Es el trabajo autorizado el 2026-09-10.
  - `seguimiento_core.top2_por_paciente()`: una fila por paciente con su TOP1 y su
    TOP2. `calcular_seguimiento()` la usa por dentro; da los mismos números que
    antes en los siete países con umbral 90, 60 y 0 (comparado con datos reales).
  - Semáforo de seguimiento, tiempo entre TOP1 y TOP2 y
    `config.continuidad_por_centro()` dejan de buscar el TOP2 por la etiqueta
    `etapa` y llaman al core. El semáforo incluye ahora a los pacientes cuyo primer
    TOP no es de ingreso y lo dice en su nota; sus urgentes son exactamente los
    elegibles sin TOP2 de la tarjeta "Con seguimiento (TOP2)".
  - `continuidad_por_centro()` devuelve `n_pacientes`, `n_con_top2` y
    `pct_aplicacion`: es el % de aplicación del TOP de seguimiento, sobre todos los
    pacientes del centro.
  - Tarjeta "Pacientes ingresados" del panel de país y del centro, e ingresos del
    mes: salen de `lineas_base()` (episodios), como el perfil al ingreso. La tabla
    "Tu centro frente al promedio nacional" usa la misma población.
  - Tarjeta "Total de registros": el desglose muestra las cuatro etapas y "otra
    etiqueta", y suma el total. Antes decía "X ingresos + Y seguimientos".
  - Rótulos: "Con seguimiento (TOP2)" en la tarjeta, el gráfico por centro, el Excel
    y el PPT de seguimiento; "Aplicación del TOP de seguimiento" en la tarjeta del
    centro y en el Excel de avance (antes "% Continuidad").
  - Gráfico de sustancia principal: el desglose de "Otra sustancia" al pasar el
    mouse comparaba contra el literal 'Otras' y salía siempre vacío. Quien escribió
    solo "otra" va aparte del detalle de drogas.
  - 10 pruebas nuevas en `tests/test_decisiones.py`.

- Datos, con autorización de Rodrigo y respaldo en `backup_limpieza_20261027` (48
  filas, RLS activo, sin permisos): borradas las 39 copias viejas de TOP duplicados
  ya reemplazadas por la última carga (el borrado exige que exista una copia más
  nueva del mismo TOP); borradas las copias viejas de 2 TOP vueltos a cargar con
  la etapa corregida (uno de CJR y uno de EESS02SB); 7 TOP de Perú con
  etapa "seguimiento1" o "seguimiento2" y un ingreso anterior pasan a
  "seguimiento". Quedan 9 grupos duplicados dudosos (19 registros) y 25 TOP de
  Perú con "seguimiento1/2" sin ingreso previo, a confirmar con los centros.

- Formularios de Perú (`index.html`), Ecuador y El Salvador: no dejan guardar si
  el código no coincide con la fecha de nacimiento, igual que los cuatro de México.
  Como la fecha de nacimiento viene de un selector de fecha, también impide códigos
  con fechas que no existen (como DDDD12345678). Nueva prueba
  `tests/test_formularios.py`: los siete formularios deben bloquear igual y tener el
  mismo formato de código y las mismas reglas de fecha.

- Datos: borrado el registro de prueba DDDD12345678 (id 955, SRIMB000931, entrevistador
  "PACO LACO", cargado el 22 de junio), con autorización de Rodrigo. Respaldo en
  `backup_registro_prueba_dddd_20261027` (RLS activo, sin permisos para anon ni
  authenticated). Pasó porque el formulario solo exige 4 letras y 8 números, y el
  cruce con la fecha de nacimiento de México todavía no bloqueaba en junio.

## 2026-10-26

- Datos: corregidos días de trabajo, días de educación y robo de los 402 TOP
  migrados desde JotForm, y los textos "nan" pasados a NULL. Bloques con valores
  imposibles quedan en blanco. Detalle en INCIDENTES.md; SQL en
  `sql/correcciones/2026-10-26_migracion_trabajo_educacion_robo.sql`.

- Datos: corregida la salud psicológica de los 402 TOP migrados desde JotForm,
  que tenían los días de violencia intrafamiliar de la última semana. Respaldo,
  conteo y huella antes y después; detalle en INCIDENTES.md. SQL en
  `sql/correcciones/2026-10-26_salud_psicologica_migracion.sql`.

- `tools/errores_graves.sql`: consulta de errores graves de registro por grupo y
  por mes de carga, con el criterio de DECISIONES.md. Solo lee. Excluye las dos
  migraciones de JotForm y cuenta la última carga de cada TOP.

## 2026-10-25

### Con los TOP cargados dos veces se usa la última versión, no la primera
`quedarse_con_ultima_version()` en `pipeline/validacion_top.py`, usada por
`procesar_wide()` al deduplicar y por `lineas_base()` al elegir el TOP de
ingreso de cada episodio. Conserva la copia de `created_at` mayor, con `id` como
desempate. Sin ninguna de las dos columnas, conserva la primera, como antes.

Había 45 grupos de registros con el mismo centro, paciente, etapa y fecha. En 41
las copias eran distintas: centros que volvieron a cargar un TOP para corregirlo
y TOP que habían entrado por la migración del piloto y se cargaron de nuevo. Se
conservaba la primera copia, así que la corrección no llegaba a los informes.
Cambian 41 TOP, 37 de ingreso.

Siete pruebas nuevas, 113 en total.

### Queda escrita la regla de las semanas en blanco en sustancias
El atajo del cero ya funcionaba en los formularios pero no estaba en ningún
documento. Entra en `DECISIONES.md` y en `QALAT_REGLAS_DE_CALCULO.md`, junto con
el descarte de exigir las cuatro semanas cuando hay consumo. Sin cambios de
código.

## 2026-10-19

### Cinco centros nuevos de Perú en el formulario TOP
`index.html`, que es el formulario de Perú, suma EESS34AS, EESS35SG, EESS36IH,
EESS37BA y EESS38BV a la lista de centros, que pasa de 33 a 38. Son centros que
Rodrigo capacitó en octubre para cargar TOP.

El 18 de octubre, desde el chat de correos, a esos cinco se les crearon claves
de acceso a la plataforma en lugar de agregarlos al formulario. Eso los dejaba
sin poder cargar ningún TOP y con un acceso que todavía no necesitan, porque
no tienen datos que ver.

## 2026-10-18

### `validar_login_centro()` deja de distinguir mayúsculas en el código de centro
Migración `login_centro_insensible_a_mayusculas`, aplicada en producción desde el
chat de correos. La entrada y la columna se comparan con `upper(trim(...))`. La
clave no se toca: bcrypt sigue comparando exacto.

Verificado contra la base el 2026-10-19: la definición vigente coincide con lo
declarado, y no hay dos credenciales que colisionen al normalizar.

**Impacto real, medido sobre los 31 intentos fallidos que hubo antes del
cambio:** resuelve 4. Los otros 27 se reparten en 12 que escribieron el código
bien y fallaron por la clave, y 15 que pegaron texto desde WhatsApp. El arreglo
es correcto y no hace daño, pero no es la causa principal de que los centros no
entren.

### Las funciones de la base pasan a estar versionadas
`sql/validar_login_centro.sql`. Hasta ahora la única copia de las funciones era
la de producción: un cambio hecho desde cualquier sesión se perdía sin rastro y
sin forma de compararlo. Esta es la primera; faltan las demás.

### Cuatro pruebas del login de centro
`tests/test_login_centro.py`. No ejecutan la función, que vive en Supabase:
verifican que el archivo versionado conserve las decisiones, que la clave no se
normalice, que no se pierdan `SECURITY DEFINER` ni el `search_path` fijo, y que
la bitácora siga guardando lo que la persona escribió. Esa última columna es la
que permitió medir por qué fallan los logins.

Ciento seis pruebas en total.

## 2026-09-10

### Se eliminó la pestaña de migración JotForm y el botón de borrado por país
`app.py` pierde la pestaña completa "📥 Migración JotForm (obsoleta)" y las cinco
funciones que solo ella usaba: `_migrar_excel_jotform`, `_insertar_lote_supabase`,
`_eliminar_por_pais`, y las dos que ya no llamaba nadie desde `e176885`,
`_actualizar_registro` y `_eliminar_registro`. Con eso desaparece el botón que
borraba todos los registros de un país entero con solo escribir BORRAR en una
caja de texto, y también el `st.json(registros_migra[0])` que volcaba en pantalla
un registro de paciente completo, más los cinco `except:` desnudos que quedaban
en el archivo.

La app pasa de cinco pestañas a cuatro para UNODC. Las de países no cambian.

Verificado antes de tocar: búsqueda en todo el repositorio confirmando que las
cinco funciones no se llamaban desde ningún otro lugar. `py_compile` limpio,
`pyflakes` sin avisos nuevos, 102 pruebas pasando. El fundamento está en
`DECISIONES.md`, "La app no borra registros de producción".

---

## 2026-09-02

### Un centro sin ningún TOP de ingreso reventaba el pipeline
`procesar_wide(filtro_centro=...)` fallaba con `KeyError: '_episodio'` cuando el
centro filtrado no tenía ningún TOP de ingreso: `pd.DataFrame([])` sale sin
columnas. Son tres centros al 2026-09-02, dos de México y uno de Ecuador. Ahora
devuelve un Wide vacío con la estructura correcta y lo deja anotado en el log.

Salió al extender la verificación al nivel centro, que es un camino distinto:
el Wide filtra con `filtro_centro` antes de armar los episodios y el panel filtra
el DataFrame después.

### La verificación de coincidencia cubre los 91 centros
`tools/verificar_coincidencia.py` compara ahora por país y por centro. Los 91
centros dan idéntico en pacientes contados y distribución de sustancia
principal. Ciento dos pruebas.

### Cuatro módulos dejaban fuera del informe a quien declaró otro sexo
`caract_excel.py`, `word_caract.py`, `word_seg.py` y `pptx_caract.py` calculaban
el N válido de sexo con `isin(['H','M'])`, así que las personas con `O` no
entraban ni al denominador ni al gráfico. El panel sí las contaba, de modo que
Perú y Ecuador daban un N distinto en cada salida. Son dos personas, una en cada
país. El N válido pasa a ser `notna()` y los cuatro módulos dibujan las tres
categorías del instrumento, aunque alguna venga en cero.

El pie del informe pasa a decir los dos números: cuántas personas ingresaron y
sobre cuántas se calcularon los porcentajes.

Doce pruebas nuevas, ciento dos en total.

### Los rangos de edad se calculaban con dos criterios distintos
El panel clasificaba con `int(edad) < 18` y los cuatro módulos de reporte con
`pd.cut(bins=[0,17,30,...])`. Como la edad es un número con decimales, alguien
de 17 años y medio caía en "Menos de 18" en el panel y en "18 a 30" en los
informes. En México eso daba 21 contra 22 personas en el mismo rango.

`rango_etario()` y `rangos_etarios()` en `validacion_top.py` cuentan los años
cumplidos, que es el criterio del panel. Los cinco módulos los usan.

### El panel mostraba dos nombres para la misma sustancia
El gráfico de prevalencia dibujaba la categoría interna y el de días la etiqueta
del país, así que en México uno decía "Cocaína" y el otro "Cocaína/crack" para
los mismos pacientes. Ambos usan la etiqueta.

### Pie de texto desactualizado en el Word de caracterización
Decía "solo se listan las sustancias con al menos un consumidor registrado",
que dejó de ser cierto cuando los gráficos pasaron a mostrar todas.

### El panel y los reportes dan los mismos números
`tools/verificar_coincidencia.py` corre los dos caminos sobre el mismo archivo y
compara indicador por indicador: pacientes, N válido, distribución de sustancia
principal, porcentaje de mujeres y promedio de días de cada sustancia. Sobre los
1.475 registros, los cuatro países coinciden en todo.

Para llegar ahí faltaban tres cosas.

**Los gráficos de `pptx_caract.py` y `word_caract.py` se saltaban las categorías
sin casos.** Ahora recorren `categorias_pais()` y dibujan todas, con "sin dato"
sobre las vacías. Alcanza a los tres gráficos de sustancias de cada módulo.

**El promedio de días de la sustancia principal excluía los ceros.** Filtraba
`v > 0`, así que dejaba fuera a quienes ingresaron en abstinencia de su propia
droga problema, justo lo que `DECISIONES.md` manda incluir desde el 1 de
septiembre. El de días por sustancia sí debe filtrarlos y se mantiene.

**La deduplicación del Wide se llevaba por delante un TOP de ingreso.**
`drop_duplicates` usaba código y fecha; un paciente con sus tres registros sin
fecha perdía el de ingreso y su episodio desaparecía de los reportes, pero no
del panel. La clave ahora incluye centro y etapa.

`columna_de_sustancia()` en `validacion_top.py` resuelve el nombre de la columna
de días en los dos formatos, el corto de Supabase y el largo del Base Wide, para
que ambos caminos busquen igual.

Cuatro pruebas nuevas, noventa en total.

### Aviso de etapa en los siete formularios de captura
Cuando la etapa elegida es `en tratamiento` o `seguimiento`, antes de enviar
aparece una confirmación que recuerda que un paciente recién ingresado lleva
etapa `ingreso` aunque venga derivado. Uno de los dos botones corrige la etapa y
envía; el otro envía tal cual.

Es JavaScript local: no consulta la base, no agrega espera ni un punto de falla.
De los 182 pacientes sin TOP de ingreso al 2026-09-02, 111 marcaron
`en tratamiento` y 43 `seguimiento`.

### La unidad de análisis pasa a ser el episodio de tratamiento
`construir_episodios()` y `lineas_base()` en `pipeline/validacion_top.py`. Un TOP
con etapa de ingreso abre un episodio, identificado por
`código|centro|fecha del ingreso`; los TOP siguientes del mismo paciente en el
mismo centro le pertenecen hasta que aparezca otro ingreso. Lo anterior a
cualquier ingreso queda fuera.

Antes había dos criterios conviviendo. `procesar_wide()` tomaba el registro más
antiguo de cada código como TOP 1, sin mirar la etapa ni el centro, y contaba
1.326 pacientes. El panel comparaba `etapa == 'ingreso'` como texto y contaba
1.199 registros. Con episodios ambos cuentan 1.162.

`procesar_wide()` arma los TOP 1 y TOP 2 por episodio, y `edad.py`,
`piramide.py`, `salud.py`, `transgresion.py`, `dias_consumo.py` y
`sustancia.py` reemplazan su filtro por `lineas_base()`.

Los porcentajes se mueven poco, menos de un punto en la distribución de sexo de
los cuatro países. Lo que cambia es el N, y que los dos caminos por fin cuentan
lo mismo.

Quince pruebas nuevas, ochenta y seis en total.

### `tools/comparar_panel_wide.py` mide la brecha entre los dos caminos
Los reportes leen el Base Wide y el panel lee los registros crudos. El script
corre los dos criterios sobre el mismo archivo y compara pacientes contados,
sustancia principal y sexo.

Primera corrida sobre los 1.475 registros: el panel cuenta 1.199 pacientes y los
reportes 1.326. La diferencia son 182 pacientes que no tienen ningún registro
con `etapa=ingreso` y que el panel descarta al comparar ese texto exacto.

### Los seis módulos de reporte usan la taxonomía madre
`caract_excel.py`, `seg_excel.py`, `word_caract.py`, `word_seg.py`,
`pptx_caract.py` y `pptx_seg.py` tenían cada uno su copia de `norm_sust()`, con
vocabularios que no coincidían entre sí ni con `wide_top.py`. Ahora la función
conserva el nombre pero delega en `clasificar_sustancia()`, y recibe el país
detectado de los datos.

Las tres listas de categorías escritas a mano en `caract_excel.py`,
`seg_excel.py` y `word_seg.py` se reemplazan por `categorias_pais()`, y las
tablas dejan de saltarse las categorías en cero: se muestran todas las del país,
que es lo que hace comparables los informes entre centros y en el tiempo.

Con esto se salda la deuda que dejaba
`test_el_clasificador_de_sustancias_no_esta_duplicado` en `xfail(strict=True)`.
El marcador se quita, tal como estaba previsto. Setenta y una pruebas.

### El panel aplica la taxonomía por país y muestra todas las categorías
`pipeline/panel/dias_consumo.py` y `pipeline/panel/sustancia.py` usan
`clasificar_sustancia()` con el país detectado de los datos, en lugar del mapeo
`_CAT_A_COL`, cuyas claves nunca coincidían con lo que el clasificador devolvía.

Tres cambios de comportamiento, los tres decididos hoy:

**Se muestran todas las categorías del país**, seis o siete según el formulario,
aunque alguna venga en cero. El gráfico de prevalencia tenía un corte de las
cinco más frecuentes, y por eso mostraba Tusi en Perú mientras el de días
mostraba Sedantes: dos gráficos de la misma pantalla con sustancias distintas.
Ahora los dos recorren la misma lista.

**El n va bajo cada barra** en el gráfico de días. Al mostrar todas las
categorías, una barra de siete pacientes se dibuja igual de alta que una de
trescientos, y sin el n se leen con el mismo peso.

**El denominador de prevalencia son los que declararon una sustancia.** Antes
era el total de pacientes al ingreso, así que quien dejó la pregunta en blanco
diluía los porcentajes de los demás y la suma no daba cien.

Las etiquetas siguen la convención de cada país: Ecuador ve "Pasta Base/basuco"
y México verá "Cocaína/crack", sin que cambie la categoría con que se calcula.

### El clasificador reconoce las respuestas vacías de una letra
`clasificar_sustancia()` mandaba a `Otra sustancia` valores como `N`, `-`, `nan`
o `s/d`, que no nombran ninguna sustancia y deben quedar fuera del denominador.
Se comparan exactos y no como subcadena, porque `n` y `no` aparecen dentro de
casi cualquier nombre de sustancia. Se suma `minguna`, la errata habitual de
`ninguna` en los registros del pilotaje.

Probado contra los 94 registros que hoy tienen en la base una sustancia
principal fuera de la lista de su país: Tusi 28, Tabaco 29, Metanfetamina en El
Salvador 7, Crack en Perú 4, y las variantes `Otra` y `Otras`. Todos caen donde
corresponde. Setenta pruebas en total.

### `detectar_pais()` lee el país de los datos, no del nombre del archivo
`word_caract.py` y los otros tres módulos que conocían el país lo sacaban de
`_extraer_pais(os.path.basename(wide_file))`, y el runner tenía que neutralizar
esa llamada al cargar el módulo. `caract_excel.py` y `seg_excel.py` no lo
intentaban siquiera.

La columna existe en los dos formatos: `pais` en la tabla de Supabase y
`pais_TOP1` en el Base Wide. `detectar_pais()` la busca ahí primero, y solo si
no aparece deduce el país por las columnas de días que traen datos. Esa segunda
vía tiene que mirar el contenido y no la presencia de la columna, porque el Wide
genera columnas para todas las sustancias del sistema estén llenas o no: el Base
Wide de El Salvador trae las doce columnas de heroína y las doce de pasta base,
todas vacías.

### `clasificar_sustancia()` reemplaza diez clasificadores copiados
`pipeline/validacion_top.py` incorpora la taxonomía madre: `CATEGORIAS_POR_PAIS`
con la lista cerrada de cada formulario, `SUSTANCIA_A_COLUMNA` con su columna de
días, y `clasificar_sustancia(texto, pais)` que aplica la regla de que lo
declarado fuera de la lista del país cae en `Otra sustancia`.

Antes el clasificador estaba copiado en diez módulos, con tres vocabularios
distintos: `wide_top.py` devolvía `Marihuana`, `caract_excel.py` esperaba
`Cannabis/Marihuana` y el panel usaba `Inhalables` donde otro usaba
`Inhalantes`. El mapeo `_CAT_A_COL` del panel fue escrito contra un vocabulario
y recibía datos clasificados con otro, así que cuatro de sus siete claves nunca
coincidían con nada.

Medido sobre las 548 declaraciones de Perú: llegaban al gráfico 482, el 88 %.
Ahora llegan las 548. Los 53 pacientes de marihuana entran en su categoría; los
9 de crack y 4 de tabaco entran en `Otra sustancia`, porque el formulario
peruano no mide sus días.

`_norm_str()` también se muda a `validacion_top.py`, por ser criterio de
normalización de texto.

### Borrados `pdf_caract.py` y `pdf_seg.py`
1.794 líneas que ningún flujo alcanzaba. El runner mapea la clave `pdf_caract` a
`word_caract.py` y `pdf_seg` a `word_seg.py`. Contenían dos de las diez copias
del clasificador, y una de ellas ya había recibido un arreglo sin efecto.

### Documentado que `index.html` es el formulario de Perú
El archivo no sigue la convención `index_<pais>.html` de los otros seis y eso ya
indujo a error más de una vez, incluida una conclusión equivocada de que Perú no
tenía formulario de ingreso. No se renombra, por las URLs que los centros
peruanos tienen guardadas por fuera. Queda documentado en tres lugares: un aviso
en la cabecera del propio archivo, la tabla de archivo a país que ahora abre el
README, y la entrada correspondiente en `DECISIONES.md`.

Sin cambios de código.

### Retirados dos rellenos con cero que no rellenaban nada
`pptx_caract.py` aplicaba `.fillna(0)` antes de contar consumidores y
`word_seg.py` construía una serie de ceros cuando faltaba la columna del TOP 2.
Ninguno de los dos alteraba un resultado: `NaN > 0` ya es `False`, y la serie de
ceros quedaba anulada por el `if c2 else 0` de la línea siguiente. Se retiran
porque hacen pensar que existe un error donde no lo hay, y porque el próximo que
lea ese código va a intentar arreglarlo.

Verificado sobre los 571 pacientes: los seis conteos de consumidores son
idénticos antes y después.

`pptx_caract.py` pasa además el N válido de cada sustancia junto al porcentaje,
para poder mostrarlo en el gráfico cuando se decida el denominador.

### `es_flag_activo()` centraliza la lectura de las casillas "no aplica"
`pipeline/validacion_top.py` incorpora `es_flag_activo()`, y `caract_excel.py` y
`seg_excel.py` lo importan en lugar de aplicar cada uno su propio
`isin(['true','1','t'])`.

El criterio anterior reconocía el flag solo en el formato del TOP de ingreso.
Las casillas `trabajo_na` y `educacion_na` llegan al Base Wide como `True`/`False`
en el TOP 1 y como `1.0`/`0.0` en el TOP 2, de modo que en el reporte de
seguimiento el filtro no capturaba nada: cuatro registros marcados como "no
aplica" quedaban fuera de la exclusión.

Ningún promedio cambia con este commit. Los cuatro registros tienen el total en
nulo, así que ya quedaban fuera del cálculo por su cuenta. Lo que cambia es que
la nota al pie de la tabla de días de trabajo y estudio pasa a ser cierta en los
dos reportes, y que la exclusión sigue funcionando si esos nulos alguna vez se
completan.

Verificado contra la base de 1.402 registros: 14 y 74 marcas en el TOP 1, 1 y 3
en el TOP 2, promedios idénticos antes y después.

### Eliminado el formulario de corrección embebido en `app.py`
`_CORRECCION_HTML_TEMPLATE` eran 1.158 líneas que ningún flujo alcanzaba. Los
arreglos aplicados sobre ese template durante la jornada del 1 de septiembre no
tenían efecto en producción; los formularios reales viven en archivos aparte.

### Homologación del campo sexo a H/M/O
`normalizar_sexo()` y `normalizar_sexo_valor()` en `pipeline/validacion_top.py`,
usadas por los ocho módulos que antes implementaban su propio criterio. Seis
leían `H` como hombre y dos leían `M` como masculino.

### Paginación de las lecturas de Supabase
`_cargar_supabase()` y `_leer_todos_registros_full()` truncaban en mil registros
por el límite por defecto de PostgREST. El respaldo pasó de 1.000 a 1.402.

### Preservación del cero en los quince formularios
`parseInt(el.textContent) || null` devolvía `null` cuando el valor era `0`,
porque `0` es *falsy* en JavaScript. Reemplazado por una comprobación explícita
con `isNaN`. El error estuvo activo cinco meses.
