# Backend AppTalleres

## Objetivo
Crear el backend base para registrar talleres y empleados, con roles de coordinador y mecánico.

## Modelos

### Taller
- id
- company_name
- cif
- phone
- email
- password_hash
- address
- city
- postal_code
- is_active

### Employee
- id
- first_name
- last_name
- dni
- phone
- email
- password_hash
- role
- taller_id
- is_active

## Roles
- coordinador
- mecanico

## Endpoints

### Taller
- POST /api/taller/register
- POST /api/taller/login

### Empleados
- POST /api/taller/coordinador/register
- POST /api/taller/mecanico/register
- POST /api/employee/login
- GET /api/taller/<int:taller_id>/employees

## Fase I

1. Un taller/empresa se registra.
2. Ese taller queda guardado en la base de datos.
3. El taller puede hacer login.
4. Una vez dentro, el taller puede registrar empleados.
5. Cada empleado pertenece a un taller concreto.
6. Cada empleado tiene un rol:
   - coordinador
   - mecanico
7. El taller puede ver un mini dashboard con cuántos empleados tiene.????
8. Los empleados también pueden hacer login.