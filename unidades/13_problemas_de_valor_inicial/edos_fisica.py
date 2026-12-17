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

# ==========================================
# 2: El péndulo no lineal
# ==========================================

def f_pendulo(t, y):
    """y = (theta, omega) -> (omega, -sin(theta))"""
    theta, omega = y[0], y[1]
    return VectorND([omega, -math.sin(theta)])

def energia_pendulo(y):
    """E = omega^2/2 + 1 - cos(theta)"""
    theta, omega = y[0], y[1]
    return 0.5 * omega**2 + 1.0 - math.cos(theta)

def paso_verlet(f, t, y, h):
    """Un paso del método de Verlet de velocidades."""
    x, v = y[0], y[1]
    # Aceleración en t (componente 1 de f)
    a_vieja = f(t, y)[1]
    
    # Nueva posición
    x_nueva = x + h * v + 0.5 * h**2 * a_vieja
    
    # Aceleración en t+h, evaluada en (x_nueva, v) (la velocidad no importa)
    a_nueva = f(t + h, VectorND([x_nueva, v]))[1]
    
    # Nueva velocidad
    v_nueva = v + 0.5 * h * (a_vieja + a_nueva)
    
    return VectorND([x_nueva, v_nueva])

def periodo_numerico(theta0, h=0.01):
    """Regresa T/T0 para el péndulo soltado desde theta0 (en radianes)."""
    t_final = 20.0 * PI
    n = int(round(t_final / h)) + 1
    y0 = VectorND([theta0, 0.0])
    
    ts, ys = rk4(f_pendulo, 0.0, t_final, n, y0)
    thetas = [y[0] for y in ys]
    T = periodo(ts, thetas, nivel=0.0)
    return T / (2.0 * PI)

# ==========================================
# 3: Depredador y presa (Lotka-Volterra)
# ==========================================

def f_lotka_volterra(t, y, alfa, beta, gamma, delta):
    """y = (x, y) -> (dx/dt, dy/dt)."""
    x, y_pob = y[0], y[1]
    dx = alfa * x - beta * x * y_pob
    dy = delta * x * y_pob - gamma * y_pob
    return VectorND([dx, dy])

def cantidad_conservada(y, alfa, beta, gamma, delta):
    """V = delta*x - gamma*ln(x) + beta*y - alfa*ln(y)."""
    x, y_pob = y[0], y[1]
    return delta * x - gamma * ln(x) + beta * y_pob - alfa * ln(y_pob)


