#!/usr/bin/env python3
"""CLI interactiva para generar docs de Spec-Driven Development.

Uso rapido:
    sdd init
    sdd spec
    sdd plan
    sdd tasks
    sdd prompts
    sdd all
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT_MEMORY = Path(".specify") / "memory"
SPECS_DIR = Path("specs")


@dataclass(frozen=True)
class Feature:
    number: int
    slug: str
    path: Path

    @property
    def name(self) -> str:
        return self.slug.replace("-", " ")


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "feature"


def heading(text: str) -> None:
    print(f"\n== {text} ==")


def prompt(label: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value or default


def prompt_block(label: str, default: str = "") -> str:
    print(f"{label}")
    if default:
        print("(Enter para conservar valor actual, o escribi nuevo contenido. Termina con una linea con solo '.')")
        first = input("> ")
        if not first.strip():
            return default.strip()
        lines = [first]
    else:
        print("(Termina con una linea con solo '.')")
        lines = []

    while True:
        line = input("> ")
        if line.strip() == ".":
            break
        lines.append(line)
    return "\n".join(lines).strip()


def yes_no(label: str, default: bool = True) -> bool:
    marker = "S/n" if default else "s/N"
    value = input(f"{label} [{marker}]: ").strip().lower()
    if not value:
        return default
    return value in {"s", "si", "sí", "y", "yes"}


def bulletize(text: str) -> str:
    lines = [line.strip("-* \t") for line in text.splitlines() if line.strip()]
    if not lines:
        return "- Pendiente de definir."
    return "\n".join(f"- {line}" for line in lines)


def numbered_items(text: str) -> list[str]:
    items = [line.strip("-* \t") for line in text.splitlines() if line.strip()]
    return items or ["Pendiente de definir"]


def ensure_dirs() -> None:
    ROOT_MEMORY.mkdir(parents=True, exist_ok=True)
    SPECS_DIR.mkdir(exist_ok=True)


def feature_dirs() -> list[Feature]:
    if not SPECS_DIR.exists():
        return []

    features: list[Feature] = []
    for path in SPECS_DIR.iterdir():
        if not path.is_dir():
            continue
        match = re.match(r"^(?P<num>\d{3})-(?P<slug>.+)$", path.name)
        if match:
            features.append(
                Feature(
                    number=int(match["num"]),
                    slug=match["slug"],
                    path=path,
                )
            )
    return sorted(features, key=lambda item: item.number)


def next_feature_number() -> int:
    features = feature_dirs()
    return features[-1].number + 1 if features else 1


def resolve_feature(value: str | None) -> Feature:
    features = feature_dirs()
    if not features:
        sys.exit("[sdd] No hay features en specs/. Ejecuta primero: sdd spec")

    if not value:
        return features[-1]

    lowered = value.lower()
    for feature in features:
        if (
            value == f"{feature.number:03d}"
            or lowered == feature.slug
            or lowered in feature.path.name.lower()
        ):
            return feature

    available = "\n  - ".join(feature.path.name for feature in features)
    sys.exit(f"[sdd] No encontre la feature '{value}'. Disponibles:\n  - {available}")


def read_section(path: Path, heading_name: str) -> str:
    if not path.is_file():
        return ""
    raw = path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"^## {re.escape(heading_name)}\s*$\n(?P<body>.*?)(?=^## |\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(raw)
    return match["body"].strip() if match else ""


def write_file(path: Path, content: str, force: bool) -> None:
    if path.exists() and not force:
        if not yes_no(f"[sdd] {path} ya existe. Sobrescribir?", False):
            print(f"[sdd] Conservado: {path}")
            return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    print(f"[sdd] generado: {path}")


def command_init(args: argparse.Namespace) -> None:
    ensure_dirs()
    target = ROOT_MEMORY / "constitution.md"

    heading("Constitucion del proyecto")
    project = prompt("Nombre del proyecto", Path.cwd().name)
    purpose = prompt_block("Proposito del producto/proyecto:")
    principles = prompt_block(
        "Principios no negociables del equipo, uno por linea:",
        "Alcance explicito antes de implementar\nTests proporcionales al riesgo\nCambios pequenos y revisables",
    )
    standards = prompt_block(
        "Estandares tecnicos esperados, uno por linea:",
        "Respetar patrones existentes\nNo agregar complejidad no pedida\nDocumentar decisiones no obvias",
    )
    workflow = prompt_block(
        "Flujo de trabajo esperado, uno por linea:",
        "Spec antes de plan\nPlan antes de tasks\nTasks antes de implementacion",
    )

    content = f"""# Constitucion: {project}

Fecha: {date.today().isoformat()}

## Proposito

{purpose or "Pendiente de definir."}

## Principios

{bulletize(principles)}

## Estandares Tecnicos

{bulletize(standards)}

## Flujo De Trabajo

{bulletize(workflow)}

## Criterio De Cierre

