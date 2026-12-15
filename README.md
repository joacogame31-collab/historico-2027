# Histórico 2027 · Control

App web para las fiestas 2027 en Histórico (Uruapan): mapa de mesas, reservaciones de los RPs, pagos, preventa, caja, corte y comisiones.

- `index.html`: la app (una sola página).
- `config.js`: configuración pública de Firebase.
- `firestore.rules`: reglas de seguridad (quién puede leer y escribir qué). Se pegan en Firebase > Firestore > Reglas.
- `tools/fs.py`: para respaldar o cargar datos por la API.

Acceso: cada persona entra con un código. Los códigos están en la colección `codigos` (rol `admin` o `rp`), nunca en este repositorio.
