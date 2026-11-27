# calibracion_pared.py  --  calibracion contra una pared plana (modo lidar)
#
# El robot empieza mirando de frente a una pared lisa (a ~0.5-1.5 m) y hace, solo:
#
#   centrar    pulsos cortos de giro hasta que izquierdo == derecho (mira a la pared de frente)
#   medir      quieto 1.5 s: distancias de referencia
#   giro       una vuelta entera, hasta volver a ver la pared con izquierdo == derecho
#   centrar    corrige lo que se haya pasado al frenar
#   avance     recto hacia la pared (corrigiendo con izquierdo - derecho) hasta 30 cm
#   retroceso  hacia atras el mismo tiempo, o hasta la distancia del principio
#
# El robot solo decide cuando cambiar de fase y como mover las ruedas (eso no puede esperar a la
# red). Las cuentas (grados/s, angulo de cada sensor, cm/s) las hace el backend con las muestras
# de cada fase: ver calibracionContraPared() en packages/shared/src/lidar.ts.
#
# El signo de "izquierdo - derecho": si es positivo, el robot esta girado a la IZQUIERDA de la
# perpendicular (su sensor izquierdo mira mas oblicuo, y ve la pared mas lejos), asi que hay que
# girar a la derecha. Girar a la derecha es (pwm, -pwm), igual que `barrer` con sentido 1.
#
# Sin imports de `machine`: se prueba en el PC con  python3 calibracion_pared.py

# Diferencia izquierdo-derecho que se da por "de frente". A 50 cm de la pared, 1 cm son ~0.5 grados.
TOLERANCIA_CENTRADO_CM = 3
CENTRAR_MAX_MS = 6000
MEDIR_MS = 1500
# La vuelta no puede acabar antes de esto: al empezar todavia se ve la pared de frente.
GIRO_MIN_MS = 1500
GIRO_MAX_MS = 30000
AVANCE_MAX_MS = 8000
# Se para a esta distancia de la pared (dos lecturas seguidas, como el avance de main.py).
PARED_CM = 30
# Correccion de rumbo al avanzar: PWM por cm de diferencia izquierdo-derecho, y su tope.
GANANCIA_RECTO = 3
CORRECCION_MAXIMA = 40
# Duracion de un pulso de centrado, por cm de diferencia, y sus limites. Si el robot no se mueve
# con los pulsos cortos (rozamiento), subir PULSO_MIN_MS.
PULSO_MS_POR_CM = 3
PULSO_MIN_MS = 15
PULSO_MAX_MS = 60


