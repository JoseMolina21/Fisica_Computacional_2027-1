import math
from fiscomp.integrales import trapecio, adaptativa, gauss_legendre
from fiscomp.funciones_especiales import PI, seno, coseno, exponencial, ln, raiz_cuadrada
from fiscomp.integrales import trapecio, adaptativa, gauss_legendre, gauss_legendre_parametros

# ==========================================
# CLASE PARA CONTAR EVALUACIONES
# ==========================================
class ContarEvaluaciones:
    def __init__(self, funcion):
        self.funcion = funcion
        self.evaluaciones = 0

    def __call__(self, x):
        self.evaluaciones += 1
        return self.funcion(x)

# ==========================================
#  1: Período del péndulo
# ==========================================

def punto_medio(f, a, b, n):
    """Regla del punto medio compuesta."""
    if n < 2:
        raise ValueError("n debe ser al menos 2")
    h = (b - a) / (n - 1)
    suma = 0.0
    for i in range(n - 1):
        suma += f(a + (i + 0.5) * h)
    return h * suma

def trapecio_adaptativo(f, a, b, kmax=20, tol=1e-12):
    """Integración adaptativa del trapecio sin desperdiciar evaluaciones."""
    n = 3
    h = (b - a) / (n - 1)
    suma = f(a) + f(b) + 2.0 * f(a + h)
    I_actual = (h / 2.0) * suma

    for k in range(kmax):
        n_nuevo = 2 * n - 1
        h_nuevo = (b - a) / (n_nuevo - 1)
        
        suma_nuevos = 0.0
        # Evaluamos solo en los nuevos puntos (índices impares)
        for i in range(1, n_nuevo - 1, 2):
            suma_nuevos += f(a + i * h_nuevo)
            
        I_nuevo = 0.5 * I_actual + h_nuevo * suma_nuevos
        
        # Error estimado con denominador 3 para trapecio
        error = abs(I_nuevo - I_actual) / (3.0 * abs(I_nuevo))
        
        if error < tol:
            return I_nuevo, n_nuevo
            
        I_actual = I_nuevo
        n = n_nuevo
        
    return None, n

def periodo_pendulo(theta0, n=20):
    """Regresa T/T0 usando la integral elíptica K(A) y Gauss-Legendre."""
    A = seno(theta0 / 2.0)
    def integrando(phi):
        return 1.0 / raiz_cuadrada(1.0 - A**2 * seno(phi)**2)
    K = gauss_legendre(integrando, 0.0, PI / 2.0, n)
    return (2.0 / PI) * K

def periodo_directo(theta0, n):
    """Calcula T/T0 usando la integral directa y el punto medio."""
    def integrando(theta):
        if abs(theta - theta0) < 1e-15:
            return 0.0
        return 1.0 / raiz_cuadrada(coseno(theta) - coseno(theta0))
    integral = punto_medio(integrando, 0.0, theta0, n)
    return (raiz_cuadrada(2.0) / PI) * integral

# ==========================================
# 2: Capacidad calorífica de Debye
# ==========================================

def integrando_debye(x):
    """Integrando de Debye reescrito para evitar 0/0 y overflow."""
    if x < 1e-8:
        return 0.0
    # Usamos math.exp para evitar el overflow de fiscomp.exponencial
    e_menos_x = math.exp(-x)
    return (x**4 * e_menos_x) / (1.0 - e_menos_x)**2

def integral_debye_infinita(n):
    """Calcula la integral de Debye en [0, infinito] con cambio u=1/(1+x)."""
    def integrando_u(u):
        if u == 0.0:
            return 0.0  # límite cuando x->infinito
        x = (1.0 - u) / u
        return integrando_debye(x) / (u**2)
    
    # u va de 0 a 1 (el orden no importa para la integral)
    return gauss_legendre(integrando_u, 0.0, 1.0, n) 

def capacidad_debye(t, n=40):
    """Regresa C_V / (3 N k_B) para una temperatura reducida t = T/Theta_D."""
    if t == 0:
        return 0.0
    limite = 1.0 / t
    
    # Integral de 0 a 1/t
    integral = gauss_legendre(integrando_debye, 0.0, limite, n)
    
    return 3.0 * (t**3) * integral

# ==========================================
# 3: Potencial de una placa cargada
# ==========================================

