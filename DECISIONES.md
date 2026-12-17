# Decisiones del proyecto QALAT

Registro de las decisiones que cierran una discusión. Cada entrada tiene la
regla, el fundamento y la fecha. Si una decisión aparece acá, no se rediscute:
se cambia con una entrada nueva que diga por qué.

---

### Los siete formularios TOP validan igual al guardar
**Regla.** Una regla de validación del formulario TOP rige en los siete
formularios a la vez o en ninguno. Hoy los siete bloquean el envío si el código
no coincide con la fecha de nacimiento, exigen el formato de 4 letras y 8
números, no aceptan fechas de entrevista futuras ni anteriores a 2020 y limitan
la edad a 5 a 100 años.

**Fundamento.** El 1 de julio de 2026 la validación del código quedó como
bloqueo en México y como simple aviso en Perú, Ecuador y El Salvador. Ese desfase
explica 76 de los 78 códigos que no coinciden con la fecha de nacimiento entre
junio y octubre: México, que bloqueaba, no tuvo ninguno desde entonces. El mismo
bloqueo impide códigos con fechas que no existen, porque la fecha de nacimiento
sale de un selector de fecha.

**Prueba.** `tests/test_formularios.py`.

*2026-10-27*

### El promedio de consumo por día no acepta negativos, y no tiene máximo
**Regla.** Los siete formularios no dejan guardar un promedio por día menor que
cero. No hay tope superior. Los valores que ya están en la base quedan como
están.

**Fundamento.** Al 27 de octubre había 37 promedios negativos, imposibles en
cualquier unidad, y seguían entrando por la Plataforma. El máximo no se fija
porque la unidad cambia por sustancia y país (tragos, gramos, pitos, piedras,
comprimidos, "medida"), y un tope común cortaría valores posibles en alguna. Los
73 valores imposibles que ya existen (37 negativos y 36 muy altos, como 1260
tragos) no se tocan: el promedio no entra en ningún indicador ni reporte, solo
en la base Wide que descargan los países. Decidido por Rodrigo el 2026-10-27.

*2026-10-27*

### Qué es un error grave de registro
**Regla.** Un TOP tiene un error grave de registro cuando le pasa alguna de estas
tres cosas:

1. La fecha que va dentro del código (DDMMAAAA) no coincide con la fecha de
   nacimiento. Uno de los dos está mal escrito.
2. Es un TOP de seguimiento, en tratamiento o egreso que no se une a su ingreso
   porque se cargó con otro código. Se detecta por centro, sexo y fecha de
   nacimiento o partes del código, así que es una estimación y cada caso se
   revisa antes de corregirlo.
3. La fecha de entrevista es imposible: posterior al día de carga, anterior a
   2020 o anterior al nacimiento.

