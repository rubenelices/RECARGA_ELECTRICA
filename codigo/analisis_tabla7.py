"""Análisis de la tabla 7 de Schiffer y Walther (2017), p. 1006.
Datos: tabla7_articulo.csv, transcrita del PDF publicado (pdftotext -layout) y revisada a mano.
Uso: python analisis_tabla7.py  -> imprime los recuentos y estadísticos citados en el informe."""
import csv, statistics as st
from collections import defaultdict
D = defaultdict(dict)
with open('tabla7_articulo.csv') as f:
    for r in csv.DictReader(f):
        D[r['inst']][r['m']] = dict(vh=int(r['vh']), dist=float(r['dist']), st=int(r['st']),
                                    time=float(r['time']), gap=float(r['gap']))
I = list(D)
opt = lambda i, m: D[i][m]['gap'] == 0.0 and D[i][m]['time'] < 7200
fam = lambda i: 'rc' if i.startswith('rc') else i[0]
size = lambda i: int(i.split('-')[1])
print('instancias', len(I))
# A.1: mejoras por recarga parcial
evr = [i for i in I if D[i]['EVRP-TWPR']['dist'] < D[i]['EVRP-TW']['dist'] - 1e-9]
elr = [i for i in I if D[i]['ELRP-TWPR']['dist'] < D[i]['ELRP-TW']['dist'] - 1e-9]
print('PR mejora EVRP:', len(evr), evr)
print('PR mejora ELRP:', len(elr), elr)
print('interseccion:', sorted(set(evr) & set(elr)), 'union:', len(set(evr) | set(elr)))
print('  EVRP con ambos optimos:', [i for i in evr if opt(i,'EVRP-TW') and opt(i,'EVRP-TWPR')])
print('  ELRP con ambos optimos:', [i for i in elr if opt(i,'ELRP-TW') and opt(i,'ELRP-TWPR')])
for i in elr: print('   ', i, D[i]['ELRP-TW']['dist'], D[i]['ELRP-TWPR']['dist'],
                    round(100*(D[i]['ELRP-TW']['dist']-D[i]['ELRP-TWPR']['dist'])/D[i]['ELRP-TW']['dist'],2))
# afirmacion 'ambos ELRP mejoran a ambos EVRP en todas'
bad = [(i,a,b) for i in I for a in ('ELRP-TW','ELRP-TWPR') for b in ('EVRP-TW','EVRP-TWPR')
       if not D[i][a]['dist'] < D[i][b]['dist']]
print('ELRP no mejor que EVRP:', bad)
# A.3: estaciones distintas
for a,b in (('ELRP-TWPR','EVRP-TWPR'),('ELRP-TW','EVRP-TW')):
    more = [i for i in I if D[i][a]['st'] > D[i][b]['st']]
    eq = [i for i in I if D[i][a]['st'] == D[i][b]['st']]
    less = [i for i in I if D[i][a]['st'] < D[i][b]['st']]
    diff = [D[i][a]['st']-D[i][b]['st'] for i in I]
    print(a,'vs',b,': mas',len(more),'igual',len(eq),'menos',len(less), 'diff+1:',diff.count(1),'diff>=2:',sum(d>=2 for d in diff))
    print('   menos:', less)
# B.2: ahorro de ELRP-TWPR frente a EVRP-TWPR (localizacion) y frente a EVRP-TW (todo)
def resumen(a, b, etiqueta):
    print('==', etiqueta)
    rows = []
    for i in I:
        s = 100*(D[i][b]['dist']-D[i][a]['dist'])/D[i][b]['dist']
        rows.append((i, s, opt(i,a) and opt(i,b)))
    def line(name, sel):
        v = [s for _,s,_ in sel]
        if v: print(f'  {name:14s} n={len(v):2d} media={st.mean(v):5.2f} mediana={st.median(v):5.2f} min={min(v):5.2f} max={max(v):5.2f}')
    line('todas', rows)
    line('ambas optimas', [r for r in rows if r[2]])
    line('alguna no opt', [r for r in rows if not r[2]])
    for n in (5,10,15):
        line(f'{n} clientes', [r for r in rows if size(r[0])==n])
        line(f'{n} cl. optimas', [r for r in rows if size(r[0])==n and r[2]])
    for fm in ('c','r','rc'):
        line(f'familia {fm}', [r for r in rows if fam(r[0])==fm])
    mx = max(rows, key=lambda r: r[1]); print('  max en', mx)
    return rows
resumen('ELRP-TWPR','EVRP-TWPR','ELRP-TWPR frente a EVRP-TWPR (efecto localizacion+clientes)')
resumen('ELRP-TWPR','EVRP-TW','ELRP-TWPR frente a EVRP-TW (efecto total)')
resumen('EVRP-TWPR','EVRP-TW','EVRP-TWPR frente a EVRP-TW (recarga parcial, sin localizacion)')
print('optimos por modelo:', {m: sum(opt(i,m) for i in I) for m in ('EVRP-TW','EVRP-TWPR','ELRP-TW','ELRP-TWPR')})
# A.3: en los ELRP, st. coincide con el número de estaciones de la instancia (con S0), es decir, con O_UB.
# Se comprueba con las instancias originales en validacion_schneider.py (función leer) y está en CAMBIOS.md.