def gauss_legendre_2d(f, a, b, c, d, n):
    """Integra f(x, y) en [a,b] x [c,d] con n puntos de Gauss-Legendre en cada variable."""
    # Nodos y pesos para el intervalo [-1, 1]
    nodos, pesos = gauss_legendre_parametros(n)  # Necesitamos importar esto o usar la función de fiscomp
    
    # Centro y mitad para x
    centro_x = 0.5 * (b + a)
    mitad_x = 0.5 * (b - a)
    # Centro y mitad para y
    centro_y = 0.5 * (d + c)
    mitad_y = 0.5 * (d - c)
    
    suma = 0.0
    for i in range(n):
        x = centro_x + mitad_x * nodos[i]
        for j in range(n):
            y = centro_y + mitad_y * nodos[j]
            suma += pesos[i] * pesos[j] * f(x, y)
            
    return mitad_x * mitad_y * suma

def potencial_placa(z, n=20):
    """Regresa V(z)/(k*sigma) para una placa cuadrada [-1,1] x [-1,1]."""
    if z == 0.0:
        # En z=0 el integrando es singular en (0,0), pero la integral existe.
        # Para este caso, mejor usar coordenadas polares (ver más abajo).
        # Pero si nos piden evaluar con esta función, usamos un valor muy pequeño.
        z = 1e-12  # Evitamos división por cero
        
    def integrando(x, y):
        return 1.0 / raiz_cuadrada(x**2 + y**2 + z**2)
    
    return gauss_legendre_2d(integrando, -1.0, 1.0, -1.0, 1.0, n)

def potencial_placa_centro(n):
    """Calcula V(0)/(k*sigma) en coordenadas polares."""
    # Por simetría, la placa son 8 triángulos iguales con 0 <= theta <= pi/4
    # y 0 <= r <= 1/cos(theta)
    # La integral en polares es: 8 * integral_0^{pi/4} integral_0^{1/cos(theta)} (r / sqrt(r^2)) dr dtheta
    # Pero r / sqrt(r^2) = 1 (para r > 0), así que la integral en r es simplemente 1/cos(theta).
    # Entonces: 8 * integral_0^{pi/4} (1/cos(theta)) dtheta = 8 * ln(1 + sqrt(2))
    
    def integrando_theta(theta):
        # Límite superior en r: 1/cos(theta)
        # La integral en r de r/sqrt(r^2) = 1 es simplemente 1/cos(theta)
        return 1.0 / coseno(theta)
    
    integral_theta = gauss_legendre(integrando_theta, 0.0, PI/4.0, n)
    return 8.0 * integral_theta