# ==========================================
# Ejercicios
# ==========================================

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

    print("\n--- Ejercicio 2a: Péndulo no lineal (energía) ---")
    theta0 = math.radians(60)
    y0 = VectorND([theta0, 0.0])
    E0 = energia_pendulo(y0)
    
    print(f"{'Método':>10} | {'t':>6} | {'(E - E0)/E0':>14}")
    for metodo, nombre in [(euler, "Euler"), (rk4, "RK4")]:
        for h in [0.1, 0.05]:
            for t_final in [10.0, 100.0, 1000.0]:
                n = int(t_final / h) + 1
                ts, ys = metodo(f_pendulo, 0.0, t_final, n, y0)
                E_final = energia_pendulo(ys[-1])
                err = (E_final - E0) / E0
                print(f"{nombre:>10} | {t_final:6.1f} | {err:14.6e}")
    
    # Verlet
    print("\n  Verlet:")
    for h in [0.1, 0.05]:
        for t_final in [10.0, 100.0, 1000.0]:
            n = int(t_final / h) + 1
            ts, ys = resolver_edo(paso_verlet, f_pendulo, 0.0, t_final, n, y0)
            E_final = energia_pendulo(ys[-1])
            err = (E_final - E0) / E0
            print(f"    h={h:.2f}, t={t_final:6.1f}: (E-E0)/E0 = {err:14.6e}")
    
    # Mínimo y máximo de (E - E0)/E0 para Verlet con h=0.1 y t=1000
    h = 0.1
    t_final = 1000.0
    n = int(t_final / h) + 1
    ts, ys = resolver_edo(paso_verlet, f_pendulo, 0.0, t_final, n, y0)
    errores = [(energia_pendulo(y) - E0) / E0 for y in ys]
    print(f"\n  Verlet con h=0.1, t=1000: min = {min(errores):.6e}, max = {max(errores):.6e}")

    print("\n--- Ejercicio 2b: Período contra amplitud ---")
    print(f"{'theta0':>8} | {'T/T0 numérico':>14} | {'T/T0 exacto (Prác. 6)':>22}")

    exactos = {
        10: 1.0019071881,
        60: 1.0731820071,
        90: 1.1803405990,
        120: 1.3728805006,
        150: 1.7622037295,
        170: 2.4393627090,
        179: 3.9010718082
    }
    for grados in [10, 60, 90, 120, 150, 170, 179]:
        theta0 = math.radians(grados)
        T_num = periodo_numerico(theta0, h=0.01)
        T_exacto = exactos[grados]
        print(f"{grados:8d} | {T_num:14.8f} | {T_exacto:22.8f}")

    print("\n--- Ejercicio 3: Lotka-Volterra ---")
    alfa, beta, gamma, delta = 1.0, 0.1, 1.5, 0.075
    x0, y0_pob = 10.0, 5.0
    y0_lv = VectorND([x0, y0_pob])
    V0 = cantidad_conservada(y0_lv, alfa, beta, gamma, delta)
    
    print(f"{'Método':>10} | {'h':>6} | {'(V-V0)/V0':>14} | {'min x':>10} | {'max x':>10}")
    for metodo, nombre, h_list in [(euler, "Euler", [0.01, 0.001]), (rk4, "RK4", [0.1, 0.01])]:
        for h in h_list:
            t_final = 50.0
            n = int(t_final / h) + 1
            def f(t, y):
                return f_lotka_volterra(t, y, alfa, beta, gamma, delta)
            ts, ys = metodo(f, 0.0, t_final, n, y0_lv)
            V_final = cantidad_conservada(ys[-1], alfa, beta, gamma, delta)
            err_V = (V_final - V0) / V0
            xs = [y[0] for y in ys]
            print(f"{nombre:>10} | {h:6.3f} | {err_V:14.6e} | {min(xs):10.4f} | {max(xs):10.4f}")
    
    # Euler h=0.1: primer tiempo en que alguna población <= 0
    print("\n  Euler h=0.1: primer tiempo con población <= 0:")
    h = 0.1
    t_final = 50.0
    n = int(t_final / h) + 1
    def f(t, y):
        return f_lotka_volterra(t, y, alfa, beta, gamma, delta)
    ts, ys = euler(f, 0.0, t_final, n, y0_lv)
    for t, y in zip(ts, ys):
        if y[0] <= 0 or y[1] <= 0:
            print(f"    t = {t:.2f}: x = {y[0]:.4f}, y = {y[1]:.4f}")
            break
    
    # Períodos con RK4 h=0.01 hasta t=60
    print("\n  Períodos con RK4 h=0.01 (nivel=20.0):")
    h = 0.01
    t_final = 60.0
    n = int(t_final / h) + 1
    condiciones = [(20.5, 10.0), (22.0, 10.0), (15.0, 8.0), (10.0, 5.0), (5.0, 3.0)]
    for x0_c, y0_c in condiciones:
        y0_c_lv = VectorND([x0_c, y0_c])
        def f(t, y):
            return f_lotka_volterra(t, y, alfa, beta, gamma, delta)
        ts, ys = rk4(f, 0.0, t_final, n, y0_c_lv)
        xs = [y[0] for y in ys]
        T = periodo(ts, xs, nivel=20.0)
        print(f"    (x0={x0_c:4.1f}, y0={y0_c:4.1f}): T = {T:.6f}")
    T_peq = 2.0 * PI / raiz_cuadrada(alfa * gamma)
    print(f"    Período de oscilaciones pequeñas: {T_peq:.6f}")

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

RESPUESTAS A LAS PREGUNTAS DEL EJERCICIO 2:

1. ¿Qué le pasa físicamente al péndulo con Euler y h = 0.1 cuando (E - E0)/E0 llega a 10 o a 100?
   (Pista: ¿cuánta energía hace falta para que dé la vuelta completa?)
   El péndulo gana energía artificialmente. Para dar la vuelta completa (rotar en lugar de oscilar) necesita una energía de 2 (en unidades donde E = omega^2/2 + 1 - cos(theta); el máximo de 1-cos(theta) es 2). 
   Si (E-E0)/E0 es 10 o 100, la energía es 11 o 101 veces la inicial, muchísimo mayor que 2, así que el péndulo gira y gira sin parar, aumentando cada vez más su velocidad. Euler explota.

