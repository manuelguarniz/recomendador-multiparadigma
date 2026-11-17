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
    "presupuesto": 3, "uso": "estudios", "etapa": "universitario", "prioridad": "equilibrio",
    "portabilidad": 2, "bateria": 3, "juegos": 0, "almacenamiento": 2, "nivel_tecnico": 2,
    "anios_uso": 2, "pantalla": "indiferente", "so": "indiferente",
}

ESCENARIOS = {
    "Gamer, S/5000-7000": dict(uso="gaming", juegos=2, presupuesto=4, prioridad="rendimiento", portabilidad=1),
    "Universitario móvil": dict(uso="estudios", portabilidad=3, bateria=4, presupuesto=3),
    "Adulto mayor, < S/2000": dict(uso="multimedia", etapa="adulto_mayor", nivel_tecnico=1, presupuesto=1, prioridad="valor"),
    "Diseñador con macOS": dict(uso="diseno", so="MACOS", presupuesto=5),
    "Ingeniero CAD": dict(uso="ingenieria", presupuesto=5, anios_uso=3, etapa="profesional"),
    "Programador sin Apple": dict(uso="programacion", nivel_tecnico=3, presupuesto=4, marcas_excluidas="Apple"),
    "Gamer, < S/2000": dict(uso="gaming", juegos=2, presupuesto=1),
}
ETAPAS = ("funcional_filtrado", "logico_inferencia", "funcional_ranking", "total")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rep", type=int, default=30)
    args = parser.parse_args()

    controlador = RecomendadorController()
    print(f"| Escenario | Perfil | Modo | Aptas / candidatas | Recomendación | Puntaje | "
          f"{' | '.join(e + ' (ms)' for e in ETAPAS)} |")
    print("|" + "---|" * (6 + len(ETAPAS)))

    for nombre, cambios in ESCENARIOS.items():
        datos = {k: str(v) for k, v in {**BASE, **cambios}.items()}
        corridas = [controlador.procesar(datos) for _ in range(args.rep)]
        r = corridas[-1]
        promedios = [statistics.mean(c.tiempos_ms[e] for c in corridas) for e in ETAPAS]
        top = r.recomendaciones[0] if r.recomendaciones else None
        print(f"| {nombre} | {r.inferencia.perfil_principal} | {r.modo} | "
              f"{len(r.inferencia.aptas)} / {r.total_candidatas} | "
              f"{top.laptop.nombre if top else '-'} | {round(top.puntaje * 100) if top else '-'} | "
              f"{' | '.join(f'{p:.2f}' for p in promedios)} |")

    stats = controlador.estadisticas()
    print(f"\nConsultas ejecutadas: {stats['consultas']}  |  "
          f"tiempo promedio: {stats['tiempo_promedio_ms']} ms  |  máximo: {stats['tiempo_maximo_ms']} ms")


if __name__ == "__main__":
    main()
