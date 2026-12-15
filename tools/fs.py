#!/usr/bin/env python3
"""Lee y escribe la base de datos de la app por la API REST de Firestore.
Uso:
  fs.py CONFIG_JS CODIGO dump SALIDA.json        # baja todas las colecciones
  fs.py CONFIG_JS CODIGO seed DATOS.json         # escribe {coleccion: {id: doc}}
  fs.py CONFIG_JS CODIGO delete coleccion/id      # borra un documento
  fs.py CONFIG_JS - seed-open DATOS.json         # igual, sin sesión (solo con la base en modo de prueba)
El CODIGO debe ser un código de admin. No guardes códigos en el repositorio.
"""
import json, re, sys, urllib.request, urllib.error

COLS = ['eventos', 'mesas', 'rps', 'config', 'preventa', 'reservas', 'pagos', 'gastos', 'cortes', 'pagosrp', 'codigos']

def load_cfg(path):
    t = open(path, encoding='utf-8').read()
    return {k: v for k, v in re.findall(r'(\w+)\s*:\s*"([^"]*)"', t)}

def req(method, url, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={'Content-Type': 'application/json'})
    if token: r.add_header('Authorization', 'Bearer ' + token)
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            return json.loads(f.read() or b'{}')
    except urllib.error.HTTPError as e:
        raise SystemExit(f'{method} {url.split("?")[0]} -> {e.code}: {e.read().decode()[:400]}')

def enc(v):
    if v is None: return {'nullValue': None}
    if isinstance(v, bool): return {'booleanValue': v}
    if isinstance(v, int): return {'integerValue': str(v)}
    if isinstance(v, float): return {'doubleValue': v}
    if isinstance(v, str): return {'stringValue': v}
    if isinstance(v, list): return {'arrayValue': {'values': [enc(x) for x in v]}}
    if isinstance(v, dict): return {'mapValue': {'fields': {k: enc(x) for k, x in v.items()}}}
    raise TypeError(type(v))

def dec(v):
    (k, x), = v.items()
    if k == 'nullValue': return None
    if k in ('integerValue',): return int(x)
    if k == 'doubleValue': return float(x)
    if k == 'arrayValue': return [dec(y) for y in x.get('values', [])]
    if k == 'mapValue': return {a: dec(b) for a, b in x.get('fields', {}).items()}
    return x

def main():
    cfgp, code, cmd, path = sys.argv[1:5]
    cfg = load_cfg(cfgp)
    base = f'https://firestore.googleapis.com/v1/projects/{cfg["projectId"]}/databases/(default)/documents'
    token = None
    if code != '-':
        a = req('POST', f'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={cfg["apiKey"]}', {'returnSecureToken': True})
        token, uid = a['idToken'], a['localId']
        req('PATCH', f'{base}/sesiones/{uid}', {'fields': {'codigo': enc(code), 'fecha': enc('claude')}}, token)
    if cmd == 'dump':
        out = {}
        for c in COLS:
            out[c] = {}
            page = ''
            while True:
                r = req('GET', f'{base}/{c}?pageSize=300' + (f'&pageToken={page}' if page else ''), token=token)
                for d in r.get('documents', []):
                    out[c][d['name'].split('/')[-1]] = {k: dec(v) for k, v in d.get('fields', {}).items()}
                page = r.get('nextPageToken')
                if not page: break
        json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('ok', {k: len(v) for k, v in out.items()})
    elif cmd in ('seed', 'seed-open'):
        data = json.load(open(path, encoding='utf-8'))
        n = 0
        for c, docs in data.items():
            for i, d in docs.items():
                req('PATCH', f'{base}/{c}/{i}', {'fields': {k: enc(v) for k, v in d.items()}}, token); n += 1
        print('ok', n, 'documentos')
    elif cmd == 'delete':  # path = coleccion/id
        req('DELETE', f'{base}/{path}', token=token); print('borrado', path)
    if token:
        req('DELETE', f'{base}/sesiones/{uid}', token=token)

main()
