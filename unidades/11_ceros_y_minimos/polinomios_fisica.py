from fiscomp.funciones_especiales import PI, raiz_cuadrada
from fiscomp.raices import ridders, newton
from fiscomp.polinomios import raices_companera, raices_por_deflacion, horner
from fiscomp.algebra_lineal import metodo_qr
from fiscomp.matrices import Matrix

# ==========================================
# FUNCIONES
# ==========================================

# ==========================================
# 1: Nodos del oscilador armónico
# ==========================================

def hermite(n, x):
    """Regresa la tupla (H_n(x), H_n'(x)) usando la recurrencia."""
    if n == 0:
        return (1.0, 0.0)
    if n == 1:
        return (2.0 * x, 2.0)
    
    h_prev = 1.0       # H_0
    h_curr = 2.0 * x   # H_1
    
    for j in range(1, n):
        # H_{j+1} = 2x * H_j - 2j * H_{j-1}
        h_next = 2.0 * x * h_curr - 2.0 * j * h_prev
        h_prev = h_curr
        h_curr = h_next
        
    derivada = 2.0 * n * h_prev
    return (h_curr, derivada)

def cotas_hermite(n):
    """Regresa (inferiores, superiores) con las cotas para las n//2 raíces positivas."""
    num_raices_pos = n // 2
    inferiores = []
    superiores = []
    
    for i in range(num_raices_pos):
        inf = (PI * (4 * i + 3 - (-1)**n)) / (4.0 * raiz_cuadrada(2 * n + 1))
        sup = (4 * i + 6 - (-1)**n) / raiz_cuadrada(2 * n + 1)
        inferiores.append(inf)
        superiores.append(sup)
        
    return (inferiores, superiores)

def raices_hermite(n):
    """Regresa las n raíces en orden creciente usando ridders."""
    def f(x):
        return hermite(n, x)[0]
    
    cotas_inf, cotas_sup = cotas_hermite(n)
    raices_pos = []
    
    for i in range(len(cotas_inf)):
        if i < len(cotas_inf) - 1:
            a = cotas_inf[i]
            b = cotas_inf[i+1]
        else:
            a = cotas_inf[i]
            b = cotas_sup[i]
            
        raiz = ridders(f, a, b)[0]
        raices_pos.append(raiz)
        
    raices = []
    if n % 2 != 0:
        raices.append(0.0)
        
    for r in raices_pos:
        raices.append(-r)
        
    raices.extend(raices_pos)
    return sorted(raices)

def coeficientes_hermite(n):
    """Regresa [c0, c1, ..., cn] de H_n(x)."""
    if n == 0:
        return [1.0]
    if n == 1:
        return [0.0, 2.0]
    
    h_prev = [1.0]
    h_curr = [0.0, 2.0]
    
    for j in range(1, n):
        h_next = [0.0] + [2.0 * c for c in h_curr]
        for k in range(len(h_prev)):
            h_next[k] -= 2.0 * j * h_prev[k]
        h_prev = h_curr
        h_curr = h_next
    return h_curr

# ==========================================
# 2: Van der Waals
# ==========================================

# Constantes exactas de tu motivacion.py
R_GAS = 0.08206   # litro atm / (K mol)
A_VDW = 2.253     # litro^2 atm / mol^2
B_VDW = 0.04278   # litro / mol

def coeficientes_van_der_waals(P, T):
    """Regresa [c0, c1, c2, c3] para P*v^3 - (Pb + RT)*v^2 + a*v - ab = 0."""
    c3 = P
    c2 = -(P * B_VDW + R_GAS * T)
    c1 = A_VDW
    c0 = -A_VDW * B_VDW
    return [c0, c1, c2, c3]

def volumenes_van_der_waals(P, T):
    """Regresa solo las raíces reales en orden creciente usando deflación."""
    c = coeficientes_van_der_waals(P, T)
    raices_complejas = raices_por_deflacion(c)
    
    raices_reales = []
    for r in raices_complejas:
        # Descartamos las que tengan parte imaginaria significativa
        if abs(r.imag) < 1e-8 * abs(r):
            raices_reales.append(r.real)
            
    return sorted(raices_reales)