def mediana(valores):
    valores = sorted(v for v in valores if v is not None)
    return valores[len(valores) // 2] if valores else None


def acotar(v, tope):
    return max(-tope, min(tope, v))


class CalibracionPared:

    def __init__(self, pwm_giro, pwm_avance):
        self.pwm_giro = int(pwm_giro)
        self.pwm_avance = int(pwm_avance)
        self.fase = "centrar"
        self.tras_centrar = "medir"
        self.ref = None
        self.error = None
        self.t_avance = 0
        self._reiniciar_fase()

    def _reiniciar_fase(self):
        self.medidas = []
        self.bien = 0
        self.cerca = 0
        self.lejos = False
        self.dif_previa = None

    def _cambiar(self, fase):
        self.fase = fase
        self._reiniciar_fase()
        return fase

    def _fallar(self, motivo):
        self.error = motivo
        print("[pared]", motivo)
        return 0, 0, 0, "fin"

    def paso(self, d, t):
        # d: las tres distancias (None = sin eco). t: ms desde que empezo la fase.
        # Devuelve (rueda_izq, rueda_der, pulso_ms, siguiente). Con pulso_ms > 0 las ruedas se
        # mueven solo ese rato y se paran; siguiente es None, el nombre de la fase nueva o "fin".
        izq = d.get("izquierdo")
        cen = d.get("central")
        der = d.get("derecho")
        dif = None if izq is None or der is None else izq - der
        f = self.fase

        if f == "centrar":
            if t > CENTRAR_MAX_MS:
                # Mejor seguir algo torcido que quedarse aqui: el backend lo nota en las muestras.
                return 0, 0, 0, self._cambiar(self.tras_centrar)
            if dif is None:
                return 0, 0, 0, None
            if abs(dif) <= TOLERANCIA_CENTRADO_CM:
                self.bien += 1
                if self.bien >= 2:
                    return 0, 0, 0, self._cambiar(self.tras_centrar)
                return 0, 0, 0, None
            self.bien = 0
            s = 1 if dif > 0 else -1
            pulso = max(PULSO_MIN_MS, min(PULSO_MAX_MS, int(abs(dif) * PULSO_MS_POR_CM)))
            return self.pwm_giro * s, -self.pwm_giro * s, pulso, None

        if f == "medir":
            self.medidas.append((izq, cen, der))
            if t < MEDIR_MS:
                return 0, 0, 0, None
            ref = tuple(mediana([m[i] for m in self.medidas]) for i in range(3))
            if None in ref:
                return self._fallar("sin eco de la pared: acerca el robot (0.5-1.5 m) y ponlo de frente")
            self.ref = ref
            return self.pwm_giro, -self.pwm_giro, 0, self._cambiar("giro")

        if f == "giro":
            if t > GIRO_MAX_MS:
                return self._fallar("no volvio a ver la pared en una vuelta")
            rc = self.ref[1]
            # Primero tiene que dejar de ver la pared; si no, el "volver a verla" salta al empezar.
            if t > 500 and (cen is None or abs(cen - rc) > max(25, rc * 0.3)):
                self.lejos = True
            frente = cen is not None and abs(cen - rc) <= max(6, rc * 0.12)
            # Vuelta completa = izquierdo - derecho cruza de positivo a <= 0 otra vez delante de
            # la pared. Es el mismo criterio que el centrado del principio, asi que el tiempo de la
            # vuelta no depende de que los sensores esten montados simetricos.
            cruza = (self.lejos and t >= GIRO_MIN_MS and frente and dif is not None
                     and dif <= 0 and self.dif_previa is not None and self.dif_previa > 0)
            if dif is not None:
                self.dif_previa = dif
            if cruza:
                self.tras_centrar = "avance"
                return 0, 0, 0, self._cambiar("centrar")
            return self.pwm_giro, -self.pwm_giro, 0, None

        if f == "avance":
            self.cerca = self.cerca + 1 if cen is not None and cen <= PARED_CM else 0
            if self.cerca >= 2 or t > AVANCE_MAX_MS:
                self.t_avance = t
                return -self.pwm_avance, -self.pwm_avance, 0, self._cambiar("retroceso")
            corr = 0 if dif is None else int(acotar(GANANCIA_RECTO * dif, CORRECCION_MAXIMA))
            return self.pwm_avance + corr, self.pwm_avance - corr, 0, None

        if f == "retroceso":
            if t >= self.t_avance or (cen is not None and cen >= self.ref[1]):
                return 0, 0, 0, "fin"
            return -self.pwm_avance, -self.pwm_avance, 0, None

        return 0, 0, 0, "fin"


def demo():
    cal = CalibracionPared(100, 120)
    frente = {"izquierdo": 72, "central": 50, "derecho": 72}

    # Girado a la izquierda (izquierdo ve mas lejos): pulso hacia la derecha.
    izq, der, pulso, sig = cal.paso({"izquierdo": 80, "central": 51, "derecho": 66}, 0)
    assert izq > 0 > der and pulso > 0 and sig is None, (izq, der, pulso, sig)
    # De frente dos veces seguidas: a medir.
    cal.paso(frente, 100)
    assert cal.paso(frente, 200)[3] == "medir"

    # Medir 1.5 s y arrancar el giro hacia la derecha.
    for t in range(0, 1500, 100):
        assert cal.paso(frente, t)[3] is None
    izq, der, _, sig = cal.paso(frente, 1500)
    assert sig == "giro" and izq > 0 > der

    # Al empezar el giro todavia ve la pared: no puede darse por acabada la vuelta.
    assert cal.paso({"izquierdo": 74, "central": 50, "derecho": 70}, 100)[3] is None
    assert cal.paso({"izquierdo": 71, "central": 50, "derecho": 73}, 200)[3] is None
    # Deja de verla, y vuelve: cruce de izquierdo - derecho de + a - => vuelta completa.
    cal.paso({"izquierdo": 200, "central": None, "derecho": 150}, 2000)
    assert cal.paso({"izquierdo": 76, "central": 52, "derecho": 70}, 5000)[3] is None
    assert cal.paso({"izquierdo": 71, "central": 50, "derecho": 73}, 5100)[3] == "centrar"
    cal.paso(frente, 0)
    assert cal.paso(frente, 100)[3] == "avance"

    # Avance recto, corrigiendo hacia la derecha si va torcido a la izquierda.
    izq, der, _, _ = cal.paso({"izquierdo": 60, "central": 40, "derecho": 56}, 100)
    assert izq > 120 > der, (izq, der)
    cal.paso({"izquierdo": 40, "central": 29, "derecho": 40}, 1900)
    izq, der, _, sig = cal.paso({"izquierdo": 40, "central": 28, "derecho": 40}, 2000)
    assert sig == "retroceso" and izq < 0 and der < 0
    # Retrocede el mismo tiempo, y se acaba.
    assert cal.paso({"izquierdo": 50, "central": 35, "derecho": 50}, 1000)[3] is None
    assert cal.paso({"izquierdo": 60, "central": 45, "derecho": 60}, 2000)[3] == "fin"
    assert cal.error is None

    # Sin eco de la pared al medir: falla con motivo, no se pone a girar a ciegas.
    cal = CalibracionPared(100, 120)
    cal.paso(frente, 0)
    cal.paso(frente, 100)
    sig = None
    for t in range(0, 1600, 100):
        sig = cal.paso({"izquierdo": None, "central": None, "derecho": None}, t)[3]
    assert sig == "fin" and cal.error

    print("ok: la calibracion contra la pared se comporta")


if __name__ == "__main__":
    demo()
