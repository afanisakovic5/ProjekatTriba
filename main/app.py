import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from log.igra import Tacka, je_li_kraj, su_kolinearne, primijeni_trougao, potez_protivnika
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
import time
from flask import g

@app.before_request
def start():
    g.t = time.perf_counter()

@app.after_request
def kraj_mjerenja(response):
    ms = (time.perf_counter() - g.t) * 1000
    print(f"{request.path}: {ms:.1f} ms, status {response.status_code}")
    return response
matrica: list[list[int]] = [[1] * 20 for _ in range(20)]
kraj_igre: bool = False
poruka: str = "Izaberi 3 slobodna (bijela) polja za vrhove trougla."


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/stanje", methods=["GET"])
def stanje():
    return jsonify({
        "matrica": matrica,
        "kraj": kraj_igre or je_li_kraj(matrica),
        "poruka": poruka,
    })


@app.route("/api/reset", methods=["POST"])
def reset():
    global matrica, kraj_igre, poruka
    matrica = [[1] * 20 for _ in range(20)]
    kraj_igre = False
    poruka = "Nova igra počinje. Izaberi 3 slobodna (bijela) polja."
    return jsonify({"matrica": matrica, "kraj": False, "poruka": poruka})


@app.route("/api/potez", methods=["POST"])
def potez():
    global kraj_igre, poruka

    if kraj_igre or je_li_kraj(matrica):
        kraj_igre = True
        poruka = "Kraj igre! Protivnik je pobijedio jer nema valjanog poteza."
        return jsonify({"ok": False, "matrica": matrica, "kraj": True, "poruka": poruka})

    data = request.get_json(silent=True) or {}
    tacke_raw = data.get("tacke", [])
    if len(tacke_raw) != 3:
        return jsonify({"ok": False, "matrica": matrica, "kraj": False, "poruka": "Potrebno je izabrati tačno 3 tačke."})

    n = len(matrica)
    m = len(matrica[0])
    odabrane: list[Tacka] = []

    for pt in tacke_raw:
        x, y = pt.get("x"), pt.get("y")
        if not (isinstance(x, int) and isinstance(y, int) and 0 <= x < n and 0 <= y < m):
            return jsonify({"ok": False, "matrica": matrica, "kraj": False, "poruka": "Koordinate su izvan matrice."})
        if matrica[x][y] != 1:
            return jsonify({"ok": False, "matrica": matrica, "kraj": False, "poruka": f"Polje ({x}, {y}) nije slobodno."})
        if any(t.x == x and t.y == y for t in odabrane):
            return jsonify({"ok": False, "matrica": matrica, "kraj": False, "poruka": "Vrhovi trougla moraju biti različite tačke."})
        odabrane.append(Tacka(x, y))

    a, b, c = odabrane
    if su_kolinearne(a, b, c):
        return jsonify({"ok": False, "matrica": matrica, "kraj": False, "poruka": "Tačke su kolinearne. Odaberi druge 3 tačke."})

    primijeni_trougao(matrica, a, b, c)

    if je_li_kraj(matrica):
        kraj_igre = True
        poruka = "Kraj igre! Pobijedio si jer protivnik više nema valjan potez."
        return jsonify({"ok": True, "matrica": matrica, "kraj": True, "poruka": poruka})

    protivnik = potez_protivnika(matrica)
    if protivnik is None or je_li_kraj(matrica):
        kraj_igre = True
        poruka = "Kraj igre! Pobijedio si."
        return jsonify({"ok": True, "matrica": matrica, "kraj": True, "poruka": poruka})

    poruka = f"Tvoj potez prihvaćen. Protivnik je odigrao ({protivnik.a.x},{protivnik.a.y}), ({protivnik.b.x},{protivnik.b.y}), ({protivnik.c.x},{protivnik.c.y})."
    return jsonify({"ok": True, "matrica": matrica, "kraj": False, "poruka": poruka})


if __name__ == "__main__":
    app.run(debug=True)