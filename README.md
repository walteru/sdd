# sdd

CLI interactiva para transformar una idea ambigua en una unidad de trabajo
verificable — antes de pasarle nada a un agente de código.

## El problema que resuelve

Cuando una idea pasa directo de "tengo esto en mente" a un prompt de
implementación, el agente termina decidiendo solas cosas que debería decidir
una persona: qué queda dentro y fuera de alcance, qué se considera terminado,
qué riesgos son aceptables. `sdd` obliga a pasar por ese trabajo antes:

1. **Constitución** — principios y estándares del proyecto (una vez).
2. **Spec** — problema, alcance incluido/excluido, reglas de negocio, casos
   borde y **criterios de aceptación verificables**.
3. **Plan** — diseño técnico, datos/integraciones afectadas, estrategia de
   validación, riesgos.
4. **Tasks** — checklist derivado de los criterios de aceptación de la spec.
5. **Prompts** — `DEV.txt`, `TESTING.txt` y `SINGLE_DEVELOPER.txt`, listos
   para pasarle a un agente, con la spec/plan/tasks como única fuente de
   alcance.

No instala nada, no depende de paquetes externos (solo librería estándar de
Python) y genera Markdown simple que podés versionar, editar a mano o adaptar
a tu propio flujo.

### ¿Y en qué se diferencia de armar la spec a mano, o de instalar [Spec Kit](https://github.com/github/spec-kit) completo?

- Frente a **escribirlo a mano**: la CLI no te deja saltear secciones — pide
  explícitamente alcance excluido, casos borde y criterios de aceptación, que
  son justamente lo que se omite cuando se escribe una spec apurado.
- Frente a **Spec Kit**: no trae agentes, slash commands ni integración con un
  asistente en particular. Es la capa mínima — cinco comandos, cero
  dependencias — para quien solo necesita el documento, no la plataforma.
- Si ya usás [`prompt-equipos`](https://github.com/walteru/prompt-equipos) para
  generar los prompts `DEV`/`TESTING`/`SINGLE_DEVELOPER`, `sdd` resuelve el
  paso anterior: estructura la idea en una spec con criterios verificables
  *antes* de que exista el requerimiento que `prompt-equipos` necesita como
  entrada. Son complementarios, no compiten.

## Instalación

No requiere dependencias fuera de la librería estándar de Python 3.10+.

```bash
git clone https://github.com/walteru/sdd.git
cd sdd
chmod +x sdd.py
```

Alias sugerido (ajustá la ruta a donde clonaste el repo):

```bash
alias sdd='python3 /ruta/a/sdd/sdd.py'
```

## Uso

Ejecutá siempre desde la raíz del proyecto donde querés crear la spec.

```bash
sdd init      # crea .specify/memory/constitution.md (una vez por proyecto)
sdd spec      # crea specs/NNN-nombre-feature/spec.md
sdd plan      # crea plan.md para la ultima feature, o la indicada con --feature
sdd tasks     # crea tasks.md a partir de los criterios de aceptacion de la spec
sdd prompts   # crea prompts/DEV.txt, TESTING.txt y SINGLE_DEVELOPER.txt
```

O todo el flujo de punta a punta para una feature nueva:

```bash
sdd all
```

| Comando | Resultado |
|---|---|
| `sdd init` | Crea `.specify/memory/constitution.md`. |
| `sdd spec` | Crea `specs/NNN-feature/spec.md`. |
| `sdd plan` | Crea `plan.md` para la última feature o la indicada con `--feature`. |
| `sdd tasks` | Crea `tasks.md` usando los criterios de aceptación de la spec. |
| `sdd prompts` | Crea prompts para `DEV`, `TESTING` y `SINGLE_DEVELOPER`. |
| `sdd all` | Ejecuta el flujo completo. |

Ejemplos:

```bash
sdd spec --number 7
sdd plan --feature 007
sdd prompts --feature nombre-feature --force
```

Cada `sdd <comando>` te va preguntando los campos uno por uno en la terminal;
los bloques de texto largo (alcance, reglas, casos borde, etc.) terminan con
una línea que tenga solo un punto (`.`).

## Estructura generada

```text
.specify/
  memory/
    constitution.md

specs/
  001-nombre-feature/
    spec.md
    plan.md
    tasks.md
    prompts/
      DEV.txt
      TESTING.txt
      SINGLE_DEVELOPER.txt
```

## Ejemplo real

[`examples/001-demo/`](examples/001-demo/) tiene el output completo de un
`sdd all` para una feature de ejemplo ("exportar pedidos a CSV"): constitución,
spec con criterios de aceptación, plan técnico, tasks y los tres prompts
generados. Sirve para ver el resultado final sin tener que correr la CLI.

## Criterio de uso

Usá `sdd` antes de pasar trabajo a los agentes. La idea es transformar una
idea ambigua en una unidad de trabajo con alcance, criterios de aceptación,
riesgos, plan técnico y tasks. Después podés pasar el prompt generado:

```text
debes leer specs/001-nombre-feature/prompts/DEV.txt
```

O para un solo agente:

```text
debes leer specs/001-nombre-feature/prompts/SINGLE_DEVELOPER.txt
```

## Tests

```bash
python3 -m unittest test_sdd -v
```

## Tutorial

El recorrido paso a paso, con el mismo ejemplo de `examples/001-demo/`, está
acá: [sdd: especificá antes de delegarle una idea a un agente de IA](https://sincrodev.com/tutorials/sdd-spec-driven-development-antes-de-los-agentes/).

## Licencia

MIT — ver [`LICENSE`](LICENSE).