No son error grave las semanas en blanco (el atajo del cero, ver "En sustancias,
una semana en blanco vale cero") ni que el primer TOP de una persona sea "en
tratamiento". Lo segundo es una pregunta para el centro y se muestra aparte.

El universo son los TOP cargados por los formularios de la Plataforma, una vez
cada uno (vale la última carga). Los TOP migrados desde JotForm quedan fuera:
sus errores son de JotForm y se tratan aparte.

**Fundamento.** Son los errores que hacen perder un dato que no se recupera
después: si el código cambia entre una medición y otra, el seguimiento no se une
al ingreso; si la fecha es imposible, el TOP cae en otro período. Al 26 de octubre
de 2026 había 89 TOP con error grave de 1.724 (5,2 %). Casi todos son del tipo
1, y aparecen solo en Ecuador, El Salvador y Perú. Los formularios de México no
dejan guardar si el código no coincide con la fecha de nacimiento, y México no
tiene errores graves desde agosto. Los de los otros tres países solo muestran un
aviso. La fecha imposible está en cero porque los siete formularios la bloquean.

La lámina anterior contaba "código distinto de la fecha" como si significara que
se perdió el seguimiento. No es lo mismo: de los 78 TOP con código y fecha
distintos, solo 5 perdieron el seguimiento, y 11 de los 16 seguimientos perdidos
tienen el código coherente con su fecha. Por eso el tipo 2 se mide aparte.

**Dónde vive.** `tools/errores_graves.sql`, por grupo y por mes de carga. La
prueba en `tests/` queda pendiente mientras el criterio viva en SQL y no en
`validacion_top.py`.

*2026-10-26*

### En sustancias, una semana en blanco vale cero
**Regla.** Al registrar los días de consumo de una sustancia, una semana que
queda en blanco cuenta como cero. Dos usos de lo mismo:

- **El atajo del cero:** basta escribir un 0 en cualquiera de las cuatro semanas
  para registrar que no hubo consumo. Las otras tres pueden quedar en blanco y
  el total es 0. Rodrigo lo diseñó así a propósito, para agilizar el tipeo: la
  mayoría de las sustancias de la lista son de no consumo.
- **Consumo en algunas semanas:** si se escribe consumo solo en las semanas en
  que lo hubo (por ejemplo, un 3 en la última semana) y las demás quedan en
  blanco, esas semanas cuentan como cero y el total es 3.

El formulario no bloquea el envío por semanas en blanco. Es lo que ya hacían
`calcSustancia()` y el cálculo de totales; esta entrada lo deja escrito.

**Fundamento.** Medido sobre los bloques de sustancias cargados entre el 3 de
septiembre y el 25 de octubre de 2026: cuando hubo consumo, el 94 % completó las
cuatro semanas (797 bloques). De los 53 que no lo hicieron, 42 escribieron una
sola semana y dejaron las otras tres en blanco, y ninguno mezcló un cero escrito
con semanas en blanco. Es el mismo razonamiento que enseña el atajo: se anota lo
que hubo y lo demás queda vacío porque fue nada.

**Lo que se descartó.** Exigir las cuatro semanas cuando hay consumo en alguna,
bloqueando el envío si falta una. Se propuso el 25 de octubre y no se adoptó:
contradice el atajo, porque enseña que "un cero y el resto en blanco" vale pero
"un tres y el resto en blanco" es un error, y agrega fricción para corregir 53
bloques en dos meses.

**Consecuencia asumida.** Si alguien de verdad no preguntó por una semana, queda
registrada como cero y el consumo puede quedar algo subestimado. Es el mismo
riesgo que existía, y afecta a menos del 1 % de los bloques.

**Alcance.** Solo sustancias. Violencia intrafamiliar y días de trabajo y
educación suman igual en el formulario, pero la regla para sus semanas en blanco
no está decidida; ver `PENDIENTES.md`.

*2026-10-25*

### Si un TOP se cargó dos veces, vale la última carga
**Regla.** Cuando hay más de un registro con el mismo centro, paciente, etapa y
fecha de entrevista, se usa el que se cargó más recientemente: el de
`created_at` mayor y, como desempate, el de `id` mayor. Rige para el panel y
para los informes, a través de `quedarse_con_ultima_version()`.

**Fundamento.** Al 25 de octubre de 2026 había 45 grupos así, con 94 registros.
Casi ninguno era un doble clic: en 41 las copias tenían contenido distinto y la
mayoría se cargó semanas después. Eran TOP vueltos a cargar para corregirlos,
porque los formularios de corrección están en pausa, o TOP que ya habían entrado
por la migración del piloto y el centro volvió a cargar. Hasta esa fecha el
sistema se quedaba con la primera copia, de modo que la corrección del centro se
descartaba y los informes mostraban la versión vieja. Afectaba a 41 TOP, 37 de
ellos de ingreso, en los cuatro países.

**Consecuencia asumida.** Si la segunda carga es la equivocada, se usa esa.
Revisados los 45 grupos el mismo día, la última carga era igual o mejor en 36 y
dudosa en 9 (perdió datos, cambió valores sin explicación o trae un error). Esos
9 se corrigen a mano después de preguntar al centro; el detalle está en
`PENDIENTES.md`. La alternativa de quedarse con la copia "más completa" falla
peor: las copias del piloto parecen completas porque traen ceros que no son
datos reales.

**Lo que no cambia.** El contador "Total de registros" del panel sigue contando
todas las filas, duplicados incluidos. Eliminar las copias sobrantes de la base
es una decisión aparte, pendiente de revisar con Rodrigo.

*2026-10-25*

### Claude lee Supabase por su cuenta, pero no modifica sin permiso
**Regla.** Con el conector de Supabase activo, Claude puede ejecutar consultas
de lectura sin preguntar. Cualquier modificación de datos o de estructura
(`INSERT`, `UPDATE`, `DELETE`, migraciones, funciones) requiere el permiso
explícito de Rodrigo antes de ejecutarse, aunque el conector lo permita.

Reemplaza a la regla anterior, "Claude no alcanza Supabase", que dejó de ser
cierta cuando se activó el conector.

**Fundamento.** El 18 de octubre se aplicaron en producción una migración y
cinco credenciales desde el chat de correos, sin que estuviera decidido quién
podía hacerlo. Leer no tiene riesgo y ahorra el ida y vuelta de copiar
consultas. Escribir sí: la base es de cuatro países y no tiene espejo.

**Lo que no cambia.** Todo cambio sigue con respaldo previo, conteo con la
misma condición del `WHERE` y `RETURNING`. Lo que cambia es quién aprieta el
botón, no cómo se aprieta.

*2026-10-19*

### El usuario del login de centro es el código, y no distingue mayúsculas
**Regla.** Los centros entran con su **código** (`SJA`, `EESS34AS`), no con un
correo. La comparación no distingue mayúsculas ni espacios de borde: `sja`,
`SJA` y `  Sja  ` son el mismo centro. **La clave sí distingue mayúsculas** y
eso no se toca.

**Fundamento.** Entre agosto y octubre de 2026 llegaron intentos fallidos con el
código bien escrito pero en minúscula (`csp`, `Csp`, `sja`). Un código de centro
es un identificador, no un secreto: que su capitalización decida si alguien entra
no protege nada y deja gente afuera. La clave es otra cosa: normalizarla
reduciría el espacio de contraseñas y debilitaría el login, así que bcrypt sigue
comparando exacto.

**Lo que esta decisión no autoriza.** No se normaliza la clave, ni se recorta la
entrada más allá de espacios de borde. Si en el futuro se decide limpiar el texto
pegado desde WhatsApp, que es el problema más frecuente, eso es una decisión
aparte y con su propia entrada: implica recortar lo que la persona escribió, y
conviene que quede explícito hasta dónde.

**Dónde vive.** `sql/validar_login_centro.sql`, aplicada por la migración
`login_centro_insensible_a_mayusculas`. Su prueba, en
`tests/test_login_centro.py`.

*2026-10-18*

### El login tolera el texto pegado
**Regla.** Si lo escrito en el usuario no es un código, el login busca entre sus
palabras el código de un centro con clave activa: `SJA🇸🇻  El Sa` entra como SJA
y `Usuario: CJR` como CJR. Si la clave falla tal cual, se prueba una vez más sin
los espacios del borde (espacio, salto de línea y los invisibles que agregan
WhatsApp y el correo). Las letras de la clave no se tocan, ni los espacios del
medio. En la bitácora del intento fallido se sigue guardando lo que la persona
escribió, sin limpiar.

**Es la decisión aparte que pedía la entrada anterior**, y fija hasta dónde se
recorta: el usuario se reduce a una palabra que sea un código existente, y la
clave solo pierde los espacios del borde.

**Fundamento.** El 16 de septiembre SJA perdió 14 intentos pegando una línea de
WhatsApp con la bandera incluida, y desde el 27 de octubre cada gobierno reparte
claves, casi siempre por WhatsApp. No baja la seguridad: el código de centro no
es un secreto y la clave se sigue exigiendo completa. Probado con 20 casos en un
Postgres local. Decidido por Rodrigo el 2026-10-27.

**Dónde vive.** `sql/validar_login_centro.sql`, migración
`login_centro_texto_pegado`. Sus pruebas, en `tests/test_login_centro.py`.

*2026-10-27*

### Las funciones de la base se versionan en el repositorio
**Regla.** Toda función de Supabase tiene su archivo en `sql/`, y se actualiza en
el mismo commit que la migración que la cambia.

**Fundamento.** Hasta octubre de 2026 la única copia de las funciones era la de
producción. Un cambio aplicado desde cualquier sesión no dejaba rastro, no se
podía comparar con lo anterior y no había forma de revisarlo después. La primera
vez que eso importó fue con `validar_login_centro()`, cambiada desde un chat que
no tenía el repositorio a mano.

**Consecuencia asumida.** El archivo puede desincronizarse de la base si alguien
aplica una migración y no lo actualiza. La prueba detecta que el archivo cambió
de forma, no que la base haya cambiado. Verificar la base contra el archivo
requiere el conector de Supabase y se hace a mano.

*2026-10-18*

---

### El formulario de Perú se llama `index.html` y no se renombra
**Regla.** `index.html` es el formulario de ingreso de Perú. No se renombra a
`index_peru.html` ni se convierte en portal, aunque rompa la convención de los
otros países.

**Fundamento.** Perú fue el primer país y su formulario quedó como página raíz
del sitio. Los centros peruanos tienen esa URL guardada por fuera del sistema,
en correos y favoritos, y no hay forma de avisarles a todos. Renombrar el
archivo los deja sin acceso sin que nadie se entere hasta que dejan de llegar
registros. El costo de la inconsistencia es confusión de quien lee el repo; el
costo de arreglarla es perder centros en producción.

**Consecuencia asumida.** Quien busque `index_peru.html` no lo va a encontrar y
va a concluir que Perú no tiene formulario. Por eso el archivo lleva un aviso en
su cabecera y el README abre con la tabla de archivo a país.

*2026-09-02*

---

### El denominador excluye los sin dato solo si la pregunta no correspondía
**Regla.** Ningún porcentaje ni promedio cuenta en su denominador a un paciente
que no tenía el dato, **salvo en consumo de sustancias**. En trabajo, educación
y transgresión el vacío sale del denominador. En consumo de sustancias el vacío
se completa con cero y entra. Todo gráfico muestra el N sobre el que se calculó.

**Fundamento.** La ausencia significa cosas distintas según la pregunta. En
trabajo y educación existe la casilla "no aplica": un jubilado no tiene días que
reportar y contarlo como cero diría que estuvo disponible y no asistió. En
transgresión la pregunta es Sí/No, así que un vacío es una respuesta que no se
dio. En consumo, en cambio, el instrumento no admite "no aplica", y los vacíos
que hay vienen del bug del formulario que borró los ceros durante cinco meses.
Sacarlos del denominador excluiría a quienes sí respondieron, y respondieron
cero: la prevalencia de marihuana en Perú pasaría de 10,5 % a 23,2 % sin que
nadie hubiera empezado a consumir.

**Consecuencia asumida.** Mientras los 1.115 valores sigan sin completarse, el
denominador de sustancias incluye registros cuyo cero es inferido. Al ejecutar
ese completado la distinción desaparece, porque ya no habrá vacíos.

*2026-09-02*

### La sustancia declarada que no está en la lista del país va a Otra sustancia
**Regla.** Cada país tiene su lista cerrada de sustancia principal en el
formulario, y esa lista es la taxonomía. Lo que se declare fuera de ella cae en
`Otra sustancia`, que tiene columna de días propia. Heroína en Ecuador es
Heroína; heroína en México es Otra sustancia.

**Fundamento.** La lista del formulario coincide con las columnas de días que
ese país mide. Una categoría sin columna no puede tener barra: quedaría vacía o
con un cero falso. Y no es una decisión de análisis, es leer lo que el
instrumento ya hizo: un mexicano no puede elegir heroína, no está en su lista,
así que la escribió en el campo de otra sustancia.

**Dónde vive.** `clasificar_sustancia()` en `pipeline/validacion_top.py`, con
`CATEGORIAS_POR_PAIS` como taxonomía madre. Antes estaba copiada en diez módulos
con tres vocabularios distintos, y eso dejaba fuera al 12 % de los pacientes.

*2026-09-02*

### Los gráficos muestran todas las categorías del país, siempre
**Regla.** Tanto los de prevalencia como los de promedio de días dibujan las seis
categorías del país, siete en Ecuador, aunque alguna venga en cero. Los de
promedio llevan el n de cada barra debajo.

**Fundamento.** Elegir las más frecuentes hacía que los dos gráficos mostraran
sustancias distintas, y ya produjo el caso de Sedantes apareciendo en el de días
y no en el de prevalencia. Con la lista fija son comparables entre centros, entre
países y en el tiempo. El n debajo evita que una barra de siete pacientes se lea
con el mismo peso que una de trescientos.

*2026-09-02*

---

### La línea base es el TOP con etapa de ingreso, y solo ese
**Regla.** El TOP 1 de un paciente es el que tiene etapa `ingreso`. Los
pacientes sin ningún TOP de ingreso quedan fuera de la caracterización y del
análisis de cambio. No se los recupera tomando su TOP más antiguo.

> **Reemplazado el 2026-11-17.** El párrafo "Qué significa `ingreso`" que sigue
> ya no rige. Ver "Ingreso es el primer TOP de este tratamiento, y la regla de
> 30 días decide la línea base". El resto de esta entrada sigue vigente.

**Qué significa `ingreso`.** El ingreso real al centro, no la primera vez que se
le aplica el instrumento. Una persona que lleva seis meses atendiéndose y recién
ahora recibe su primer TOP no está ingresando: esa etapa es `en tratamiento` y
está bien puesta. Un derivado desde otro centro o desde una desintoxicación sí
está ingresando, porque ingresa a ese centro.

**Fundamento.** La caracterización responde cómo llegan los pacientes al centro.
Un TOP aplicado a mitad del tratamiento no describe cómo llegó esa persona, así
que usarlo como línea base fabricaría un dato que nadie midió. Es preferible un
N más chico y honesto que uno completo y falso.

**Consecuencia asumida.** Al 2026-09-02 quedan fuera 182 pacientes, el 13,7 %.
El reparto es desigual: México pierde el 34,5 %, Perú el 15,5 %, El Salvador el
11,8 % y Ecuador el 9,8 %. Tres centros quedan sin ningún paciente en su informe
y EESS28CI queda con dos de dieciocho.

Para el análisis de cambio el costo es mucho menor: de esos 182, solo 11 tienen
una segunda medición, así que los otros 171 nunca iban a servir para comparar
TOP 1 contra TOP 2.

**Por qué el costo es aceptable.** Buena parte de esos casos no son un error de
captura. Cuando un centro adopta el TOP, su cohorte ya está en curso, y esos
pacientes son legítimamente `en tratamiento`. México empezó a registrar en mayo
de 2026 con gente que ya atendía. Nunca tuvieron línea base y no la van a tener.

**Lo que sí es accionable.** Pedir a los centros que confirmen cuáles de esos 182
sí ingresaron recién y quedaron mal etiquetados, y reforzar que todo paciente que
ingresa al centro por primera vez lleva etapa `ingreso`, incluso si viene
derivado.

*2026-09-02*

### Los TOP sin ingreso se listan aparte
**Regla.** La Base Wide, que los países descargan como "Base de datos procesada",
lleva una séptima hoja, "TOP sin ingreso". Lista cada TOP que queda fuera por no
tener un TOP de ingreso antes, del mismo paciente en el mismo centro: centro,
código, fecha, etapa registrada y número de registro. No cambia la regla de la
línea base ni ninguna cifra de las otras hojas, del panel o de los reportes. La
lista la arma `_filas_sin_ingreso()` en `pipeline/wide_top.py`; las pruebas
están en `tests/test_reportes.py`.

**Fundamento.** Los países no tenían dónde ver esos registros: la Base Wide arma
una fila por episodio y los dejaba fuera sin rastro. El 30 de octubre, CIJ buscó
en su descarga el TOP de egreso que se le pidió revisar (registro 2442) y no lo
encontró. Según una consulta aproximada, ese día eran unos 290 de 2.173 TOP en
todos los países. Verlos es lo que permite al país corregir una etapa mal
registrada.

**Lo que no autoriza.** Esos TOP no se suman a la caracterización ni al análisis
de cambio. Decidido por Rodrigo el 2026-10-30.

*2026-10-30*

### La unidad de análisis es el episodio, no la persona
**Regla.** Se cuentan episodios de tratamiento: un paciente que ingresa dos veces
al mismo centro, o a dos centros distintos, cuenta dos veces. Cada TOP con etapa
`ingreso` abre un episodio.

**Fundamento.** Los informes son para que el centro vea su propia operación. Un
paciente que egresó y volvió es una atención nueva desde el punto de vista del
centro, y contarlo una sola vez esconde trabajo hecho. Es el criterio del NDTMS
británico, de donde viene el instrumento, y el que se usa en Chile.

**Cuánto cambia hoy.** Poco: 47 pacientes tienen más de un TOP de ingreso en el
mismo centro y solo 4 códigos aparecen en más de un centro. Personas únicas da
1.326 y episodios por centro 1.330. La diferencia crece con el tiempo, y por eso
se define ahora y no cuando haya que recalcular informes ya entregados.

**Lo que se conserva.** El código de paciente sigue en la base, así que contar
personas únicas cuando haga falta es una consulta, no un recálculo.

*2026-09-02*

---

## Instrumento

### TOP versión 2: etapas con nombre nuevo y fecha de ingreso
**Regla.** Desde el 18 de noviembre de 2026 los siete formularios reflejan la
versión 2 del TOP en papel, enviada a los países el 16 de noviembre.

- **Nombres de las etapas.** Cambia solo el texto que se ve; el valor que se
  guarda es el mismo de antes:

  | Valor guardado | Texto en el formulario |
  |---|---|
  | `ingreso` | Ingreso (inicio del tratamiento) |
  | `en_tratamiento` | Revisión durante el tratamiento |
  | `egreso` | Egreso (alta o término) |
  | `seguimiento` | Después del egreso (post-tratamiento, seguimiento) |

- **La fecha de ingreso se pide solo en el TOP de ingreso.** Es obligatoria en
  esa etapa y no puede ser posterior a la fecha de entrevista. En las demás
  etapas no se muestra y se guarda vacía. Va a la columna `fecha_ingreso` (date)
  de `top_registros`.
- **En el TOP de ingreso, el período que se pregunta son las 4 semanas previas a
  la fecha de ingreso**, no a la fecha de la entrevista.
- **Ingreso es el primer TOP de este tratamiento**, también cuando la persona
  vuelve después de varios meses (reingreso) o llega derivada de otro lugar. Lo
  ideal es aplicarlo dentro de los primeros 14 días.
- **El límite de 30 días entre el ingreso y la entrevista se aplica solo en la
  plataforma y en el análisis, no en el formulario.**

**Fundamento.** El formulario en línea tiene que decir lo mismo que el TOP en
papel que tienen los países. Los nombres nuevos dicen en qué momento del
tratamiento se aplica cada TOP. Al 2026-09-02 había 182 pacientes sin TOP de
ingreso, 111 marcados "en tratamiento" y 43 "seguimiento" (ver "La línea base es
el TOP con etapa de ingreso"). Se mantienen los valores guardados para no tocar
la base, los reportes ni el histórico.

La fecha de ingreso ancla el período de referencia del TOP de ingreso: si la
entrevista se hace días después del ingreso, preguntar por las 4 semanas previas
a la entrevista mezclaría días ya en tratamiento con el consumo de llegada, que
es lo que la línea base quiere describir. Se pide solo en ingreso porque es la
única etapa cuyo período se ancla a esa fecha.

El límite de 30 días no va en el formulario porque bloquear el envío haría
perder el registro: el centro no tiene otra forma de cargarlo. Es mejor guardar
el dato completo y decidir en el análisis si entra a la línea base.

**Consecuencia asumida.** Los TOP cargados antes del 18 de noviembre no tienen
fecha de ingreso. La regla de 30 días solo se puede aplicar a los nuevos.

*2026-11-17*

### Ingreso es el primer TOP de este tratamiento, y la regla de 30 días decide la línea base
**Regla.** El centro marca como `ingreso` el primer TOP de este tratamiento,
también cuando la persona vuelve después de varios meses o llega derivada de
otro lugar, y anota la fecha de ingreso. El análisis decide con la regla de 30
días si ese TOP sirve como línea base. Reemplaza el párrafo "Qué significa
`ingreso`" de "La línea base es el TOP con etapa de ingreso" (2026-09-02).

**Lo que no cambia.** La línea base es el TOP de ingreso, y solo ese. La fecha de
ingreso es la del inicio de este tratamiento en el centro (en un reingreso, la
fecha en que la persona volvió), no la fecha en que se aplica el TOP.

**Por qué cambia.** Antes el formulario no pedía la fecha de ingreso, y el
centro tenía que juzgar por su cuenta si el primer TOP llegaba a tiempo para
servir como línea base: si la persona ya llevaba tiempo atendiéndose, debía
marcar `en tratamiento`. Ahora el formulario pide la fecha de ingreso, así que el
dato que permite ese juicio queda registrado. El centro ya no tiene que decidir:
marca Ingreso en el primer TOP de este tratamiento, y el análisis compara la
fecha de ingreso con la de la entrevista y aplica la regla de 30 días.

**Consecuencia asumida.** Una persona que lleva meses atendiéndose y recibe su
primer TOP queda marcada como `ingreso`, con su fecha de ingreso real. Si entre
el ingreso y la entrevista pasan más de 30 días, ese TOP no servirá como línea
base, pero queda registrado y se ve por qué quedó fuera. Mientras la regla de 30
días no esté en el análisis (PENDIENTES.md, "TOP versión 2"), esos TOP entran a
la línea base como cualquier otro ingreso.

*2026-11-17*

**Cómo se aplica (2026-12-10).** Más de 30 días entre la fecha de ingreso y la
entrevista: fuera. Exactamente 30: dentro. Sin fecha de ingreso: dentro, como
antes, porque la regla no se puede aplicar. Fecha de ingreso ilegible o
posterior a la entrevista: fuera, con el motivo "Fecha de ingreso inválida". El
TOP excluido sigue abriendo su episodio, así que el TOP siguiente no pasa a ser
línea base y el episodio entero sale de la caracterización y del análisis de
cambio. Se lista en la hoja "Ingresos fuera de línea base" de la Base Wide, que
es distinta de "TOP sin ingreso": allá no hay ingreso, acá hay un ingreso
tardío. El panel lo avisa bajo "Perfil de pacientes al ingreso". La regla vive en
`pipeline/validacion_top.py` (`motivo_fuera_linea_base()`, usada por
`lineas_base()` y `procesar_wide()`); las pruebas están en `tests/test_top_v2.py`.
Decidido por Rodrigo el 2026-12-10. Al aplicarla había 10 ingresos con más de
30 días y 1 con fecha inválida; ninguno tenía un TOP posterior.

**Las tarjetas de actividad cuentan todos los ingresos (2026-12-10).** Las
tarjetas "Pacientes ingresados" (panel del país y del centro) e "Ingresos del
mes" (panel del centro) miden actividad de carga, no línea base: cuentan todos
los TOP de ingreso registrados, uno por episodio, incluidos los tardíos y los de
fecha de ingreso inválida. Los gráficos del perfil al ingreso, la Base Wide y
los reportes siguen solo con línea base. Por eso la tarjeta puede mostrar más
pacientes que los gráficos, y el aviso desplegable del panel lo explica. En el
código: `lineas_base(df, regla_30_dias=False)` en `metricas.py` y
`kpis_centro.py`. Fundamento: un centro que cargó un ingreso tiene que verlo
contado en su actividad, aunque ese TOP no sirva para describir cómo llegó la
persona. Decidido por Rodrigo el 2026-12-10; pruebas en `tests/test_top_v2.py`.

### El campo sexo usa H/M/O en los cuatro países
**Regla.** `H` es hombre, `M` es mujer, `O` es otro. Los quince formularios
escriben esa convención y la base está homologada.

**Fundamento.** Convivían dos convenciones opuestas: Perú escribía M para
masculino y F para femenino, y los otros tres H para hombre y M para mujer. Como
la letra `M` significaba cosas distintas según el país, ningún cálculo podía
resolverlo sin saber el origen del registro. Se eligió H/M/O porque ya era la
convención de tres de los cuatro países y de unos 900 de los 1.400 registros.

*2026-08-28*

### La sustancia principal se toma siempre del TOP 1
**Regla.** En cualquier análisis de evolución, la sustancia principal es la
declarada en el TOP de ingreso, aunque el paciente declare otra en el
seguimiento.

**Fundamento.** El ingreso es la línea base contra la que se mide el cambio. Si
la sustancia principal cambiara entre mediciones, el paciente saltaría de una
categoría a otra y el análisis dejaría de comparar a la misma persona consigo
misma. Que un paciente cambie de sustancia principal es un dato en sí mismo,
pero no para esta tabla.

*2026-09-01*

### No se distingue abstinencia de nunca consumió al ingreso
**Regla.** Un cero en la sección de consumo significa que la persona no consumió
esa sustancia en las últimas cuatro semanas. El sistema no intenta separar a
quien nunca la consumió de quien está en abstinencia.

**Fundamento.** El TOP mide consumo en las últimas cuatro semanas, no historia
de consumo, así que el instrumento no captura el dato que permitiría separarlos.
El sistema inglés lo resuelve con un registro de admisión aparte donde el
paciente declara hasta tres sustancias problema, y la versión regional no lo
tiene. Agregar esa pregunta sería modificar el instrumento.

*2026-09-01*

---

### El selector de centros guarda solo el código
**Regla.** En el formulario TOP, la lista de centros muestra "CÓDIGO · Nombre"
y deja buscar escribiendo parte del código o del nombre. A la base llega
**solo el código**, en el mismo campo `centro` de siempre. El nombre nunca se
envía ni se guarda. Solo se puede elegir un centro de la lista: lo escrito a
mano que no coincide exactamente con un código o con "CÓDIGO · Nombre" deja el
centro vacío y bloquea el envío. Cada código tiene a lo sumo un nombre, de
hasta 40 caracteres, el que mandó el país.

**Cómo está hecho.** La lista sigue siendo el `<select id="centro">` del HTML,
con una opción por centro: `<option value="CÓDIGO">CÓDIGO · Nombre</option>`.
El código va en `value` y el nombre solo en el texto. Un bloque de JavaScript
igual en todos los formularios esconde ese select y pone encima el buscador;
lo que se envía sigue siendo el `value` del select. Para llevarlo a otro país
basta escribir así sus opciones y copiar el bloque y su CSS. Sin librerías
externas. Si el JavaScript del buscador no carga, queda el select de siempre.

**Fundamento.** Con solo códigos es fácil cargar un TOP en el centro
equivocado, y un seguimiento mal atribuido no se une a su ingreso. El nombre
ayuda a elegir bien, pero no sirve como dato: los centros cambian de nombre, se
escriben de varias formas y la base, los reportes, el login y la detección de
país ya funcionan por código. Guardar el nombre crearía una segunda
identificación que se desalinea. La app (detección de país, claves de centros y
corrección) lee la lista del formulario y toma el `value`, así que sigue viendo
solo códigos.

**Desde.** Ecuador, México CIJ, México IMSS-Bienestar y El Salvador, el
2026-12-08, con los nombres que mandó cada país. Bolivia desde el 2026-12-10,
con los nombres cortos que confirmó el 9-dic-2026. Perú desde el 2026-12-17,
con los de su planilla de responsables; los códigos sin nombre se ven solo con
el código. Los demás formularios siguen con solo el código hasta que lleguen
sus nombres.

**Dónde vive.** Los formularios de la lista `CON_NOMBRE`. Sus pruebas, en
`tests/test_selector_centros.py`.

*2026-12-08*

---

## Análisis

### Los informes de seguimiento dicen "Mejora" o "Empeora", no flechas
**Regla.** En el Excel de seguimiento, la columna "Cambio" dice "Mejora",
"Empeora" o "Sin cambio", y la nota de cada sección dice qué cuenta como mejora
en ella. En el Word, el texto dice "mejoró de … a …", "empeoró de … a …" o "sin
cambio". Ningún informe de seguimiento usa "↑" ni "↓" para el cambio. Pruebas en
`tests/test_seguimiento_textos.py`.

**Fundamento.** La flecha marcaba la mejora, no la dirección del valor: en
consumo y transgresión "↑" quería decir que el número bajó, y la nota lo
aclaraba con "↑ Reducción del consumo". Una flecha hacia arriba se lee como
"subió". La palabra dice lo que importa sin tener que leer la nota.

*2026-12-12*

### Los informes de seguimiento explican la cobertura y avisan cuando hay pocos pacientes
**Regla.** El Excel, el Word y el PowerPoint de seguimiento dicen la cobertura
con sus dos números ("Seguimiento: 26,9% (7 de 26 pacientes con 90 días o más
desde su primer TOP).") y, si la comparación usa más pacientes que esos, por
qué ("La comparación usa los 8 con TOP 2; 1 tiene TOP 2 antes de los 90
días."). Cuando la comparación tiene menos de 30 pacientes con TOP 2, agregan
bajo el encabezado: "Con pocos pacientes, las diferencias pequeñas pueden
deberse al azar." Los textos salen de `textos_cobertura` y
`aviso_pocos_pacientes`, en `pipeline/panel/seguimiento_core.py`, y el mínimo
es `N_MIN_COMPARACION`. Pruebas en `tests/test_seguimiento_textos.py`.

**Fundamento.** El Excel decía "8 pacientes con ambas evaluaciones" y "26,9%
de 26 elegibles", que son 7, y no se entendía la diferencia. El Word decía "De
los 26 pacientes […], 8 (26,9%)", que no cuadra. Las tablas comparan a todos
los que tienen TOP 2; la cobertura cuenta solo a quienes ya pasaron el plazo
para tenerlo. Con menos de 30 pacientes, un cambio de pocos puntos puede ser
azar, y los informes no muestran pruebas de significación. El 30 lo fijó
Rodrigo el 2026-12-11: DECISIONES.md no tenía un mínimo.

*2026-12-11*

### El período de los reportes parte en el primer TOP
**Regla.** En "Filtros para reportes analíticos", el período por defecto va
desde el mes del primer TOP del país, o del centro elegido, hasta el mes
actual. La lista de años empieza en el año de ese primer TOP. El primer TOP es
la fecha de entrevista más antigua, la misma columna con la que se filtra el
período (`primer_mes_top()` en `pipeline/wide_top.py`). No hay fecha fija. Sin
datos, el período es el mes actual. Al cambiar de centro, el período vuelve a
su valor por defecto. Pruebas en `tests/test_periodo_reportes.py`.

**Fundamento.** El período partía siempre en enero de hace cuatro años (Ene
2022 en 2026), cuando ningún país tiene TOP antes de 2025: Perú desde enero de
2025, El Salvador desde febrero de 2025, Ecuador desde septiembre de 2025 y
las instituciones de México desde 2026. Una fecha fija quedaría mal para el
próximo país que se sume.

*2026-12-11*

### No se implementa el índice de cambio fiable
**Regla.** La clasificación del cambio compara días brutos entre las dos
mediciones. No se aplica el índice de Jacobson y Truax que usa el estándar del
TOP. Los rótulos dicen "disminuyó" y "aumentó", no "mejoró" ni "empeoró".

**Fundamento.** El índice requiere la confiabilidad de cada ítem, que sale del
estudio de validación, y la desviación estándar de la población propia, que con
el volumen actual sería inestable. Public Health England reunió un año de datos
antes de fijar sus umbrales. Queda abierto para cuando haya volumen; el paper de
validación del TOP para población chilena tendría los coeficientes.

**Consecuencia asumida.** Una diferencia de un día también cuenta como
disminución o aumento, de modo que esas dos categorías quedan sobredimensionadas
respecto de lo que informaría el estándar. Por eso los rótulos no hablan de
mejoría.

**Alcance (2026-12-12).** Esta regla es para la clasificación del cambio por
paciente (Abstinencia, Disminuyó, Sin cambio, Aumentó). No aplica a la columna
"Cambio" del Excel de seguimiento, que compara promedios o porcentajes del grupo
y dice "Mejora" o "Empeora" (ver "Los informes de seguimiento dicen 'Mejora' o
'Empeora', no flechas", 2026-12-12).

*2026-09-01*

### En sustancia principal entran todos con sus ceros; en cualquier sustancia solo los consumidores
**Regla.** Los dos gráficos de sustancia principal, el promedio de días y la
clasificación del cambio, incluyen a todos los pacientes que declararon esa
sustancia como principal, con sus ceros. Los gráficos que recorren todas las
sustancias promedian solo entre quienes las consumieron, y el porcentaje de
consumidores va al lado, en la misma vista.

**Fundamento.** Son dos preguntas distintas. En la sustancia principal, un cero
significa que la persona ingresó en abstinencia de su propia droga problema, y
ese es su dato real. En el gráfico de todas las sustancias, incluir a quienes no
la consumen convierte el número en una función de la composición de la
población: un centro que atiende más alcohólicos mostraría menos consumo de
cocaína aunque sus consumidores de cocaína consuman igual. Quien deja de
consumir no desaparece del reporte, aparece como una caída de la prevalencia.

*2026-09-01*

### Hay dos indicadores de seguimiento y no miden lo mismo
**Regla.** El sistema muestra dos indicadores distintos y ambos se conservan,
con nombres que no se pueden confundir.

| | Cobertura de seguimiento | Aplicación del TOP de seguimiento |
|---|---|---|
| Qué mide | Si los pacientes a los que ya les corresponde la segunda medición la tienen | Si el centro está aplicando el instrumento de seguimiento |
| Numerador | Pacientes elegibles con un segundo TOP de fecha distinta | Pacientes con al menos un TOP de seguimiento |
| Denominador | Pacientes cuyo primer TOP tiene 90 o más días | Todos los pacientes ingresados del centro |
| De dónde sale | `pipeline/panel/seguimiento_core.py::calcular_seguimiento()` | `pipeline/panel/config.py::continuidad_por_centro()` |
| Cómo se rotula | **"Con seguimiento (TOP2)"** | **"Aplicación del TOP de seguimiento"** (autorizado el 2026-09-10), nunca "% de seguimiento" a secas |
| Para qué se usa | Informes a los ministerios y comparación entre centros | Gestión: detectar centros que no aplican el instrumento |

**Sobre el rótulo de la cobertura.** "Con seguimiento" se conserva porque en
QALAT ya significa una cosa concreta y compartida: el paciente tiene al menos un
TOP con fecha distinta a la del ingreso. No es la etiqueta `etapa` del formulario
ni es el seguimiento clínico del caso, y los centros lo leen así. Se le agrega
`(TOP2)` entre paréntesis para que quien llega nuevo al sistema no tenga que
saberlo de antemano. Decidido por Rodrigo el 2026-09-10, sobre la propuesta de
llamarlo "% de cobertura de seguimiento", que se descartó por introducir un
término que nadie usa.

**El nombre "% de seguimiento" a secas queda prohibido para los dos.** Es el
nombre que tenían ambos, y por eso convivieron sin que nadie notara que daban
cifras distintas para lo que parecía la misma pregunta. Lo que los distingue es
el denominador, así que el rótulo de cada uno tiene que dejarlo ver: la tarjeta
de cobertura muestra "34 de 209 elegibles" con su nota al pie, y el operativo
tendrá que hacer lo equivalente sobre el total de ingresos.

**Fundamento.** La cobertura es la medida correcta para juzgar desempeño: un
centro que abrió hace dos meses no tiene a nadie a quien le corresponda todavía
la segunda medición, y medirlo sobre todos sus ingresos lo castiga por el
calendario. Pero el indicador bruto responde una pregunta que la cobertura no
puede responder, porque los pacientes recientes salen de su denominador: un
centro que nunca aplicó ningún TOP de seguimiento no entendió el instrumento o
no tiene el proceso montado, y eso es capacitación. Un centro que aplica algunos
y pierde pacientes en el camino tiene un problema de seguimiento de casos, y esa
es otra conversación con otra respuesta. Un solo indicador no distingue los dos
casos.

**Consecuencia asumida.** Los dos números conviven en el sistema y no coinciden,
y el bruto es siempre igual o menor. Por eso ninguna pantalla muestra uno sin su
rótulo completo, y toda visualización de cobertura lleva la nota fija de
`NOTA_SEGUIMIENTO`.

**Lo que esta decisión no autoriza.** Ninguna otra reimplementación del TOP2.
`semaforo_seguimiento.py`, `tiempo_top.py` y `config.py::continuidad_por_centro`
identifican hoy el TOP2 por la etiqueta `etapa`, que es exactamente lo que
`seguimiento_core` prohíbe. Los tres pasan a llamar al core: lo que distingue a
los dos indicadores es el denominador, no la definición de TOP2.

**Lo que este indicador no puede medir, y no se va a intentar.** El denominador
son todos los pacientes con 90 o más días desde su primer TOP, sigan o no en
tratamiento, así que quien abandonó a la tercera semana entra igual. Nadie le
aplica un TOP2 a alguien que no volvió, de modo que la cifra mezcla cumplimiento
del instrumento con retención, y en esa mezcla el centro carga con la segunda.

No se corrige desde QALAT. El instrumento tiene etapa `egreso`, pero casi no se
registra, y sobre todo el abandono no deja rastro: quien deja de venir nunca
recibe un TOP de egreso, por definición. Depurar el denominador con los datos del
TOP produciría una cifra igual de sesgada y con apariencia de precisión.

El cruce con altas y abandonos es trabajo del centro, con sus propios datos de
admisión y egreso, y sirve para interpretar su cifra, no para recalcularla. Lo
que sí le corresponde a QALAT es no prometer en el rótulo lo que no mide, y por
eso dice "Con seguimiento" y no "Cobertura". Decidido con Rodrigo el 2026-09-10.

*2026-09-10*

---

## Datos

### En sustancias, un vacío es un cero
**Regla.** Los registros de sustancias sin dato se completan con cero. Son unos
1.115 valores, los que no tienen ni las semanas registradas.

**Fundamento.** El manual del TOP no contempla "no aplica" en la sección de
consumo: toda persona tiene un nivel de consumo, aunque sea cero, y es
clínicamente esperable que un paciente derivado de una unidad de desintoxicación
llegue en abstinencia.

**Aclaración.** El criterio clínico ya se aplicó a quienes sí escribieron sus
semanas: los 6.186 valores recuperados en la fase 2 son totales reconstruidos
sumando las semanas de pacientes que registraron ceros y cuyo total se había
perdido por el bug del formulario. Esta decisión extiende el mismo criterio a
los que no tienen semanas.

**Estado.** Pendiente de ejecución. En la base siguen en nulo.

*2026-09-02*

### El residuo de trabajo y educación se asume como ausente
**Regla.** Los registros sin dato en días de trabajo y días de educación quedan
en nulo. No se piden a los centros ni se rellenan.

**Fundamento.** En esos dos campos el instrumento sí contempla que la pregunta
no corresponda a la situación de la persona, y para eso existe la casilla "No
aplica". Un jubilado o alguien que ya concluyó sus estudios tiene que quedar en
nulo. Rellenar con cero diría que estuvo disponible y no asistió.

**Lo que sí es accionable.** Los vacíos se concentran en cuatro centros:
EESS28CI con 85,7 %, CET042967 con 53,3 %, SCE con 52,4 % y CJR con 36,8 %. Y
SVG, EESS28CI y CSP no marcan nunca la casilla. Eso no es dato perdido, es
capacitación.

*2026-09-02*

### Los días de trabajo y educación de los TOP migrados vienen de JotForm, no de la copia
**Regla.** En los 402 TOP migrados desde JotForm, los días de trabajo y de
educación se toman de los Excel originales de JotForm, cada bloque por separado.
Un bloque con valores imposibles (una semana fuera de 0 a 7 o un total fuera de
0 a 28) queda en blanco entero y no entra al cálculo. Si las cuatro semanas
están vacías, el total también queda en blanco, porque JotForm escribía un 0
automático que no es un dato.

**Fundamento.** El 2 de septiembre se anularon ambos campos en unos 300
registros, porque tenían el mismo valor en trabajo y en educación y se supuso
que el formulario de JotForm escribía en las dos tablas a la vez. El supuesto era
falso. El 26 de octubre, con los Excel originales de JotForm, se comprobó que la
duplicación la causó la migración: buscaba la columna de educación por las
palabras "colegio" o "educación", que también están en el enunciado de las
columnas de trabajo, y copió trabajo en educación en los 402 registros. En
JotForm los dos campos son distintos. La anulación de septiembre borró los días
trabajados de todos los que trabajaban y dejó solo los ceros, y con eso el
porcentaje que trabajaba al ingreso bajaba de 77 a 69 % en El Salvador.

En El Salvador, 29 registros tienen días de trabajo imposibles en JotForm (8,
12 y hasta 100 por semana, probablemente horas) y uno de educación; esos quedan
en blanco, como pidió Rodrigo.

**Dónde vive.** `sql/correcciones/2026-10-26_migracion_trabajo_educacion_robo.sql`
y `INCIDENTES.md`, 2026-10-25.

*2026-10-26, reemplaza la regla del 2026-09-02*

---

## Seguridad

### La base de pacientes no se lee ni se modifica con la llave pública
**Regla.** El rol público de Supabase (`anon`), que es la llave escrita en los
formularios, solo puede agregar registros en `top_registros`. No puede leerlos,
modificarlos ni borrarlos. La app lee y escribe con la llave secreta, desde el
servidor. Los permisos están en `sql/permisos_top_registros.sql` (migración
`cerrar_lectura_publica_top`) y las pruebas en `tests/test_formularios.py`.

**Fundamento.** Hasta el 31 de octubre, cualquiera que copiara la llave pública de
un formulario podía descargar los 2.188 registros de pacientes de los siete países
o instituciones, y modificar cualquiera sin dejar rastro. Lo encontró el
diagnóstico técnico del 29 de octubre. Los registros de Supabase del 12 al 29 de
octubre no muestran ninguna lectura masiva; antes del 12 no hay registros. Los
formularios de captura no necesitan leer: solo agregan, con `return=minimal`.

**Consecuencia asumida.** Los formularios de corrección publicados dejaron de
funcionar y la app ya no los enlaza: la pestaña "Corrección de registros" muestra
un aviso. Mientras la corrección pasa al interior de la app, con registro de cada
cambio, las correcciones se piden por correo y las aplica Rodrigo. En los 17 días
anteriores hubo una sola corrección por formulario. Las políticas y permisos que
había quedaron en `backup_permisos_top_20261031`; el SQL trae las líneas para
volver atrás. Decidido por Rodrigo el 2026-10-31.

Desde el 2026-11-01 la corrección está dentro de la app: ver la decisión
siguiente.

*2026-10-31*

### El rol público solo tiene lo que usa
**Regla.** El rol público de Supabase (`anon`) y el rol `authenticated` solo
pueden agregar en `top_registros` y en `inscripciones_laboratorio`. No pueden
leer, modificar ni vaciar ninguna tabla, ni ejecutar las funciones de ingreso de
centros (`validar_login_centro`) ni de claves (`admin_*`), que llama la app con
su llave secreta. Lo que se cree en adelante en el esquema `public` nace cerrado
para ellos. Excepción por ahora: `irt_registros`, que usan el formulario IRT de
Panamá y la app IRT con una llave que no se pudo verificar; está vacía. SQL en
`sql/permisos_publicos.sql` (migración `permisos_publicos_minimos`); pruebas en
`tests/test_formularios.py`.

**Fundamento.** Cada permiso que nadie usa es una puerta. Con la llave pública,
que está escrita en los formularios, cualquiera podía probar claves de centros sin
límite de intentos, ver los nombres de todas las tablas por GraphQL y tenía, sobre
el papel, permiso de vaciar tablas. Comprobado en la base con transacciones
revertidas: la llave pública ya no puede iniciar sesión como centro ni leer la
bitácora o los respaldos, y sigue pudiendo agregar TOP; la app sigue ejecutando
el ingreso de centros y las funciones de claves. Los permisos de antes están en
`backup_permisos_publicos_20261101`. Decidido por Rodrigo el 2026-11-01. Ese mismo día se probó en vivo: un centro de Ecuador entró a la
plataforma y un TOP de prueba enviado desde el formulario de Perú llegó a la base
(registro 2618, respuesta 201). El registro se borró después, con respaldo en
`backup_registro_prueba_prue_20261101`.

*2026-11-01*

### Los registros se corrigen dentro de la app, con bitácora
**Regla.** Los TOP se corrigen en la pestaña "Corrección de registros" del perfil
de país. Cada gobierno ve y corrige solo registros de su país; UNODC elige el
país. La corrección la aplica la función `corregir_registro()` de la base, que
solo puede llamar la llave secreta de la app: comprueba que el registro sea del
país, que haya un motivo y que los campos existan, y si algo falla no cambia
nada. Cada campo corregido queda en `top_correcciones` con el valor anterior, el
nuevo, el motivo, quién y cuándo. Además, toda modificación o borrado de
`top_registros`, venga de donde venga, incluido el SQL Editor, queda en
`top_registros_auditoria` con el registro antes y después. SQL en
`sql/correccion_registros.sql`; pantalla en `pipeline/panel/correccion.py`;
pruebas en `tests/test_correccion.py`.

**Qué se puede corregir.** Los campos que envía el formulario TOP del país, con
las mismas reglas del formulario: semanas de 0 a 7, escalas de 0 a 20, promedios
no negativos, código de 4 letras y 8 números que coincida con la fecha de
nacimiento, fecha de entrevista no futura ni anterior a 2020, edad de 5 a 100
años, y las listas de centro, etapa, sexo y sustancia principal tal como están en
el formulario. Los totales de semanas se recalculan solos. No se corrige el país.

**Fundamento.** Corregir desde un formulario público exigía que la base aceptara
modificaciones de cualquiera con la llave pública, sin control de país y sin
rastro. Dentro de la app, el país sale del ingreso y la llave secreta nunca deja
el servidor. La bitácora permite saber, por ejemplo, qué se cambió y por qué, lo
que no se pudo saber del registro 2488 corregido por El Salvador el 27 de
octubre. Decidido por Rodrigo el 2026-11-01.

**Lo que no autoriza.** Borrar registros desde la app. Eso sigue reservado a
Rodrigo, con respaldo previo, y ahora además queda en la auditoría.

### Todo respaldo se crea con RLS activo y permisos revocados
**Regla.** Después de cada `CREATE TABLE ... AS SELECT`, se ejecuta
`ENABLE ROW LEVEL SECURITY` y `REVOKE ALL ... FROM anon, authenticated`, y se
verifica con `relrowsecurity`.

**Fundamento.** `CREATE TABLE AS` deja la tabla en el esquema `public`, que es el
que Supabase expone por PostgREST, y la tabla nueva no hereda las políticas de
la tabla de origen. Sin eso, una copia completa de los registros de pacientes
queda legible con la clave publicable que está en texto plano dentro de los
quince formularios.

*2026-09-02*

### Las protecciones se declaran, no se dejan por ausencia
**Regla.** Cada tabla lleva políticas explícitas para las operaciones que debe
denegar, aunque con RLS activo la ausencia de política ya bloquee.

**Fundamento.** Una tabla protegida solo porque nadie escribió una política se
abre el día que alguien agrega una de más sin darse cuenta. `top_registros` tiene
`deny_delete_all` explícito; `irt_registros` estaba protegida por ausencia y se
le agregó `deny_delete_irt`.

*2026-09-02*

### La app no borra registros de producción
**Regla.** Ninguna pantalla de la app ofrece borrar registros de pacientes. El
borrado masivo se hace desde el SQL Editor de Supabase, con respaldo previo,
conteo con la misma condición del `WHERE` y `RETURNING`. Se eliminó la pestaña
"Migración JotForm" completa, que era lo único que ofrecía borrado, junto con
`_migrar_excel_jotform`, `_insertar_lote_supabase` y `_eliminar_por_pais`, y de
paso las dos funciones muertas `_actualizar_registro` y `_eliminar_registro`.

**Fundamento.** La pestaña era andamiaje de la migración desde JotForm: su
propio aviso decía "úsalo para pruebas de migración y bórralo después", y su
título ya llevaba "(obsoleta)". Lo que quedaba vivo era un botón que borraba
todos los registros de un país entero, protegido solo por escribir la palabra
BORRAR en una caja de texto y disponible para cualquiera con la clave UNODC, en
la misma pantalla donde se trabaja todos los días. La protección correcta de una
operación irreversible sobre datos de pacientes no es una confirmación mejor: es
que la operación no esté ahí. Además, las tres funciones que se van devolvían el
código HTTP y nadie lo miraba, de modo que el "✓ Todos los registros eliminados"
aparecía igual aunque Supabase hubiera rechazado la llamada, el mismo patrón que
se corrigió el 1 de septiembre en el formulario de corrección.

**Verificado antes de sacarlo.** Búsqueda en todo el repositorio: las cinco
funciones se llamaban únicamente desde dentro de esa pestaña, y
`_actualizar_registro` y `_eliminar_registro` no se llamaban desde ningún lado
desde `e176885`. Las 102 pruebas siguen pasando.

**Consecuencia asumida.** Recargar datos históricos desde un Excel de JotForm ya
no se puede hacer desde la app. Si vuelve a hacer falta, se recupera del
historial de git; la migración de los cuatro países ya está hecha.

*2026-09-10*

### Cada gobierno administra las claves de sus centros, con una clave aparte
**Regla.** Cada país, o institución en México, tiene una clave de administrador
propia, guardada cifrada con bcrypt en `pais_admin`. Con ella, desde la pestaña
"Claves de centros", crea, restablece y desactiva las claves de sus centros. No
es la clave con la que entra al perfil del país. Qué centros reciben acceso, y
cuándo, lo decide cada gobierno. Las operaciones están en
`sql/admin_claves_centros.sql`.

**Fundamento.** Abrir la plataforma a los 111 centros no se sostiene si cada
clave pasa por Rodrigo. Las funciones que lo hacen posible se llaman con la llave
pública de Supabase, la misma que está en los formularios, así que cada llamada
tiene que traer un secreto que la base pueda verificar. La clave del perfil de
país no sirve para eso: vive en texto plano en los secretos de Streamlit y la
base no la conoce. Una clave aparte, además, separa ver los datos del país de dar
acceso a otros. Decidido por Rodrigo el 2026-10-27.

Desde el 2026-11-01 estas funciones solo las puede llamar la llave secreta de la
app, que es la que siempre las usó; la clave de administrador sigue siendo
necesaria. Ver "El rol público solo tiene lo que usa".

**Salvaguardas.** Con 5 intentos fallidos en 15 minutos el país queda bloqueado
ese rato, y los intentos quedan en `centro_bitacora`. Las funciones no levantan
excepción ante una clave incorrecta, porque deshacería ese registro. La clave
nueva de un centro se genera en la base, se muestra una sola vez y solo se
guarda su hash. Toda acción queda en la bitácora con `gobierno:<país>`. Un
código de centro tiene una sola clave, aunque se escriba con otras mayúsculas.

**Las claves que genera el módulo son solo mayúsculas y números.** Diez
caracteres de un alfabeto de 32, sin 0/O ni 1/I, porque se dictan por teléfono y
se escriben en el celular, y la clave distingue mayúsculas. De los 31 fallos de
login analizados en octubre, 12 fueron claves mal escritas. El login sigue
distinguiendo mayúsculas; las claves ya entregadas no cambian. Decidido por
Rodrigo el 2026-10-27.

**El gobierno no crea códigos de centro.** Para crear o restablecer una clave
elige el centro de una lista que sale del formulario TOP de su país
(`codigos_del_formulario()` en `pipeline/panel/gestion_claves.py`); no hay campo
de texto libre. Los códigos nacen en ese formulario y solo los agrega Rodrigo, así
que un centro nuevo primero entra al formulario y recién entonces puede recibir
clave. La restricción está en la app: la función de la base acepta cualquier
código, pero solo la llama quien tiene la clave de administrador. Decidido por
Rodrigo el 2026-10-27.

**Monte Fénix y Mahanaim no tienen administrador.** Cada una es un solo centro:
su perfil de institución ya muestra todo lo de su centro, así que no ven la
pestaña ni tienen fila en `pais_admin`. Si alguna vez suman centros, se les crea
la clave de administrador y se las saca de `SIN_GESTION_DE_CLAVES` en `app.py`.
Decidido por Rodrigo el 2026-10-27.

**Consecuencia asumida.** Un tercero que conozca el nombre de un país puede
bloquear su administración 15 minutos con intentos fallidos. No toca los datos
ni el acceso de los centros, y se prefirió eso a no tener bloqueo.

*2026-10-27*

---

## Arquitectura

### La app vuelve a cargar `pipeline/` sola y un monitor la revisa cada 30 minutos
**Regla.** `app.py` importa `pipeline/` dentro de `recarga_pipeline.pipeline_al_dia()`:
si el contenido de los `.py` de `pipeline/` cambió desde la ejecución anterior,
descarta de la memoria todos los módulos `pipeline.*` y vacía `st.cache_data`
antes de importar. La huella corta se muestra en la pantalla de acceso
("Versión xxxxxxxxxx"). `.github/workflows/monitor_app.yml` abre esa pantalla
sin iniciar sesión ni usar secretos, y falla si ve un error o si la versión no
es la de `main` 30 minutos después de publicada. Corre después de cada push a
`main`: mira a los 5 minutos y cada 5, y falla si a los 35 sigue la versión
vieja. También cada 30 minutos, como respaldo. El plazo se cuenta desde que el
commit llegó a `main`, no desde la fecha del commit, porque con el merge en dos
pasos el commit puede publicarse horas después de creado (2026-12-12). GitHub
se salta muchas ejecuciones programadas (el 2026-12-11 corrió una vez en 24
horas), pero no las de un push. El
Reboot después de cada merge sigue siendo obligatorio (regla 10 de `CLAUDE.md`)
hasta que Rodrigo decida quitarlo. Pruebas en `tests/test_recarga_pipeline.py`
y `tests/test_monitor.py`.

Todas las importaciones de `pipeline` que hace la app van en ese bloque de
`app.py`, dentro de `recarga_pipeline.intentos_de_importacion()`: ninguna dentro
de una función, ni en `app.py` ni en `pipeline/`. Si la importación se corta
con `KeyError` o `ImportError`, se reintenta hasta tres veces con `pipeline`
limpio. Las excepciones son los Word y PowerPoint, que corren en otro proceso,
y los Excel (`caract_excel.py`, `seg_excel.py`), que corren dentro de la app
pero solo pueden usar módulos que el bloque deja cargados. Las pruebas fallan
si aparece una importación fuera del bloque.

**Fundamento.** El "Updated app!" de Streamlit trae los archivos nuevos pero
deja en memoria los módulos de `pipeline/` ya cargados. Pasó tres veces
(INCIDENTES.md, 2026-10-30, 2026-11-01 y 2026-12-10); la tercera dejó la app
caída unas 5,5 horas y nadie se enteró hasta que un país escribió. Tres reglas
seguidas sobre el Reboot no lo evitaron, porque dependen de acordarse. Los
Word y PowerPoint no tenían el problema: se generan en un proceso aparte que
arranca de cero. Los Excel sí corren dentro de la app.

El candado no detiene al propio Streamlit, que al tomar un cambio saca los
módulos del proyecto de la memoria al empezar la ejecución de cada sesión. El
2026-12-11 eso cortó una importación de otra sesión (INCIDENTES.md): de ahí el
reintento, y la regla de importar todo dentro del bloque.

*2026-12-11*

### No se renombran las claves del runner
**Regla.** Las claves `pdf_caract` y `pdf_seg` se mantienen, aunque apunten a
`word_caract.py` y `word_seg.py`.

**Fundamento.** El nombre quedó de cuando esos reportes se generaban en PDF.
Renombrarlas obliga a cambiar `runner.py`, `app.py` y `reportes_centro.py` a la
vez, y eso ya produjo dos bugs: un KeyError al descargar el Word y el ícono del
archivo saliendo con el color equivocado. No vale la pena por un nombre.

*2026-09-01*

### `validacion_top.py` es la única fuente de criterios de validación
**Regla.** Ningún módulo implementa su propio criterio de rango, normalización o
clasificación. Todo vive en `pipeline/validacion_top.py` y los demás lo importan.

**Fundamento.** Antes cada consumidor reimplementaba su versión, y eso produjo
el peor error del sistema: seis módulos leían el sexo como H igual hombre y dos
lo leían como M igual masculino, de modo que ningún país quedaba bien contado en
ambos lados. El panel mostraba cero mujeres en tres países y los informes de
Perú reportaban 85 % de mujeres.

*2026-08-28*

### Las versiones se fijan exactas
**Regla.** `requirements.txt` lleva cada paquete con su versión exacta (`==`),
incluidos los que llegan como dependencia, igual a lo que corre en producción.
Una versión se cambia a propósito: se edita el archivo, se espera que las
pruebas automáticas de GitHub (`.github/workflows/pruebas.yml`, Python 3.14)
pasen en verde y recién entonces se reinicia la app. La app no usa
`use_container_width`, que Streamlit anunció que retira. Pruebas en
`tests/test_despliegue.py`.

**Fundamento.** Con rangos (`streamlit>=1.63,<2`), cada reinicio instalaba la
última versión disponible, y desde el 31 de octubre la app se reinicia después
de cada cambio. Además las pruebas corrían con Python 3.10 y pandas 2.3,
mientras producción usa Python 3.14 y pandas 3: un cambio de pandas que alterara
un cálculo pasaba las pruebas y llegaba igual a los países. Los registros de
Streamlit mostraban 68 avisos de que `use_container_width` se retira; el día que
una versión lo quite, la app no arranca. Decidido por Rodrigo el 2026-11-01.

*2026-11-01*

### La pasta base sola no dice el país
**Regla.** El país de un conjunto de registros sale de la columna de país. Si no
está, sale de los códigos de centro, comparados con la lista del formulario de
cada país. Si tampoco están, las sustancias sirven solo cuando son exclusivas de
un formulario (ver la regla siguiente, que la ajustó). La pasta base sola deja el país
como desconocido y se muestran todas las categorías. Pruebas en
`tests/test_bolivia.py`.

**Fundamento.** Bolivia usa el mismo formulario de sustancias que Perú. Antes,
un archivo sin columna de país y con pasta base se declaraba Perú, y los datos
de Bolivia habrían salido con las etiquetas y la portada de Perú. Un país
desconocido no recorta nada; un país equivocado sí. Pedido por Rodrigo al sumar
Bolivia.

*2026-11-24*

### El crack solo y la metanfetamina sola tampoco dicen el país
**Regla.** Desde que existe Honduras, el crack lo usan El Salvador y Honduras, y
la metanfetamina, México y Honduras. Sin columna de país ni códigos de centro,
solo la heroína identifica un país (Ecuador), y crack junto con metanfetamina
identifica Honduras. El crack solo o la metanfetamina sola dejan el país como
desconocido. Pruebas en `tests/test_honduras.py` y `tests/test_decisiones.py`.

**Fundamento.** La misma regla de la pasta base: un país desconocido no recorta
nada; un país equivocado sí. Antes, un archivo de Honduras sin columna de país y
sin metanfetamina se habría declarado El Salvador. En la base, la columna `pais`
siempre viene, así que esto solo cuenta para un Excel subido a mano.

*2026-12-08*

### Crack con metanfetamina tampoco dice el país
**Regla.** República Dominicana usa el mismo formulario de sustancias que
Honduras. Sin columna de país ni códigos de centro, solo la heroína identifica
un país (Ecuador). Crack con metanfetamina deja el país como desconocido, igual
que el crack solo, la metanfetamina sola y la pasta base. Con los códigos de
centro sí se distinguen: FUNCA, CHUEC y DJTCHI son de República Dominicana.
Pruebas en `tests/test_republica_dominicana.py` y `tests/test_honduras.py`.

**Fundamento.** La misma regla: un país desconocido no recorta nada; un país
equivocado sí. Con la regla anterior, un archivo de República Dominicana sin
columna de país ni códigos de centro se habría declarado Honduras. Aprobado por
Rodrigo al sumar República Dominicana.

*2026-12-15*

---

## Reglas de mantenimiento

1. **Ningún commit de código se cierra sin su línea en `CHANGELOG.md`, en el
   mismo commit.** Si queda para después, no se hace.
2. **Toda decisión que cierre una discusión entra en `DECISIONES.md` el mismo
   día**, con su fundamento. Una decisión sin fundamento escrito se rediscute en
   tres semanas.
3. **El handoff se genera a partir de estos dos archivos, no al revés.** Si un
   handoff dice algo que no está acá, falta la entrada; no se corrige el handoff.