# ==========================================
# Ejercicios
# ==========================================
if __name__ == "__main__":
    print("--- Ejercicio 1a: Comparación de errores (Punto medio vs Trapecio) ---")
    f_varilla = lambda x: 1.0 / raiz_cuadrada(x**2 + 1.0)
    exacta_varilla = ln(1.0 + raiz_cuadrada(2.0))
    
    for n in [11, 51, 101]:
        pm = punto_medio(f_varilla, 0.0, 1.0, n)
        tr = trapecio(f_varilla, 0.0, 1.0, n)
        err_pm = abs(pm - exacta_varilla)
        err_tr = abs(tr - exacta_varilla)
        print(f"n={n:3d}: Error PM = {err_pm:.4e}, Error Trapecio = {err_tr:.4e}, Cociente = {err_tr/err_pm:.4f}")

    print("\n--- Ejercicio 1b: Trapecio adaptativo vs Adaptativa estándar ---")
    print("Potencial de la varilla:")
    cont_std = ContarEvaluaciones(f_varilla)
    val_std, n_std = adaptativa(cont_std, 0.0, 1.0, trapecio, tol=1e-12)
    print(f"  adaptativa estándar: valor={val_std:.8f}, n={n_std}, evaluaciones={cont_std.evaluaciones}")
    
    cont_opt = ContarEvaluaciones(f_varilla)
    val_opt, n_opt = trapecio_adaptativo(cont_opt, 0.0, 1.0, tol=1e-12)
    print(f"  trapecio_adaptativo: valor={val_opt:.8f}, n={n_opt}, evaluaciones={cont_opt.evaluaciones}")

    # Integral K(A) para theta0=30 grados
    theta0 = math.radians(30)
    A = seno(theta0 / 2.0)
    def integrando_K(phi):
        return 1.0 / raiz_cuadrada(1.0 - A**2 * seno(phi)**2)
    
    print("\nK(sin 30°):")
    cont_std_K = ContarEvaluaciones(integrando_K)
    val_std_K, n_std_K = adaptativa(cont_std_K, 0.0, PI/2.0, trapecio, tol=1e-12)
    print(f"  adaptativa estándar: valor={val_std_K:.8f}, n={n_std_K}, evaluaciones={cont_std_K.evaluaciones}")
    
    cont_opt_K = ContarEvaluaciones(integrando_K)
    val_opt_K, n_opt_K = trapecio_adaptativo(cont_opt_K, 0.0, PI/2.0, tol=1e-12)
    print(f"  trapecio_adaptativo: valor={val_opt_K:.8f}, n={n_opt_K}, evaluaciones={cont_opt_K.evaluaciones}")

    print("\n--- Ejercicio 1c: Período del péndulo ---")
    grados = [10, 30, 60, 90, 120, 150, 170, 179]
    print(f"{'Theta0':>8} | {'n=10':>10} | {'n=40':>10} | {'Aprox Pequeña':>15}")
    for g in grados:
        rad = math.radians(g)
        t10 = periodo_pendulo(rad, n=10)
        t40 = periodo_pendulo(rad, n=40)
        aprox = 1.0 + rad**2 / 16.0 + 11.0 * rad**4 / 3072.0
        print(f"{g:8d} | {t10:10.6f} | {t40:10.6f} | {aprox:15.6f}")

    print("\n--- Ejercicio 1d: Período directo y orden de convergencia ---")
    theta0 = math.radians(60)
    ref = periodo_pendulo(theta0, n=40)
    print(f"Referencia (n=40 Gauss): {ref:.8f}")
    errores = []
    for n in [11, 101, 1001, 10001, 100001]:
        val = periodo_directo(theta0, n)
        err = abs(val - ref)
        errores.append(err)
        print(f"n={n:6d}: T/T0 = {val:.8f}, error = {err:.4e}")
    
    print("\nÓrdenes de convergencia (log(err_i/err_{i+1}) / log(10)):")
    for i in range(len(errores)-1):
        orden = math.log(errores[i]/errores[i+1]) / math.log(10)
        n1 = 11 if i == 0 else 10**i * 11
        n2 = 10**(i+1) * 11 if i > 0 else 101
        print(f"  entre n={n1} y n={n2}: {orden:.2f}")
    
    print("\n--- Ejercicio 2a: Prueba del integrando de Debye ---")
    for x in [0.0, 1e-8, 1.0, 800.0]:
        try:
            val = integrando_debye(x)
            print(f"  integrando_debye({x}) = {val:.6e}")
        except Exception as e:
            print(f"  integrando_debye({x}) falló: {e}")

    print("\n--- Ejercicio 2b: Integral de Debye infinita ---")
    exacto_debye = 4.0 * PI**4 / 15.0
    print(f"Valor exacto: {exacto_debye:.12f}")
    for n in [10, 20, 40, 80]:
        val = integral_debye_infinita(n)
        err = abs(val - exacto_debye)
        print(f"n={n:3d}: integral = {val:.12f}, error = {err:.4e}")

    print("\n--- Ejercicio 2c: Capacidad calorífica de Debye ---")
    print(f"{'t':>6} | {'n=20':>10} | {'n=80':>10} | {'Ley t^3':>10}")
    for t in [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 3.0]:
        c20 = capacidad_debye(t, n=20)
        c80 = capacidad_debye(t, n=80)
        ley_t3 = (4.0 * PI**4 / 5.0) * (t**3)
        print(f"{t:6.2f} | {c20:10.6f} | {c80:10.6f} | {ley_t3:10.6f}")
    
    print("\nPara t=0.01, comparación con integral infinita:")
    c_inf = capacidad_debye(0.01, n=40)
    inf_exacta = integral_debye_infinita(40)
    # C_V ~ 3 * t^3 * (4 pi^4 / 15) = (4 pi^4 / 5) t^3
    print(f"  capacidad_debye(0.01, n=40) = {c_inf:.8f}")
    print(f"  3 * t^3 * integral_infinita = {3 * (0.01**3) * inf_exacta:.8f}")

    print("\n--- Ejercicio 3a: Potencial de la placa (Gauss-Legendre 2D) ---")
    # Prueba con un polinomio para verificar que gauss_legendre_2d funciona
    def polinomio(x, y):
        return x**2 * y**3
    # La integral exacta de x^2 * y^3 en [-1,1]x[-1,1] es (2/3)*(0) = 0
    print(f"Integral de x^2*y^3 en [-1,1]x[-1,1] = {gauss_legendre_2d(polinomio, -1, 1, -1, 1, 10):.6e}")

    print("\n--- Ejercicio 3b: Comportamiento asintótico para z grande ---")
    print(f"{'z':>10} | {'V(z)':>12} | {'4/z':>12} | {'z^3(V - 4/z)':>15}")
    for z in [0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 100.0, 1e4, 1e5, 1e6]:
        V = potencial_placa(z, n=20)
        cuatro_z = 4.0 / z
        C_z3 = (z**3) * (V - cuatro_z)
        print(f"{z:10.1e} | {V:12.6e} | {cuatro_z:12.6e} | {C_z3:15.6e}")

    print("\n--- Ejercicio 3c: Potencial en el centro (z=0) ---")
    exacto_centro = 8.0 * ln(1.0 + raiz_cuadrada(2.0))
    print(f"Valor exacto: {exacto_centro:.12f}")
    
    print("\n  Potencial en cartesianas (con z muy chico):")
    for n in [4, 5, 8, 16, 32, 64]:
        try:
            V = potencial_placa(0.0, n=n)
            err = abs(V - exacto_centro)
            print(f"    n={n:2d}: V = {V:.12f}, error = {err:.4e}")
        except Exception as e:
            print(f"    n={n:2d}: falló con {e}")
            
    print("\n  Potencial en polares (potencial_placa_centro):")
    for n in [4, 5, 8, 16, 32, 64]:
        V = potencial_placa_centro(n)
        err = abs(V - exacto_centro)
        print(f"    n={n:2d}: V = {V:.12f}, error = {err:.4e}")

