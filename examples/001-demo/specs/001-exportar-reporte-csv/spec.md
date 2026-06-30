# Spec: Exportar reporte CSV

Feature: 001-exportar-reporte-csv
Fecha: 2026-06-30
Estado: Draft

## Problema

El equipo de finanzas pide los pedidos en CSV para conciliar contra el ERP; hoy lo arman a mano copiando de la grilla web.

## Usuarios Y Actores

- Usuario autenticado con rol 'finanzas'

## Objetivos

- Reducir el tiempo de conciliacion mensual de horas a minutos

## Alcance Incluido

- Exportar pedidos propios del usuario filtrados por rango de fechas

## Fuera De Alcance

- Exportar pedidos de otros usuarios (eso lo cubre el admin, fuera de esta feature)

## Flujo Principal

El usuario elige un rango de fechas y dispara la exportacion; el sistema arma el CSV en un job async y le avisa cuando esta listo para descargar

## Reglas De Negocio

- Solo se exportan pedidos del propio usuario (mismo control de acceso que el listado)

## Casos Borde

- Rango de fechas vacio o invertido (desde > hasta); usuario sin pedidos en el rango
- Un pedido con NULL en un campo opcional no debe romper la fila del CSV

## Criterios De Aceptacion

- La exportacion respeta el filtro de fechas, el CSV abre correctamente en Excel/LibreOffice, y un usuario no puede exportar pedidos ajenos

## Dudas Y Supuestos

- Se asume que el volumen tipico no supera unos pocos miles de filas por exportacion; si crece, evaluar paginar el job en background
