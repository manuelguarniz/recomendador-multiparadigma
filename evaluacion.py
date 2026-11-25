"""
Evaluación del sistema: ejecuta perfiles de usuario de ejemplo varias veces y
muestra qué se recomendó y cuánto tardó cada etapa (promedio en milisegundos).

Uso:  python evaluacion.py            (30 repeticiones por escenario)
      python evaluacion.py --rep 100
"""
import argparse
import statistics

from recomendador.controller import RecomendadorController

BASE = {
    "nombre": "Evaluacion", "edad": 20,
    "presupuesto": 3, "uso": "estudios", "prioridad": "equilibrio", "nivel_tecnico": 2,
    "carga": "ligera", "portabilidad": 2, "bateria": 3, "almacenamiento": 2, "anios_uso": 2,
    "pantalla": "indiferente", "so": "indiferente",
    "virtualizacion": "no", "cpu_gama": "indiferente", "ram_min": 8, "peso_max": "indiferente",
    "horas_bateria": "corta", "gpu": "integrada",
    "fluidez": "estandar", "streaming": "no", "multitarea": "pocas", "desarrollo": "web",
    "software_ingenieria": "calculo", "edicion": "fotos", "ia_local": "no", "calidad_pantalla": "normal",
    "clases_virtuales": "no", "uso_compartido": "no",
}

ESCENARIOS = {
    "Niño de 10 años, colegio": dict(edad=10, uso="estudios", presupuesto=2, portabilidad=3, almacenamiento=1),
    "Gamer, S/5000-7000": dict(edad=22, uso="gaming", juegos=2, presupuesto=4, prioridad="rendimiento", so="WINDOWS"),
    "Universitario móvil": dict(uso="estudios", portabilidad=3, bateria=4, presupuesto=3),
    "Adulto mayor, < S/2000": dict(edad=68, uso="multimedia", nivel_tecnico=1, presupuesto=1, prioridad="valor"),
    "Diseñador con macOS": dict(edad=30, uso="diseno", so="MACOS", presupuesto=5),
    "Ingeniero CAD": dict(edad=35, uso="ingenieria", presupuesto=5, anios_uso=3, cpu_gama="alta", gpu="dedicada"),
    "Ing. de Sistemas, Windows": dict(edad=21, uso="programacion", presupuesto=4, virtualizacion="ocasional",
                                      ram_min=16, so="WINDOWS"),
    "Ing. de Sistemas, macOS": dict(edad=21, uso="programacion", presupuesto=5, virtualizacion="ocasional",
                                    ram_min=16, so="MACOS"),
    "Programador sin Apple": dict(edad=28, uso="programacion", presupuesto=4, marcas_excluidas=["Apple"]),
    "Gamer, < S/2000": dict(edad=22, uso="gaming", juegos=2, presupuesto=1, so="WINDOWS"),
}
ETAPAS = ("wizard_validacion", "funcional_filtrado", "logico_inferencia", "funcional_ranking", "total")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rep", type=int, default=30)
    args = parser.parse_args()

    controlador = RecomendadorController()
    print(f"| Escenario | Rama | Preguntas | Perfil | Modo | Aptas / candidatas | Mejor match | Puntaje | "
          f"{' | '.join(e + ' (ms)' for e in ETAPAS)} |")
    print("|" + "---|" * (8 + len(ETAPAS)))

    for nombre, cambios in ESCENARIOS.items():
        datos = {k: (v if isinstance(v, list) else str(v)) for k, v in {**BASE, **cambios}.items()}
        corridas = [controlador.procesar(datos) for _ in range(args.rep)]
        r = corridas[-1]
        promedios = [statistics.mean(c.tiempos_ms[e] for c in corridas) for e in ETAPAS]
        top = r.recomendaciones[0] if r.recomendaciones else None
        print(f"| {nombre} | {r.preferencias.rama} | {len(r.preferencias.respondidas)} | "
              f"{r.inferencia.perfil_principal} | {r.modo} | "
              f"{len(r.inferencia.aptas)} / {r.total_candidatas} | "
              f"{top.laptop.nombre if top else '-'} | {round(top.puntaje * 100) if top else '-'} | "
              f"{' | '.join(f'{p:.2f}' for p in promedios)} |")

    stats = controlador.estadisticas()
    print(f"\nConsultas ejecutadas: {stats['consultas']}  |  "
          f"tiempo promedio: {stats['tiempo_promedio_ms']} ms  |  máximo: {stats['tiempo_maximo_ms']} ms")


if __name__ == "__main__":
    main()