"""
PREGUNTAS DEL EJERCICIO 1:

1. ¿Cuánto vale el cociente de los errores del trapecio y del punto medio? 
   ¿Qué regla sale de combinarlos?
   El cociente es 2.0. El error del trapecio es el doble que el del punto medio (ambos son O(h^2)). Si combinamos linealmente las dos reglas (2*PuntoMedio - Trapecio o algo similar), el término de error h^2 se cancela, dando lugar a la regla de Simpson, que es O(h^4).

2. ¿Cuántas evaluaciones se ahorran con trapecio_adaptativo? ¿Por qué para K el trapecio necesita tan pocos puntos?
   Se ahorran exactamente la mitad de las evaluaciones (de ~2N a N). Para K, el trapecio necesita pocos puntos porque el integrando es una función periódica y suave (sin singularidades) en el intervalo [0, pi/2], y además es simétrico alrededor de pi/4. El trapecio converge exponencialmente para funciones periódicas suaves (como dice la sección de funciones periódicas de las notas).

3. ¿Hasta qué amplitud sirve la aproximación de oscilaciones pequeñas? ¿Qué pasa cuando theta0 -> 180?
   Sirve hasta ~30° (error < 1%). Para amplitudes mayores, el error crece rápidamente. Cuando theta0 -> 180°, el péndulo tarda infinito en llegar al punto más alto, y el período diverge. La integral elíptica K(A) tiene una singularidad en A=1 (theta0=180°). Para 179°, n=10 y n=40 no coinciden porque el integrando se vuelve muy picudo cerca de pi/2 y Gauss-Legendre necesita más puntos para capturar esa singularidad.

4. ¿Por qué no se puede usar trapecio en 1d? ¿De qué orden es el error del punto medio en 1d, y por qué es tan malo? ¿Qué hace el cambio de variable con la singularidad?
   No se puede usar trapecio directamente porque el integrando tiene una singularidad en theta = theta0 y se va a infinito. 
   El punto medio en 1d tiene error O(h^0.5) = O(1/sqrt(N)), que es malísimo (convergencia muy lenta). 
   El cambio de variable sin(theta/2) = A sin(phi) elimina la singularidad: transforma la integral en una que es suave en todo el intervalo [0, pi/2], y entonces Gauss-Legendre converge rapidísimo.

PREGUNTAS DEL EJERCICIO 2:

1. ¿Qué problemas tenía la fórmula original en 2a, y cómo los resolvieron?
   La fórmula original f(x) = x^4 e^x / (e^x - 1)^2 tiene dos problemas:
   - En x=0, da 0/0 (indefinido).
   - Para x grande (como 800), e^x explota y causa un OverflowError en la computadora.
   Lo resolvimos multiplicando arriba y abajo por e^{-2x}, lo que da f(x) = x^4 e^{-x} / (1 - e^{-x})^2. Esto evita el overflow porque e^{-x} tiende a 0 para x grande. Y para x=0, definimos el límite como 0 (porque x^4 se va más rápido a cero que lo que el denominador se hace pequeño).

2. ¿A qué tiende C_V a temperatura alta? ¿Hasta qué t sirve la ley t^3 (con un error menor al 1 %)? Expliquen por qué, con t chica, se puede cambiar 1/t por infinito en el límite superior, y estimen el error.
   A temperatura alta (t grande), C_V tiende a 3Nk_B (el valor clásico de Dulong-Petit). La ley t^3 (C_V ~ (4π^4/5) t^3) sirve hasta t ~ 0.05 (error < 1%). Para t chica, el límite superior 1/t es muy grande, y el integrando decae exponencialmente para x grande, así que la integral de 0 a 1/t es prácticamente igual a la integral de 0 a infinito. El error que se comete es del orden de e^{-1/t}, que es despreciable para t < 0.1.

3. Con t=0.01 y n=20, ¿por qué capacidad_debye es menos precisa que integral_debye_infinita con los mismos puntos?
   Porque en capacidad_debye, el intervalo de integración es [0, 100], que es muy grande. Los nodos de Gauss-Legendre se distribuyen en todo ese intervalo, pero el integrando es apreciable solo en una región pequeña cerca de x=0 (para x > 10, ya es casi cero). Con n=20, hay muy pocos nodos en la región donde el integrando es significativo, así que la integral se calcula mal. En cambio, integral_debye_infinita usa el cambio de variable u=1/(1+x), que concentra los nodos cerca de x=0 (donde está la contribución principal), por lo que es mucho más precisa.


PREGUNTAS DEL EJERCICIO 3:

1. ¿Cuánto vale C? ¿Por qué z^3(V - 4/z) se aleja de C para z muy grande?
   C = -4/3. Para z muy grande, V se acerca a 4/z, así que V - 4/z se vuelve cada vez más pequeño. Al multiplicarlo por z^3, el resultado debería tender a C. Sin embargo, para z muy grande (como 10^6), la diferencia V - 4/z es del orden de la precisión de la máquina (epsilon), y al multiplicarla por z^3 (que es enorme) se amplifica el error de redondeo, es el mismo problema de cancelación catastrófica de la unidad 06.

2. ¿Qué pasa con potencial_placa(0.0, n) cuando n es impar, y por qué no pasa cuando n es par? ¿Cómo baja el error con n en coordenadas cartesianas?
   Cuando n es impar, los nodos de Gauss-Legendre incluyen el cero (por simetría), y como el integrando tiene una singularidad en (0,0), se evalúa justo en el punto donde se va a infinito, lo que da un error enorme o indefinido. 
   Cuando n es par, el cero no es un nodo, así que se evita la singularidad. El error en cartesianas baja muy lentamente porque la singularidad no se elimina, solo se "esquiva".

3. ¿Por qué en coordenadas polares el integrando deja de ser singular? 
   ¿Qué integral en theta queda, y por qué da ln(1+sqrt(2))?
   En polares, el elemento de área es r dr dtheta. El integrando original es 1/r, así que la integral en r es simplemente 1 (porque r/r = 1). 
   La singularidad se cancela con el jacobiano y la integral que queda es integral de 1/cos(theta) dtheta desde 0 hasta pi/4, que es ln(sec(theta) + tan(theta)) evaluada en pi/4, lo que da ln(1 + sqrt(2)). 
   Multiplicado por 8 (por la simetría de los 8 triángulos) da el resultado final.
"""