- La implementacion cumple la especificacion vigente.
- Los criterios de aceptacion tienen validacion suficiente.
- Los riesgos residuales quedan explicitados.
- El trabajo fuera de alcance queda separado como seguimiento opcional.
"""
    write_file(target, content, args.force)


def command_spec(args: argparse.Namespace) -> None:
    ensure_dirs()

    heading("Nueva especificacion")
    title = prompt("Nombre corto de la feature")
    if not title:
        sys.exit("[sdd] El nombre de la feature es obligatorio.")

    number = args.number or next_feature_number()
    slug = slugify(title)
    feature = Feature(number=number, slug=slug, path=SPECS_DIR / f"{number:03d}-{slug}")

    colliding = next(
        (existing for existing in feature_dirs() if existing.number == number and existing.path != feature.path),
        None,
    )
    if colliding:
        sys.exit(
            f"[sdd] El numero {number:03d} ya esta en uso por '{colliding.path.name}'. "
            "Elegi otro --number o reutiliza el nombre de esa feature."
        )

    problem = prompt_block("Problema u oportunidad que resuelve:")
    users = prompt_block("Usuarios, roles o sistemas afectados, uno por linea:")
    goals = prompt_block("Objetivos de negocio/producto, uno por linea:")
    scope_in = prompt_block("Alcance incluido, uno por linea:")
    scope_out = prompt_block("Fuera de alcance, uno por linea:")
    main_flow = prompt_block("Flujo principal esperado:")
    rules = prompt_block("Reglas de negocio, restricciones o invariantes, uno por linea:")
    edge_cases = prompt_block("Casos borde relevantes, uno por linea:")
    acceptance = prompt_block("Criterios de aceptacion verificables, uno por linea:")
    questions = prompt_block("Dudas abiertas o supuestos, uno por linea:")

    content = f"""# Spec: {title}

Feature: {feature.path.name}
Fecha: {date.today().isoformat()}
Estado: Draft

## Problema

{problem or "Pendiente de definir."}

## Usuarios Y Actores

{bulletize(users)}

## Objetivos

{bulletize(goals)}

## Alcance Incluido

{bulletize(scope_in)}

## Fuera De Alcance

{bulletize(scope_out)}

## Flujo Principal

{main_flow or "Pendiente de definir."}

## Reglas De Negocio

{bulletize(rules)}

## Casos Borde

{bulletize(edge_cases)}

## Criterios De Aceptacion

{bulletize(acceptance)}

## Dudas Y Supuestos

{bulletize(questions)}
"""
    write_file(feature.path / "spec.md", content, args.force)


def command_plan(args: argparse.Namespace) -> None:
    feature = resolve_feature(args.feature)
    spec_path = feature.path / "spec.md"

    heading(f"Plan tecnico para {feature.path.name}")
    context = prompt_block("Contexto tecnico relevante:")
    architecture = prompt_block("Diseño propuesto o zonas probables de cambio:")
    data = prompt_block("Datos, migraciones, contratos o integraciones afectadas:")
    validation = prompt_block("Estrategia de validacion y TDD:")
    risks = prompt_block("Riesgos tecnicos, uno por linea:")
    rollout = prompt_block("Despliegue, rollback o compatibilidad:")

    content = f"""# Plan: {feature.name}

Feature: {feature.path.name}
Fecha: {date.today().isoformat()}
Spec: ./spec.md

## Resumen De La Spec

{read_section(spec_path, "Problema") or "Ver spec.md."}

## Contexto Tecnico

{context or "Pendiente de definir."}

## Diseno Propuesto

{architecture or "Pendiente de definir."}

## Datos E Integraciones

{data or "Sin impacto identificado."}

## Estrategia De Validacion

{validation or "Pendiente de definir."}

## Riesgos

{bulletize(risks)}

## Despliegue Y Compatibilidad

