#!/usr/bin/env python3
# Sistema de torneo "Los Enanos a las Piñas"
# Python 3.9+ | Sin dependencias externas

import json
import math
import random
from datetime import datetime
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "bracket.json"
MAX_PLAYERS = 30

ROUND_NAMES = {
    1: "Final",
    2: "Semifinal",
    4: "Cuartos de final",
    8: "Octavos de final",
    16: "Ronda preliminar",
}

def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")

def load_data():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            print(f"No se pudo leer {DATA_FILE.name}: {exc}")
    return {
        "tournament": "Los Enanos a las Piñas - Nivel 1 - Inscripción 2 de oro - Enano con apellido Asado",
        "game": "WoW Classic Forever",
        "max_players": MAX_PLAYERS,
        "status": "registration",
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "players": [],
        "rounds": [],
        "champion": None,
    }

def save_data(data):
    data["updated_at"] = now_iso()
    DATA_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    print(f"\nJSON actualizado: {DATA_FILE.resolve()}")

def add_player(data, name):
    name = name.strip()
    if not name:
        print("El nombre no puede estar vacío.")
        return
    if data["status"] != "registration":
        print("El sorteo ya fue realizado. Reiniciá el torneo para modificar inscriptos.")
        return
    if len(data["players"]) >= MAX_PLAYERS:
        print(f"Se alcanzó el máximo de {MAX_PLAYERS} participantes.")
        return
    if any(p.casefold() == name.casefold() for p in data["players"]):
        print("Ese personaje ya está inscripto.")
        return
    data["players"].append(name)
    save_data(data)
    print(f"Inscripto: {name} ({len(data['players'])}/{MAX_PLAYERS})")

def round_title(match_count, first_round=False):
    if first_round and match_count == 16:
        return "Ronda preliminar"
    return ROUND_NAMES.get(match_count, f"Ronda de {match_count} cruces")

def find_match(data, match_id):
    for rnd in data["rounds"]:
        for match in rnd["matches"]:
            if match["id"] == match_id:
                return match
    return None

def set_slot(match, slot, player):
    match[slot] = player
    if match["player1"] and match["player2"]:
        match["status"] = "ready"

def advance_winner(data, match):
    if not match.get("next_match_id"):
        data["champion"] = match["winner"]
        data["status"] = "completed"
        return
    next_match = find_match(data, match["next_match_id"])
    if next_match:
        set_slot(next_match, match["next_slot"], match["winner"])

