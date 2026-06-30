# Plan: exportar reporte csv

Feature: 001-exportar-reporte-csv
Fecha: 2026-06-30
Spec: ./spec.md

## Resumen De La Spec

El equipo de finanzas pide los pedidos en CSV para conciliar contra el ERP; hoy lo arman a mano copiando de la grilla web.

## Contexto Tecnico

La grilla de pedidos ya filtra por fecha en el listado web; se reutiliza esa misma query, no se duplica logica de filtrado

## Diseno Propuesto

Un Messenger handler arma el CSV en background y deja el archivo listo para descarga, igual que el demo de tareas async del portfolio

## Datos E Integraciones

No hay migraciones nuevas; se lee de las tablas de pedidos existentes

## Estrategia De Validacion

Tests de integracion que verifiquen: CSV bien formado, filtro de fechas correcto, y 404/403 si se intenta exportar pedidos de otro usuario

## Riesgos

- El job puede demorar si el rango es muy amplio

## Despliegue Y Compatibilidad

Se puede desplegar sin downtime; no rompe el listado existente si la exportacion async falla