{rollout or "Pendiente de definir."}
"""
    write_file(feature.path / "plan.md", content, args.force)


def command_tasks(args: argparse.Namespace) -> None:
    feature = resolve_feature(args.feature)
    spec_path = feature.path / "spec.md"
    acceptance = numbered_items(read_section(spec_path, "Criterios De Aceptacion"))

    heading(f"Tareas para {feature.path.name}")
    extra = prompt_block("Tareas adicionales necesarias, una por linea:")
    extra_items = numbered_items(extra) if extra else []

    lines = [
        f"# Tasks: {feature.name}",
        "",
        f"Feature: {feature.path.name}",
        f"Fecha: {date.today().isoformat()}",
        "Spec: ./spec.md",
        "Plan: ./plan.md",
        "",
        "## Checklist",
        "",
        "- [ ] Confirmar que la spec no tiene ambiguedades bloqueantes.",
        "- [ ] Revisar el plan tecnico contra la arquitectura existente.",
        "- [ ] Definir validacion minima antes de implementar.",
    ]

    lines.extend(["", "## Implementacion Por Criterio De Aceptacion", ""])
    for index, item in enumerate(acceptance, 1):
        lines.append(f"- [ ] CA{index}: {item}")

    if extra_items:
        lines.extend(["", "## Tareas Tecnicas Adicionales", ""])
        for item in extra_items:
            lines.append(f"- [ ] {item}")

    lines.extend(
        [
            "",
            "## Cierre",
            "",
            "- [ ] Tests o validaciones ejecutadas y documentadas.",
            "- [ ] Riesgos residuales explicitados.",
            "- [ ] Seguimiento opcional separado del alcance actual.",
        ]
    )

    write_file(feature.path / "tasks.md", "\n".join(lines), args.force)


def render_prompt(role: str, feature: Feature) -> str:
    role_upper = role.upper()
    if role == "SINGLE_DEVELOPER":
        mission = (
            "Asumi DEV y TESTING. Implementa, valida y auto-revisa el alcance "
            "razonable definido por la spec, plan y tasks."
        )
    elif role == "DEV":
        mission = (
            "Primera pasada: analiza y propone sin modificar codigo. "
            "Implementa solo cuando el coordinador lo pida explicitamente."
        )
    else:
        mission = (
            "Revisa criticamente la spec, el plan, las tasks y cualquier entrega de DEV. "
            "Distingui bloqueantes reales de mejoras opcionales."
        )

    return f"""# Prompt {role_upper}: {feature.name}

Debes leer estas fuentes desde la raiz del proyecto:

1. ./.specify/memory/constitution.md
2. ./specs/{feature.path.name}/spec.md
3. ./specs/{feature.path.name}/plan.md
4. ./specs/{feature.path.name}/tasks.md

Rol: {role_upper}

{mission}

Reglas:

- La spec define el comportamiento esperado.
- El plan explica la estrategia tecnica, pero no puede ampliar alcance por si mismo.
- Las tasks ordenan el trabajo; si contradicen la spec, reporta la contradiccion.
- No conviertas dudas, riesgos o seguimiento opcional en alcance automatico.
- Si falta una decision de negocio bloqueante, pregunta antes de implementar.
- Si existe un supuesto tecnico razonable y reversible, declaralo y avanza segun tu rol.
- Mantene separado: cumplimiento del requerimiento, riesgos, mejoras opcionales y fuera de alcance.

Formato esperado:

{role.lower()}:

CRITERIOS DE ACEPTACION:
* ...

PLAN / REVISION:
* ...

VALIDACION:
* ...

RIESGOS Y SUPUESTOS:
* ...

SEGUIMIENTO OPCIONAL / FUERA DE ALCANCE:
* ...

CIERRE:
* ...
"""


def command_prompts(args: argparse.Namespace) -> None:
    feature = resolve_feature(args.feature)
    prompts_dir = feature.path / "prompts"
    for role in ("DEV", "TESTING", "SINGLE_DEVELOPER"):
        write_file(prompts_dir / f"{role}.txt", render_prompt(role, feature), args.force)


def command_all(args: argparse.Namespace) -> None:
    if not (ROOT_MEMORY / "constitution.md").exists():
        command_init(args)
    command_spec(args)
    feature = resolve_feature(None)
    args.feature = feature.path.name
    command_plan(args)
    command_tasks(args)
    command_prompts(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sdd",
        description="Genera documentos y prompts de Spec-Driven Development.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def add_common(subparser: argparse.ArgumentParser) -> None:
        subparser.add_argument("--force", action="store_true", help="Sobrescribir archivos existentes.")

    init_parser = subparsers.add_parser("init", help="Crear .specify/memory/constitution.md")
    add_common(init_parser)
    init_parser.set_defaults(func=command_init)

    spec_parser = subparsers.add_parser("spec", help="Crear specs/NNN-feature/spec.md")
    add_common(spec_parser)
    spec_parser.add_argument("--number", type=int, help="Numero de feature a usar.")
    spec_parser.set_defaults(func=command_spec)

    plan_parser = subparsers.add_parser("plan", help="Crear plan.md para una feature.")
    add_common(plan_parser)
    plan_parser.add_argument("--feature", help="Numero, slug o nombre de directorio de feature.")
    plan_parser.set_defaults(func=command_plan)

    tasks_parser = subparsers.add_parser("tasks", help="Crear tasks.md para una feature.")
    add_common(tasks_parser)
    tasks_parser.add_argument("--feature", help="Numero, slug o nombre de directorio de feature.")
    tasks_parser.set_defaults(func=command_tasks)

    prompts_parser = subparsers.add_parser("prompts", help="Crear prompts DEV/TESTING/SINGLE_DEVELOPER.")
    add_common(prompts_parser)
    prompts_parser.add_argument("--feature", help="Numero, slug o nombre de directorio de feature.")
    prompts_parser.set_defaults(func=command_prompts)

    all_parser = subparsers.add_parser("all", help="Ejecutar init si hace falta, spec, plan, tasks y prompts.")
    add_common(all_parser)
    all_parser.add_argument("--number", type=int, help="Numero de feature a usar.")
    all_parser.set_defaults(func=command_all)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
