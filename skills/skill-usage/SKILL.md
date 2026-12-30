---
name: skill-usage
description: Lee la sesión del agente de código (Claude Code, Cursor u otro) y muestra una tabla con cuántas veces se usó cada skill y quién la activó. Úsala cuando el usuario pregunte qué skills se han usado, cuántas veces, o pida un resumen, conteo o estadísticas de skills de la sesión.
---

# Uso de skills en la sesión

Muestra una tabla con las skills usadas en la sesión, ordenadas de más a menos usada.

## Pasos

1. Si estás en Claude Code o Cursor, ejecuta el script de esta skill con su ruta completa. En cualquier otro agente no lo ejecutes, porque leería una sesión ajena: ve a «Sin script».

   ```
   python "<carpeta de esta skill>/scripts/skill_usage.py"
   ```

   Si `python` no existe, prueba `python3`. Sin argumentos lee la sesión actual de Claude Code o, en Cursor, la transcripción más reciente. Para otra sesión, añade la ruta de su archivo `.jsonl`.

2. Pega la salida completa en tu respuesta, como Markdown y fuera de un bloque de código, para que se vea como tabla. El usuario no siempre ve la salida de los comandos. Conserva los números y las notas. Si el usuario habla otro idioma, traduce los textos, pero no los nombres de las skills.

3. Comprueba que el agente y la sesión del encabezado son los que el usuario quería. Si no lo son, pide la ruta del archivo correcto.

## Sin script

Para otros agentes, chats sin terminal o si el script falla. Cuenta los usos que veas en la conversación, preséntalos con las mismas columnas (Skill, Uso, Veces, Quién la activó) y avisa de que es un **conteo aproximado**, porque los mensajes antiguos pueden haberse resumido. No inventes usos: una skill que solo aparece en la lista de disponibles no se ha usado.

## Qué cuenta como uso

- **Claude Code:** cada vez que el agente, un subagente o el usuario (con `/nombre`) carga una skill. Los intentos rechazados o fallidos se indican aparte. Los comandos como `/model` no son skills. Esta misma skill también aparece en la tabla.
- **Cursor:** cada lectura de un `SKILL.md`. Es aproximado, porque leer una skill no siempre significa aplicarla.

El script solo lee archivos locales. No envía nada ni modifica la sesión.