2. Describan cómo cambia el error de la energía con el tiempo en cada método (crece sin límite, crece poco a poco, se queda acotado). RK4 tiene un error mucho menor que Verlet hasta t = 1000; con su tabla, y sin correrlo, estimen quién tendría el error menor con h = 0.1 a t = 10^5. ¿De qué orden en h es el error de la energía de cada método?
   - Euler: el error crece sin límite (linealmente con t, y además proporcional a h).
   - RK4: el error crece poco a poco (es O(h^4) por paso, pero se acumula con t; es decir, el error global es O(h^4)).
   - Verlet: el error se queda acotado (oscila alrededor de 0, no crece con t). Esto es porque Verlet es simpléctico y conserva una cantidad cercana a la energía (no exactamente la energía, pero sí el área en el espacio de fases).
   Para t = 10^5, Verlet tendría el error menor porque su error no crece con t (se queda acotado), mientras que RK4 crece linealmente con t. Aunque RK4 tiene un error por paso mucho menor (O(h^4) vs O(h^2)), a tiempos muy largos el crecimiento lineal de RK4 lo hace peor que Verlet.
   El error de la energía de Euler es O(h) (global) y el de Verlet es O(h^2) (local por paso, pero acotado globalmente).

3. ¿Por qué el período con 179° es el que peor coincide con la práctica 6?
   (Piensen qué pasa cerca de theta = 180°.)
   Porque cerca de 180° el péndulo tarda muchísimo en llegar al punto más alto, la energía está muy cerca de la energía de separación. El período diverge logarítmicamente cuando theta0 -> 180°.
   Con h = 0.01, el método de RK4 no puede resolver con precisión la región donde la velocidad es casi cero y el ángulo cambia muy lentamente, así que el período medido numéricamente tiene un error grande comparado con el valor exacto de la integral elíptica.

4. ¿Por qué no se puede usar paso_verlet con el oscilador amortiguado de 1b?
   Porque Verlet de velocidades supone que la aceleración depende solo de la posición y del tiempo, no de la velocidad. En el oscilador amortiguado, la aceleración tiene un término -gamma*v que depende de la velocidad. Verlet no puede manejar eso porque en el paso de la posición usa la aceleración en t y en t+h que evalúa en la nueva posición, pero con la velocidad vieja; si la aceleración dependiera de la velocidad, tendría que usar la velocidad nueva, que aún no conoce, y el método sería implícito.

RESPUESTAS A LAS PREGUNTAS DEL EJERCICIO 3:

1. ¿Qué hace Euler con las órbitas: se cierran, se abren hacia afuera o se cierran hacia adentro?
   ¿Cómo se ve eso en V y en el mínimo y el máximo de x?
   Euler hace que las órbitas se abran hacia afuera (espiral hacia afuera). La cantidad conservada V aumenta con el tiempo, y el mínimo y máximo de x crecen en cada ciclo. Esto es porque Euler es inestable para este sistema (es un método explícito de orden 1) y no conserva la energía.

2. Con Euler y h = 0.1, ¿qué pasaría si llamaran a cantidad_conservada después de que una población se vuelve negativa? ¿Tiene sentido físico una población negativa? ¿Puede la solución exacta llegar a x = 0?
   Si una población se vuelve negativa, cantidad_conservada fallaría porque ln(x) no está definido para x <= 0 (lanza ValueError). Físicamente, una población negativa no tiene sentido.
   La solución exacta nunca llega a x = 0 porque V incluye -gamma*ln(x), que tiende a +infinito cuando x -> 0. Como V es constante, x nunca puede ser 0.

3. ¿El período depende de la amplitud de la oscilación, como en el péndulo? ¿Por qué se mide con nivel=20.0 y no con nivel=0.0?
   Sí, el período depende de la amplitud (como en el péndulo). Se mide con nivel=20.0 porque x=20 es el punto de equilibrio (x* = gamma/delta = 20). Si se midiera con nivel=0.0, nunca habría cruces (porque x nunca llega a 0, como vimos en la pregunta 2).

4. Linealicen las ecuaciones alrededor del equilibrio (x=20+xi, y=10+eta) y demuestren que el período de las oscilaciones pequeñas es 2*pi/sqrt(alpha*gamma).
   Las ecuaciones linealizadas son:
     dxi/dt = -beta*y* eta = -0.1*10*eta = -eta
     deta/dt = delta*x* xi = 0.075*20*xi = 1.5*xi
   Es un sistema lineal con matriz A = [[0, -1], [1.5, 0]]. Los eigenvalores son lambda = +-i*sqrt(1.5*1) = +-i*sqrt(alpha*gamma). La frecuencia angular es omega = sqrt(alpha*gamma), así que el período es T = 2*pi/omega = 2*pi/sqrt(alpha*gamma).
"""