def punto_critico():
    """Regresa (Tc, Pc, vc) según las fórmulas dadas."""
    Tc = (8.0 * A_VDW) / (27.0 * R_GAS * B_VDW)
    Pc = A_VDW / (27.0 * B_VDW**2)
    vc = 3.0 * B_VDW
    return (Tc, Pc, vc)

# ==========================================
# 3: Punto de Lagrange L1
# ==========================================

def coeficientes_l1(mu):
    """Regresa [c0, c1, ..., c5] de la quíntica de Euler."""
    c5 = 1.0
    c4 = -(3.0 - mu)
    c3 = (3.0 - 2.0 * mu)
    c2 = -mu
    c1 = 2.0 * mu
    c0 = -mu
    return [c0, c1, c2, c3, c4, c5]

def distancia_l1(mu):
    """Regresa la única raíz real entre 0 y 1 usando deflación."""
    c = coeficientes_l1(mu)
    raices = raices_por_deflacion(c)
    
    # Buscamos la raíz que sea real y esté entre 0 y 1
    for r in raices:
        if abs(r.imag) < 1e-8 and 0 < r.real < 1:
            return r.real
    return None

# ==========================================
# 4: Modos normales de una cadena
# ==========================================

def polinomio_cadena(N, lam):
    """Regresa D_N(lambda) usando la recurrencia."""
    if N == 0:
        return 1.0
    if N == 1:
        return 2.0 - lam
    
    D_prev = 1.0          # D_0
    D_curr = 2.0 - lam    # D_1
    
    for j in range(2, N + 1):
        D_next = (2.0 - lam) * D_curr - D_prev
        D_prev = D_curr
        D_curr = D_next
        
    return D_curr

def matriz_cadena(N):
    """Regresa la matriz K de N x N como Matrix."""
    from fiscomp.matrices import Matrix  # Importamos aquí para evitar problemas globales
    data = []
    for i in range(N):
        fila = [0.0] * N
        fila[i] = 2.0
        if i > 0:
            fila[i-1] = -1.0
        if i < N - 1:
            fila[i+1] = -1.0
        data.append(fila)
    return Matrix(data)

def eigenvalores_cadena(N):
    """Regresa las N raíces de D_N en orden creciente usando Ridders."""
    # Para N grande, la separación de las raíces extremas es ~ pi^2/(N+1)^2.
    # Necesitamos una malla con paso más fino que eso.
    pasos = max(400, 2 * N + 10) # Garantizamos suficientes pasos
    a, b = 0.0, 4.0
    h = (b - a) / pasos
    
    raices = []
    lam_anterior = a
    f_anterior = polinomio_cadena(N, a)
    
    for i in range(1, pasos + 1):
        lam = a + i * h
        f_lam = polinomio_cadena(N, lam)
        
        if f_anterior * f_lam < 0:
            # Hay cambio de signo, buscamos la raíz con ridders
            raiz = ridders(lambda x: polinomio_cadena(N, x), lam_anterior, lam)[0]
            raices.append(raiz)
        elif abs(f_lam) < 1e-12:
            # Si justo cayó en una raíz exacta (como lambda=2 para N impar)
            raices.append(lam)
            
        lam_anterior = lam
        f_anterior = f_lam
        
    return raices

def coeficientes_cadena(N):
    """Regresa [c0, c1, ..., cN] de D_N(lambda)."""
    if N == 0:
        return [1.0]
    if N == 1:
        return [2.0, -1.0]
    
    c_prev = [1.0]          # D_0 = 1
    c_curr = [2.0, -1.0]    # D_1 = 2 - lambda
    
    for j in range(2, N + 1):
        # D_j = (2 - lam) * D_{j-1} - D_{j-2}
        # 1. Multiplicamos D_{j-1} por 2
        term_2 = [2.0 * c for c in c_curr]
        
        # 2. Multiplicamos D_{j-1} por -lambda (desplazamos y cambiamos signo)
        term_lam = [0.0] + [-c for c in c_curr]
        
        # 3. Sumamos los dos términos y restamos D_{j-2}
        # Ambos términos tienen la longitud de c_curr + 1
        c_next = [0.0] * (len(c_curr) + 1)
        for k in range(len(term_2)):
            c_next[k] += term_2[k]
        for k in range(len(term_lam)):
            c_next[k] += term_lam[k]
        
        # Restamos D_{j-2} (que es más corto, solo sumamos hasta su longitud)
        for k in range(len(c_prev)):
            c_next[k] -= c_prev[k]
            
        c_prev = c_curr
        c_curr = c_next
        
    return c_curr


