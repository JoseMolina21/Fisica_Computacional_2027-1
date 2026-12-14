import math
from fiscomp.edos import euler, rk4, resolver_edo, euler_implicito
from fiscomp.vectores import VectorND
from fiscomp.funciones_especiales import PI, seno, coseno, exponencial, ln, raiz_cuadrada
from fiscomp.algebra_lineal import metodo_qr
from fiscomp.matrices import Matrix

# ==========================================
# EL PERÍODO
# ==========================================
def periodo(ts, xs, nivel=0.0):
    """Encuentra cruces hacia arriba y regresa el período promedio."""
    cruces = []
    for j in range(len(xs) - 1):
        if xs[j] < nivel <= xs[j+1]:
            t_cruce = ts[j] + (nivel - xs[j]) * (ts[j+1] - ts[j]) / (xs[j+1] - xs[j])
            cruces.append(t_cruce)
    if len(cruces) < 2:
        raise ValueError("Se necesitan al menos dos cruces")
    return (cruces[-1] - cruces[0]) / (len(cruces) - 1)

# ==========================================
# 1: Osciladores armónicos
# ==========================================

# --- 1a. Oscilador libre ---
def f_oscilador(t, y, omega):
    """y = (x, v) -> (v, -omega^2 x)"""
    x, v = y[0], y[1]
    return VectorND([v, -omega**2 * x])

def energia_oscilador(y, omega):
    """E = (v^2 + omega^2 x^2)/2"""
    x, v = y[0], y[1]
    return 0.5 * (v**2 + omega**2 * x**2)

# --- 1b. Oscilador amortiguado y forzado ---
def f_amortiguado(t, y, omega0, gamma, F0=0.0, omega=1.0):
    """x'' + gamma x' + omega0^2 x = F0 cos(omega t)"""
    x, v = y[0], y[1]
    return VectorND([v, -gamma * v - omega0**2 * x + F0 * math.cos(omega * t)])

def x_amortiguado_exacto(t, x0, v0, omega0, gamma):
    """Solución exacta para F0 = 0."""
    if gamma < 2 * omega0:
        omega_d = raiz_cuadrada(omega0**2 - gamma**2 / 4.0)
        B = (v0 + gamma * x0 / 2.0) / omega_d
        return exponencial(-gamma * t / 2.0) * (x0 * coseno(omega_d * t) + B * seno(omega_d * t))
    elif abs(gamma - 2 * omega0) < 1e-12:
        C = v0 + gamma * x0 / 2.0
        return exponencial(-gamma * t / 2.0) * (x0 + C * t)
    else:
        r1 = -gamma / 2.0 + raiz_cuadrada(gamma**2 / 4.0 - omega0**2)
        r2 = -gamma / 2.0 - raiz_cuadrada(gamma**2 / 4.0 - omega0**2)
        c1 = (v0 - r2 * x0) / (r1 - r2)
        c2 = (r1 * x0 - v0) / (r1 - r2)
        return c1 * exponencial(r1 * t) + c2 * exponencial(r2 * t)

def amplitud_teorica(omega0, gamma, F0, omega):
    return F0 / raiz_cuadrada((omega0**2 - omega**2)**2 + (gamma * omega)**2)

def amplitud_estacionaria(omega0, gamma, F0, omega, pasos_por_periodo=100):
    t_trans = 2.0 * ln(1e6) / gamma
    periodo_fuerza = 2.0 * PI / omega
    M = math.ceil(t_trans / periodo_fuerza)
    t_final = (M + 1) * periodo_fuerza
    
    n = (M + 1) * pasos_por_periodo + 1
    y0 = VectorND([0.0, 0.0])
    
    def f(t, y):
        return f_amortiguado(t, y, omega0, gamma, F0, omega)
    
    ts, ys = rk4(f, 0.0, t_final, n, y0)
    ultimos = ys[-(pasos_por_periodo + 1):]
    return max(abs(y[0]) for y in ultimos)

# --- 1c. Dos osciladores acoplados ---
def f_acoplados(t, y, omega0, kappa):
    x1, x2, v1, v2 = y[0], y[1], y[2], y[3]
    a1 = -omega0**2 * x1 - kappa * (x1 - x2)
    a2 = -omega0**2 * x2 - kappa * (x2 - x1)
    return VectorND([v1, v2, a1, a2])

