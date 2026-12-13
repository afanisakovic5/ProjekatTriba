def inicijaliziraj_matricu(a: list[list[int]]) -> None:
    for i in range(len(a)):
        for j in range(len(a[i])):
            a[i][j] = 1
sirina_matrice=20
visina_matrice=20
# Matrica 20x20 
matrica = [[1] * sirina_matrice for _ in range(visina_matrice)]


class Tacka:
    def __init__(self, x: int = 0, y: int = 0) -> None:
        self.x: int = x
        self.y: int = y

    def __repr__(self) -> str:
        return f"Tacka(x={self.x}, y={self.y})"
    
def su_kolinearne(a: Tacka, b: Tacka, c: Tacka) -> bool:
    """Provjerava da li su tri tačke A, B i C kolinearne pomoću vektorskog proizvoda."""
    return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x) == 0
import math

def tacke_na_duzi(a: Tacka, b: Tacka) -> list[Tacka]:
    """Vraća sve cjelobrojne tačke koje leže na duži AB."""
    dx = b.x - a.x
    dy = b.y - a.y
    koraci = math.gcd(abs(dx), abs(dy))

    if koraci == 0:  # A i B su ista tačka
        return [Tacka(a.x, a.y)]

    korak_x = dx // koraci
    korak_y = dy // koraci

    return [Tacka(a.x + k * korak_x, a.y + k * korak_y) for k in range(koraci + 1)]
class Trougao:
    def __init__(self, a: Tacka, b: Tacka, c: Tacka) -> None:
        if su_kolinearne(a, b, c):
            raise ValueError("Tačke su kolinearne i ne formiraju trougao.")
        self.a: Tacka = a
        self.b: Tacka = b
        self.c: Tacka = c

    def __repr__(self) -> str:
        return f"Trougao({self.a}, {self.b}, {self.c})"
def unesi_trougao(matrica: list[list[int]]) -> Trougao:
    broj_redova = len(matrica)
    broj_kolona = len(matrica[0]) if broj_redova > 0 else 0

    while True:
        tacke: list[Tacka] = []
        for oznaka in ("A", "B", "C"):
            while True:
                try:#unosi string koji razdvaja preko razmaka i pretvara u int preko ovog djela map ispred zareza
                    x, y = map(int, input(f"Unesite koordinate tačke {oznaka} (x y): ").split())
                except ValueError:
                    print("Greška: unesite tačno dva cijela broja.")
                    continue

                if not (0 <= x < broj_redova and 0 <= y < broj_kolona):
                    print("Greška: tačka je izvan granica matrice.")
                    continue

                if matrica[x][y] != 1:
                    print("Greška: polje nije slobodno (nije jednako 1).")
                    continue

                tacke.append(Tacka(x, y))
                break

        a, b, c = tacke
        if su_kolinearne(a, b, c):
            print("Greška: tačke su kolinearne. Pokušajte ponovo.")
            continue

        sve_tacke = tacke_na_duzi(a, b) + tacke_na_duzi(b, c) + tacke_na_duzi(c, a)
        for t in sve_tacke:
            matrica[t.x][t.y] = 0

        return Trougao(a, b, c)
def primijeni_trougao(matrica: list[list[int]], a: Tacka, b: Tacka, c: Tacka) -> Trougao:
    trougao = Trougao(a, b, c)
    sve_tacke = tacke_na_duzi(a, b) + tacke_na_duzi(b, c) + tacke_na_duzi(c, a)
    for t in sve_tacke:
        matrica[t.x][t.y] = 0
    return trougao
from itertools import combinations
import random


def slobodna_polja(matrica: list[list[int]]) -> list[Tacka]:
    return [
        Tacka(i, j)
        for i, red in enumerate(matrica)
        for j, val in enumerate(red)
        if val == 1
    ]


def je_li_kraj(matrica: list[list[int]]) -> bool:
    """Vraća True ako NE postoje 3 slobodna nekolinearna polja."""
    slobodne = slobodna_polja(matrica)
    if len(slobodne) < 3:
        return True
    a, b = slobodne[0], slobodne[1]
    return all(su_kolinearne(a, b, c) for c in slobodne[2:])


def potez_protivnika(matrica: list[list[int]]) -> Trougao | None:
    """Nasumično bira 3 slobodne nekolinearne tačke i upisuje 0 duž stranica."""
    if je_li_kraj(matrica):
        return None
    slobodne = slobodna_polja(matrica)
    while True:
        a, b, c = random.sample(slobodne, 3)
        if not su_kolinearne(a, b, c):
            return primijeni_trougao(matrica, a, b, c)
def potez_protivnika(matrica: list[list[int]]) -> Trougao | None:
    """Nasumično bira 3 slobodne nekolinearne tačke i upisuje 0 duž stranica."""
    slobodne: list[Tacka] = [
        Tacka(i, j)
        for i, red in enumerate(matrica)
        for j, val in enumerate(red)
        if val == 1
    ]

    trojke = list(combinations(slobodne, 3))
    random.shuffle(trojke)

    for a, b, c in trojke:
        if not su_kolinearne(a, b, c):
            sve_tacke = tacke_na_duzi(a, b) + tacke_na_duzi(b, c) + tacke_na_duzi(c, a)
            for t in sve_tacke:
                matrica[t.x][t.y] = 0
            return Trougao(a, b, c)

    return None
if __name__ == "__main__":
    matrica = [[1] * 20 for _ in range(20)]

    while True:
        if je_li_kraj(matrica):
            print("Kraj igre! Protivnik (nasumični igrač) je pobijedio jer nema više valjanog poteza za tebe.")
            break

        igrac_trougao = unesi_trougao(matrica)
        print("Tvoj trougao:", igrac_trougao)

        if je_li_kraj(matrica):
            print("Kraj igre! Pobijedio si jer protivnik više nema valjan potez.")
            break

        protivnik_trougao = potez_protivnika(matrica)
        print("Protivnik je odigrao:", protivnik_trougao)