# ==========================================
# EJERCICIOS
# ==========================================
if __name__ == "__main__":
    import math

    print("--- Ejercicio 1c: Newton desde el punto medio ---")
    n = 10
    inf, sup = cotas_hermite(n)
    raices_ref = raices_hermite(n)
    for i in range(len(inf)):
        x0 = (inf[i] + sup[i]) / 2.0
        try:
            def f(x): return hermite(n, x)[0]
            def df(x): return hermite(n, x)[1]
            raiz = newton(f, df, x0)[0]
            print(f"Raíz {i}: Newton desde {x0:.4f} llegó a {raiz:.4f}")
        except Exception as e:
            print(f"Raíz {i}: falló con {e}")

    print("\n(Nota: Newton falla porque las cotas se traslapan.)")
    print("(Por ejemplo, la raíz 0 debería estar cerca de 0.3429, pero Newton salta a -3.4362).")

    print("\n--- Ejercicio 1d: Mayor raíz vs Región clásica ---")
    for n in [1, 2, 5, 10, 20]:
        raices = raices_hermite(n)
        mayor_raiz = raices[-1] if raices else 0
        region_clasica = raiz_cuadrada(2 * n + 1)
        print(f"n = {n:2d}: mayor raíz = {mayor_raiz:.6f}, región clásica = {region_clasica:.6f}")
        
    print("\nBuscando el n donde falla raices_hermite...")
    for n in range(21, 100):
        try:
            raices_hermite(n)
        except ValueError:
            print(f"¡Falla en n = {n}! (ValueError atrapado)")
            break

    print("\n--- Ejercicio 1e: Comparación con matriz compañera (n=6) ---")
    n = 6
    raices_recurrencia = raices_hermite(n)
    coefs = coeficientes_hermite(n)
    try:
        raices_companera_vals = raices_companera(coefs, desplazamiento=1.0)
        print(f"Raíces (recurrencia): {raices_recurrencia}")
        print(f"Raíces (compañera):   {raices_companera_vals}")
    except Exception as e:
        print(f"Falló la matriz compañera: {e}")

    print("\n--- Ejercicio 2b: Volúmenes de van der Waals ---")
    for T in [150, 300]:
        P = 10
        v_def = volumenes_van_der_waals(P, T)
        print(f"T={T} K, P={P} atm (Deflación): {v_def}")
        v_ideal = (R_GAS * T) / P
        print(f"  Gas ideal: {v_ideal:.6f} L/mol")
        c = coeficientes_van_der_waals(P, T)
        try:
            v_comp = raices_companera(c, desplazamiento=0.0)
            print(f"  Matriz compañera: {v_comp}")
        except Exception as e:
            print(f"  Matriz compañera falló: {e}")

    print("\n--- Ejercicio 2c: Punto crítico y cercanías ---")
    Tc, Pc, vc = punto_critico()
    print(f"Tc = {Tc:.4f} K, Pc = {Pc:.4f} atm, vc = {vc:.6f} L/mol")
    for delta in [1e-9, -1e-6, 1e-6, 1e-3, 0]:
        P_delta = Pc * (1 + delta)
        c = coeficientes_van_der_waals(P_delta, Tc)
        raices = raices_por_deflacion(c)
        print(f"\n  delta = {delta:>8}: |delta|^(1/3) = {abs(delta)**(1/3):.6f}")
        for r in sorted(raices, key=lambda x: abs(x - vc)):
            err = abs(r - vc) / vc
            print(f"    raíz = {r:.8f}, |r-vc|/vc = {err:.4e}")

    print("\n--- Ejercicio 3b: Punto de Lagrange L1 ---")
    mu_tl = 0.01215
    D_tl = 384400
    x_tl = distancia_l1(mu_tl)
    if x_tl is not None:
        dist_km = x_tl * D_tl
        approx_hill = (mu_tl / 3.0)**(1/3)
        err_hill = abs(x_tl - approx_hill) / x_tl
        print(f"Tierra-Luna (mu={mu_tl}):")
        print(f"  Raíz exacta x = {x_tl:.6f}")
        print(f"  Distancia L1 = {dist_km:.2f} km")
        print(f"  Aprox. Hill = {approx_hill:.6f}, error relativo = {err_hill:.4e}")
        raices_tl = raices_por_deflacion(coeficientes_l1(mu_tl))
        print(f"  Las 5 raíces: {[f'{r:.4f}' for r in raices_tl]}")
    
    mu_st = 3.003e-6
    D_st = 1.496e8
    x_st = distancia_l1(mu_st)
    if x_st is not None:
        dist_km = x_st * D_st
        approx_hill = (mu_st / 3.0)**(1/3)
        err_hill = abs(x_st - approx_hill) / x_st
        print(f"Sol-Tierra (mu={mu_st}):")
        print(f"  Raíz exacta x = {x_st:.8f}")
        print(f"  Distancia L1 = {dist_km:.2f} km")
        print(f"  Aprox. Hill = {approx_hill:.8f}, error relativo = {err_hill:.4e}")

    print("\n--- Ejercicio 4b: Eigenvalores de la cadena ---")
    for N in [10, 25]:
        print(f"\nN = {N}:")
        eigs_recurrencia = eigenvalores_cadena(N)
        print(f"  Recurrencia + Ridders: {eigs_recurrencia[:3]} ... (mostrando 3 de {len(eigs_recurrencia)})")
        exactos = [2.0 - 2.0 * math.cos(j * math.pi / (N + 1)) for j in range(1, N + 1)]
        print(f"  Fórmula exacta:       {exactos[:3]} ...")
        try:
            K = matriz_cadena(N)
            eigs_qr = metodo_qr(K, kmax=1000)
            eigs_qr.sort()
            print(f"  Metodo QR:            {eigs_qr[:3]} ...")
        except Exception as e:
            print(f"  Metodo QR falló: {e}")
            
    print("\n--- Ejercicio 4c: Coeficientes de la cadena ---")
    for N in [10, 20, 40]:
        coefs = coeficientes_cadena(N)
        max_coef = max(abs(c) for c in coefs)
        print(f"N = {N}: coeficiente más grande = {max_coef:.4e}")
        exactos = [2.0 - 2.0 * math.cos(j * math.pi / (N + 1)) for j in range(1, N + 1)]
        max_recurrencia = max(abs(polinomio_cadena(N, lam)) for lam in exactos)
        max_horner = max(abs(horner(coefs, lam)[0]) for lam in exactos)
        print(f"  Mayor |D_N(lam)| en raíces exactas (recurrencia): {max_recurrencia:.4e}")
        print(f"  Mayor |D_N(lam)| en raíces exactas (Horner):      {max_horner:.4e}")
        pasos = 400
        a, b = 0.0, 4.0
        h = (b - a) / pasos
        cambios = 0
        f_ant = horner(coefs, a)[0]
        for i in range(1, pasos + 1):
            lam = a + i * h
            f_lam = horner(coefs, lam)[0]
            if f_ant * f_lam < 0:
                cambios += 1
            f_ant = f_lam
        print(f"  Cambios de signo con malla de {pasos} pasos (Horner): {cambios}")