if __name__ == "__main__":
    print("--- Ejercicio 1a: Oscilador libre (Euler vs RK4) ---")
    omega = 2.0
    x0, v0 = 1.0, 0.0
    y0 = VectorND([x0, v0])
    E0 = energia_oscilador(y0, omega)
    t_final = 10.0 * PI
    
    print(f"{'n':>6} | {'Error Euler':>12} | {'Error RK4':>12} | {'E_final/E0 Euler':>16} | {'E_final/E0 RK4':>16}")
    for n in [101, 201, 401, 801, 1601, 3201]:
        f = lambda t, y: f_oscilador(t, y, omega)
        ts_e, ys_e = euler(f, 0.0, t_final, n, y0)
        ts_r, ys_r = rk4(f, 0.0, t_final, n, y0)
        
        err_e = abs(ys_e[-1][0] - 1.0)
        err_r = abs(ys_r[-1][0] - 1.0)
        
        E_e = energia_oscilador(ys_e[-1], omega)
        E_r = energia_oscilador(ys_r[-1], omega)
        
        print(f"{n:6d} | {err_e:12.4e} | {err_r:12.4e} | {E_e/E0:16.6e} | {E_r/E0:16.6e}")
    
    n = 1601
    ts_r, ys_r = rk4(lambda t, y: f_oscilador(t, y, omega), 0.0, t_final, n, y0)
    xs = [y[0] for y in ys_r]
    T_medido = periodo(ts_r, xs, nivel=0.0)
    print(f"\nPeríodo medido con RK4 (n=1601): T = {T_medido:.8f} (teórico: {PI:.8f})")

    print("\n--- Ejercicio 1b: Oscilador amortiguado (RK4 vs solución exacta) ---")
    omega0 = 1.0
    x0, v0 = 1.0, 0.0
    h = 0.01
    t_final_b = 10.0
    
    print(f"{'gamma':>6} | {'Error máximo':>14}")
    for gamma in [0.5, 2.0, 5.0]:
        n = int(t_final_b / h) + 1
        y0_b = VectorND([x0, v0])
        
        def f(t, y):
            return f_amortiguado(t, y, omega0, gamma, F0=0.0)
        
        ts, ys = rk4(f, 0.0, t_final_b, n, y0_b)
        
        max_err = 0.0
        for t, y in zip(ts, ys):
            exacto = x_amortiguado_exacto(t, x0, v0, omega0, gamma)
            max_err = max(max_err, abs(y[0] - exacto))
        
        print(f"{gamma:6.1f} | {max_err:14.4e}")

    print("\n--- Ejercicio 1b: Curva de resonancia ---")
    omega0 = 1.0
    F0 = 1.0
    for gamma in [0.1, 0.5]:
        print(f"\n  gamma = {gamma}:")
        print(f"  {'omega':>6} | {'Amplitud numérica':>18} | {'Amplitud teórica':>18}")
        for omega in [0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.35, 1.4, 1.45, 1.5]:
            amp_num = amplitud_estacionaria(omega0, gamma, F0, omega)
            amp_teo = amplitud_teorica(omega0, gamma, F0, omega)
            print(f"  {omega:6.2f} | {amp_num:18.6f} | {amp_teo:18.6f}")

    print("\n--- Ejercicio 1b: Ancho del pico de resonancia ---")
    print(f"{'gamma':>6} | {'A(omega0 - gamma/2)':>20} | {'A(omega0 + gamma/2)':>20} | {'A_max':>10}")
    for gamma in [0.05, 0.1, 0.5]:
        omega_r = raiz_cuadrada(1.0 - gamma**2 / 2.0)
        A_max = amplitud_teorica(1.0, gamma, 1.0, omega_r)
        A_izq = amplitud_teorica(1.0, gamma, 1.0, 1.0 - gamma/2.0)
        A_der = amplitud_teorica(1.0, gamma, 1.0, 1.0 + gamma/2.0)
        print(f"{gamma:6.2f} | {A_izq/A_max:20.6f} | {A_der/A_max:20.6f} | {A_max:10.4f}")

    print("\n--- Ejercicio 1c: Dos osciladores acoplados ---")
    omega0 = 1.0
    kappa = 0.05
    h = 0.01
    t_final_c = 100.0
    
    print("\n  Modo en fase (x1 = x2 = 1):")
    y0_fase = VectorND([1.0, 1.0, 0.0, 0.0])
    def f_fase(t, y):
        return f_acoplados(t, y, omega0, kappa)
    n = int(t_final_c / h) + 1
    ts, ys = rk4(f_fase, 0.0, t_final_c, n, y0_fase)
    xs1 = [y[0] for y in ys]
    T_fase = periodo(ts, xs1, nivel=0.0)
    print(f"    Período medido: {T_fase:.6f} (teórico: {2*PI:.6f})")
    
    print("\n  Modo en contrafase (x1 = -x2 = 1):")
    y0_contra = VectorND([1.0, -1.0, 0.0, 0.0])
    def f_contra(t, y):
        return f_acoplados(t, y, omega0, kappa)
    ts, ys = rk4(f_contra, 0.0, t_final_c, n, y0_contra)
    xs1 = [y[0] for y in ys]
    T_contra = periodo(ts, xs1, nivel=0.0)
    omega_2 = raiz_cuadrada(omega0**2 + 2 * kappa)
    print(f"    Período medido: {T_contra:.6f} (teórico: {2*PI/omega_2:.6f})")
    
    print("\n  Pulsaciones (x1=1, x2=0):")
    y0_puls = VectorND([1.0, 0.0, 0.0, 0.0])
    def f_puls(t, y):
        return f_acoplados(t, y, omega0, kappa)
    t_final_p = 140.0
    n = int(t_final_p / h) + 1
    ts, ys = rk4(f_puls, 0.0, t_final_p, n, y0_puls)
    
    print(f"  {'t':>6} | {'E1':>10} | {'E2':>10}")
    for t_idx in range(0, int(t_final_p), 10):
        idx = int(t_idx / h)
        if idx < len(ys):
            y = ys[idx]
            E1 = 0.5 * (y[2]**2 + omega0**2 * y[0]**2)
            E2 = 0.5 * (y[3]**2 + omega0**2 * y[1]**2)
            print(f"  {t_idx:6.0f} | {E1:10.6f} | {E2:10.6f}")
    
    max_E2 = -1.0
    t_max_E2 = 0.0
    for idx in range(len(ts)):
        if ts[idx] <= 70.0:
            y = ys[idx]
            E2 = 0.5 * (y[3]**2 + omega0**2 * y[1]**2)
            if E2 > max_E2:
                max_E2 = E2
                t_max_E2 = ts[idx]
    omega_1 = omega0
    periodo_pulsacion = PI / (omega_2 - omega_1)
    print(f"\n  Tiempo de máxima E2: {t_max_E2:.4f} (teórico: {periodo_pulsacion:.4f})")
    
    print("\n  Eigenvalores de la matriz de acoplamiento:")
    M = Matrix([[omega0**2 + kappa, -kappa], [-kappa, omega0**2 + kappa]])
    eigs = metodo_qr(M, kmax=1000)
    eigs.sort()
    print(f"    Eigenvalores: {eigs}")
    print(f"    Frecuencias: {raiz_cuadrada(eigs[0]):.6f}, {raiz_cuadrada(eigs[1]):.6f}")
    print(f"    (teóricas: {omega_1:.6f}, {omega_2:.6f})") 

    """
RESPUESTAS A LAS PREGUNTAS DEL EJERCICIO 1:

1a. Según la tabla, ¿Euler hacia adelante es estable con el oscilador libre para algún h? ¿Qué mu le corresponde? ¿Y RK4?
    Euler hacia adelante es inestable para cualquier h > 0. La energía se multiplica por 1 + (omega*h)^2 en cada paso, que es > 1. Para el oscilador, mu = i*omega (imaginario puro), así que |1 + mu*h|^2 = 1 + (omega*h)^2 > 1 siempre.RK4 también es inestable (pierde energía), pero el factor de pérdida es mucho menor: 1 - (omega*h)^6/72 + (omega*h)^8/576. Al dividir h entre 2, la pérdida se reduce por un factor de 64 (porque es O(h^6)).

1b. ¿De qué orden es el error en x de cada método? ¿Por qué el error de Euler con n=101 es tan grande?
    Euler es O(h), RK4 es O(h^4). El error de Euler con n=101 es enorme porque h = 10pi/100 ≈ 0.314, y omega*h ≈ 0.628. El factor de crecimiento de energía por paso es 1 + 0.628^2 ≈ 1.39, y al elevarlo a 100 pasos da 1.39^100 ≈ 10^14.

1c. ¿Dónde está el máximo de la curva de resonancia? ¿Cómo cambian la altura y el ancho del pico con gamma? ¿Por qué el máximo no es exactamente 1/(gamma*sqrt(1-gamma^2/4))?
    El máximo está en omega_r = sqrt(omega0^2 - gamma^2/2). La altura máxima es 1/(gamma*sqrt(1 - gamma^2/4)), y el ancho (FWHM) es aproximadamente gamma.
    Para gamma = 0.1, la fórmula da A_max ≈ 10.0, pero la tabla numérica da un valor ligeramente menor porque la simulación mide el máximo en una malla discreta de frecuencias (no evalúa exactamente en omega_r).

1d. ¿Por qué en las pulsaciones la energía pasa de una masa a la otra? ¿Por qué E1 + E2 no se conserva exactamente?
    La solución exacta con (x1, x2) = (1, 0) es una combinación de los dos modos normales: x1 = (cos(omega1*t) + cos(omega2*t))/2, x2 = (cos(omega1*t) - cos(omega2*t))/2.
    La energía oscila entre las dos masas con frecuencia (omega2 - omega1)/2, que es el fenómeno de pulsaciones. E1 + E2 no se conserva exactamente porque el acoplamiento kappa introduce un término de energía potencial cruzada (kappa*(x1-x2)^2/2) que no está incluido en E1 + E2.
"""