def draw_bracket(data):
    if data["status"] != "registration":
        print("El sorteo ya fue realizado. Reiniciá el torneo si querés volver a sortear.")
        return
    players = list(data["players"])
    if len(players) < 2:
        print("Necesitás al menos 2 participantes para realizar el sorteo.")
        return

    random.shuffle(players)
    bracket_size = 1 << math.ceil(math.log2(len(players)))
    bye_count = bracket_size - len(players)

    rounds = []
    match_count = bracket_size // 2
    round_index = 1

    while match_count >= 1:
        matches = []
        for i in range(match_count):
            matches.append({
                "id": f"R{round_index}M{i+1}",
                "player1": None,
                "player2": None,
                "winner": None,
                "status": "pending",
                "is_bye": False,
                "next_match_id": None,
                "next_slot": None,
            })
        rounds.append({
            "number": round_index,
            "name": round_title(match_count, first_round=(round_index == 1)),
            "matches": matches,
        })
        match_count //= 2
        round_index += 1

    # Repartir los pases directos en cruces separados (nunca dos BYE en la misma pelea).
    # Así, con 30 participantes hay 2 pases directos y 14 peleas preliminares.
    cursor = 0
    for i, match in enumerate(rounds[0]["matches"]):
        if i < bye_count:
            p1, p2 = players[cursor], None
            cursor += 1
        else:
            p1, p2 = players[cursor], players[cursor + 1]
            cursor += 2

        match["player1"] = p1
        match["player2"] = p2
        if p1 and p2:
            match["status"] = "ready"
        elif p1 or p2:
            match["status"] = "completed"
            match["is_bye"] = True
            match["winner"] = p1 or p2

    # Conectar cada cruce con el siguiente.
    for r_index in range(len(rounds) - 1):
        for m_index, match in enumerate(rounds[r_index]["matches"]):
            next_match = rounds[r_index + 1]["matches"][m_index // 2]
            match["next_match_id"] = next_match["id"]
            match["next_slot"] = "player1" if m_index % 2 == 0 else "player2"

    data["rounds"] = rounds
    data["status"] = "in_progress"
    data["champion"] = None

    # Avanzar automáticamente a quienes tuvieron pase libre.
    for match in rounds[0]["matches"]:
        if match["is_bye"]:
            advance_winner(data, match)

    save_data(data)
    print(f"Sorteo realizado para {len(data['players'])} participantes.")
    print("Los cruces ya están disponibles en bracket.json.")

def report_winner(data):
    if not data["rounds"]:
        print("Primero tenés que realizar el sorteo.")
        return

    ready = []
    for rnd in data["rounds"]:
        for match in rnd["matches"]:
            if match["status"] == "ready":
                ready.append((rnd["name"], match))

    if not ready:
        print("No hay peleas pendientes para cargar.")
        return

    print("\nPELEAS DISPONIBLES")
    for rnd_name, m in ready:
        print(f"{m['id']} | {rnd_name}: {m['player1']} vs {m['player2']}")

    match_id = input("\nID del cruce (ej. R1M1): ").strip().upper()
    match = find_match(data, match_id)
    if not match or match["status"] != "ready":
        print("Cruce inexistente o que no está listo para jugar.")
        return

    print(f"1) {match['player1']}")
    print(f"2) {match['player2']}")
    choice = input("Ganador (1 o 2): ").strip()
    if choice not in ("1", "2"):
        print("Opción inválida. No se modificó el resultado.")
        return

    winner = match["player1"] if choice == "1" else match["player2"]
    match["winner"] = winner
    match["status"] = "completed"
    advance_winner(data, match)
    save_data(data)
    print(f"Ganador registrado: {winner}")

def show_players(data):
    if not data["players"]:
        print("Todavía no hay inscriptos.")
        return
    print(f"\nINSCRIPTOS ({len(data['players'])}/{MAX_PLAYERS})")
    for i, name in enumerate(data["players"], 1):
        print(f"{i:02d}. {name}")

def show_matches(data):
    if not data["rounds"]:
        print("Todavía no se realizó el sorteo.")
        return
    for rnd in data["rounds"]:
        print(f"\n=== {rnd['name'].upper()} ===")
        for m in rnd["matches"]:
            if m["is_bye"]:
                print(f"{m['id']}: {m['winner']} (pase directo)")
            else:
                p1 = m["player1"] or "Por definir"
                p2 = m["player2"] or "Por definir"
                result = f" -> Ganador: {m['winner']}" if m["winner"] else ""
                print(f"{m['id']}: {p1} vs {p2}{result}")

def reset_tournament(data):
    confirm = input("Esto borra sorteo y resultados. ¿Continuar? (s/N): ").strip().lower()
    if confirm == "s":
        data["status"] = "registration"
        data["rounds"] = []
        data["champion"] = None
        save_data(data)
        print("Torneo reiniciado. Se conservaron los inscriptos.")

def main():
    data = load_data()
    print("\n🥊 LOS ENANOS A LAS PIÑAS — Administrador de torneo")
    while True:
        print("\n1. Inscribir personaje")
        print("2. Ver inscriptos")
        print("3. Realizar sorteo")
        print("4. Cargar ganador de una pelea")
        print("5. Ver bracket en consola")
        print("6. Reiniciar sorteo/resultados (conservar inscriptos)")
        print("0. Salir")
        option = input("\nElegí una opción: ").strip()

        if option == "1":
            add_player(data, input("Nombre del personaje: "))
        elif option == "2":
            show_players(data)
        elif option == "3":
            draw_bracket(data)
        elif option == "4":
            report_winner(data)
        elif option == "5":
            show_matches(data)
        elif option == "6":
            reset_tournament(data)
        elif option == "0":
            print("¡Suerte con el torneo!")
            break
        else:
            print("Opción no válida.")

if __name__ == "__main__":
    main()