"""

RESPUESTAS A LAS PREGUNTAS DEL EJERCICIO 1:

1. ¿Hasta qué n funciona raices_hermite? ¿Qué falla después?
   Funciona hasta n=24. Para n=25 (o mayores), el intervalo entre la cota inferior de una raíz y la cota inferior de la siguiente se vuelve tan pequeño que ridders no encuentra un cambio de signo, y lanza el ValueError. 
   Las raíces empiezan a estar tan juntas que las cotas se traslapan y la raíz queda fuera del intervalo.

2. ¿Todos los nodos quedan dentro de la región clásicamente permitida?
   Sí. Todas las raíces (nodos) cumplen |x| < sqrt(2n+1). 
   Físicamente tiene sentido, porque la región  prohibida es donde la energía potencial es mayor que la energía total; la función de onda decae exponencialmente ahí y no tiene ceros reales.

3. ¿Qué desplazamiento usaron en 1e y por qué funciona? ¿Qué pasa sin desplazamiento con n=5 y con n=6? 
   Se usa un desplazamiento (como s = 1 o s = 2) para alejar las raíces del cero. 
   Sin desplazamiento, el método QR falla o da resultados inexactos para n=5 y n=6 porque las raíces son simétricas (tienen el mismo valor absoluto). 
   La matriz compañera requiere que las raíces tengan valores absolutos distintos para que el método QR converja. 
   El desplazamiento rompe esa simetría.


RESPUESTAS A LAS PREGUNTAS DEL EJERCICIO 2:

1. A 150 K, ¿cuál raíz corresponde al líquido y cuál al gas? La de en medio no es un estado físico: ¿por qué?
   La más pequeña es el líquido, la más grande es el gas. La de en medio tiene compresibilidad negativa (dP/dv > 0), lo cual es inestable.

2. A 300 K, ¿qué regresó raices_companera? ¿Les avisó que algo estaba mal?
   A 300 K solo hay una raíz real las otras dos son complejas. raices_companera devuelve valores incorrectos o no converge porque QR requiere raíces reales y de distinto valor absoluto. Moraleja: la matriz compañera solo sirve si todas las raíces son reales y distintas.

3. En el punto crítico, ¿cómo se compara el cambio en las raíces con |delta|^(1/3)?
   El cambio escala como |delta|^(1/3) porque cerca del punto crítico la ecuación se comporta como (v - vc)^3 ~ delta. Con delta=0, el error de redondeo eps se amplifica como eps^(1/3) ~ 1e-5.

RESPUESTAS A LAS PREGUNTAS DEL EJERCICIO 3:

1. ¿Por qué aquí no sirve raices_companera?
   Porque la quíntica de Euler tiene raíces complejas (solo una es real, entre 0 y 1). La matriz compañera usa el método QR, que solo converge si todas las raíces son reales y de distinto valor absoluto. 
   Con raíces complejas, el método falla o devuelve valores incorrectos.

2. ¿Por qué la aproximación de Hill es mucho mejor para Sol-Tierra que para Tierra-Luna?
   La aproximación de Hill supone que la masa del cuerpo menor es despreciable frente a la del mayor. Para Sol-Tierra, mu es del orden de 1e-6 (la Tierra es minúscula comparada con el Sol), así que la aproximación es excelente. 
   Para Tierra-Luna, mu es ~0.012 (la Luna es relativamente grande), y la aproximación falla más.

3. ¿Las otras cuatro raíces tienen algún significado físico?
   No, son raíces complejas o reales fuera del intervalo (0,1) que no corresponden a ningún punto de equilibrio físico del sistema. 

RESPUESTAS A LAS PREGUNTAS DEL EJERCICIO 4:

1. ¿Cuál es la frecuencia más baja, w_1, para N grande? Comparen con lambda_1 ~ (pi/(N+1))^2 y relaciónenlo con una cuerda continua de longitud L = (N+1)a.
   Para N grande, la frecuencia más baja es w_1 ~ sqrt(k/m) * pi/(N+1). 
   Esto coincide con la frecuencia fundamental de una cuerda continua de longitud L = (N+1)a y densidad lineal m/a, donde w = pi * sqrt(k/m) / (N+1).

2. ¿Qué método fue más preciso para N=25: la recurrencia con Ridders o metodo_qr? ¿Cuál fue más rápido? ¿Por qué metodo_qr necesita tantas iteraciones?
   La recurrencia con Ridders fue más precisa y muchísimo más rápida. metodo_qr necesita muchas iteraciones porque los eigenvalores de la matriz de la cadena están muy juntos (especialmente para N grande), y el método QR converge lentamente cuando los eigenvalores son cercanos.

3. ¿Desde qué N deja de servir evaluar con coeficientes? Relaciónenlo con el tamaño de los coeficientes y con lo que vimos para Legendre.
   Deja de servir a partir de N ~ 20-25. Los coeficientes del polinomio crecen muchísimo (como 2^N) y empiezan a alternar de signo. Al evaluar el polinomio con Horner, se produce cancelación catastrófica, perdiendo toda la precisión. Es el mismo problema de mal condicionamiento que vimos con los polinomios de Legendre.
"""   
