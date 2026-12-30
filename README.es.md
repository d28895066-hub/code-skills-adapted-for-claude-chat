# skillgap

**Descubre qué pierde una skill antes de llevarla a otra plataforma.**

[English](README.md) · [Añadir una plataforma](CONTRIBUTING.md)

Claude, Copilot, Codex y Gemini CLI pueden leer un `SKILL.md`, pero no hacen lo mismo con él. Un hook que bloqueaba un comando peligroso, una skill que solo corría si escribías su nombre o un `$ARGUMENTS` pueden dejar de funcionar sin mostrar ningún error.

`skillgap` te dice qué se pierde, qué tienes que decidir tú y qué pudo reescribir. También genera la skill convertida.

```console
$ skillgap check examples/review-pr
review-pr (read as claude-code)

target        lost  needs you  undocumented  rewritten
claude-chat   3     2          1             3
claude-code   0     0          0             0
codex         2     1          1             4
copilot       1     1          0             3
cursor        2     1          1             3
cursor-rules  4     2          0             3
gemini        3     1          1             3
```

```console
$ skillgap check examples/review-pr --to codex
review-pr -> OpenAI Codex
(read as claude-code; change it with --from)

LOST (no equivalent)
  - context: runs in the main conversation instead of a separate subagent
  - hooks: hooks will not run; anything they enforced is no longer enforced

NEEDS YOU (left as it was)
  - subagents: names another product's agents; use the target's own or sequential passes  [SKILL.md:24]
...
```

## Instalar

Necesita Python 3.11 o posterior, sin dependencias. Aún no está en PyPI.

```bash
pip install git+https://github.com/d28895066-hub/code-skills-adapted-for-claude-chat
```

## Usar

```bash
skillgap check mi-skill/                         # compara todos los destinos
skillgap check mi-skill/ --to gemini             # detalle de uno
skillgap check mi-skill/ --to codex --strict     # sale con 1 si hay pérdidas (para CI)
skillgap convert mi-skill/ --to copilot -o salida
skillgap platforms                               # destinos y sus fuentes
```

Lee una carpeta de skill, un `SKILL.md`, un comando de Claude Code (`.md`), una regla de Cursor (`.mdc`) o un archivo `.instructions.md` de Copilot.

| Destino | Escribe |
|---|---|
| `claude-code` | `.claude/skills/<name>/` |
| `claude-chat` | `<name>/`, lista para comprimir y subir |
| `copilot` | `.github/skills/<name>/` |
| `codex` | `.agents/skills/<name>/` |
| `gemini` | `.gemini/skills/<name>/` |
| `cursor` | `.cursor/skills/<name>/` |
| `cursor-rules` | `.cursor/rules/<name>.mdc` |

La plataforma de origen se deduce de la ruta. Si no acierta, indícala con `--from`. El informe sale en inglés.

## Límites

- Busca patrones en el texto: puede pasar por alto una dependencia o marcar una simple mención.
- Se basa en la documentación oficial de cada plataforma, no en pruebas dentro de cada producto. Prueba el resultado.
- "Undocumented" significa que la página oficial no dice qué pasa.
- Las plataformas cambian: `skillgap platforms` muestra cuándo se leyó cada página.
- Nunca ejecuta código de la skill ni sigue enlaces simbólicos. Te dice qué archivos omitió.

Si buscas un gestor que instale y traduzca skills para muchos más agentes, mira [SkillKit](https://github.com/rohitg00/skillkit).

## También aquí

En [`skills/`](skills/) están las skills adaptadas a Claude chat que dieron origen al proyecto. [`cc-adapter`](skills/cc-adapter/SKILL.md) cubre lo que un programa no puede hacer: reescribir las instrucciones con criterio. [`skill-usage`](skills/skill-usage/SKILL.md) muestra una tabla con cuántas veces se cargó cada skill en una sesión (exacta en Claude Code, aproximada en los demás).

La herramienta tiene licencia [MIT](LICENSE). Los archivos comprimidos de `skills/` conservan sus propios términos: consulta [NOTICE.md](NOTICE.md).
